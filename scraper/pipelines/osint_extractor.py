# scraper/pipelines/osint_extractor.py
import json
import logging
import re
import os
import numpy as np
import torch  # Requis pour la gestion du GPU
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

import spacy
import instructor
import openai
from ollama import Client as OllamaClient
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer
from scipy.spatial.distance import cosine
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

# Importation de tes modèles SQLAlchemy (Architecture Ba7ath)
from scraper.storage.models import ArticleClean, Entity, ArticleEntity, Relationship

# =============================================================================
# 1. SOUVERAINETÉ & SÉCURITÉ (MODE OFFLINE)
# =============================================================================
# On interdit aux bibliothèques de tenter une connexion vers l'extérieur
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HUB_OFFLINE'] = '1'

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Ba7ath_OSINT_Pipeline")

# --- Constantes de Taxonomie et Filtrage ---
SPACY_TO_BA7ATH_MAP = {"PER": "Personne", "ORG": "Organisation", "LOC": "Localisation", "MISC": "Divers"}
MEDIA_ENTITIES = ["business news", "inkyfada", "le journal", "rédaction", "site web"]
SYNONYMS = {
    "parlement": "assemblée des représentants du peuple",
    "arp": "assemblée des représentants du peuple",
    "assemblée": "assemblée des représentants du peuple",
    "état tunisien": "tunisie",
    "gouvernement": "état"
}

# =============================================================================
# 2. SCHÉMAS DE DONNÉES (SCHEMA-FIRST)
# =============================================================================
class OSINTRelation(BaseModel):
    """Schéma strict pour une relation extraite par l'IA."""
    source: str = Field(..., description="L'entité qui agit (ex: Kais Saied)")
    target: str = Field(..., description="L'entité qui subit l'action (ex: Wael Chouchane)")
    relation: str = Field(..., description="Le verbe d'action précis (ex: limoge, dénonce, nomme)")
    confidence: float = Field(0.9, ge=0, le=1)
    context: str = Field(..., description="L'extrait exact du texte servant de preuve")

class OSINTExtraction(BaseModel):
    """Conteneur pour les relations validées."""
    relations: List[OSINTRelation]

# =============================================================================
# 3. INITIALISATION DES MODÈLES (OPTIMISATION GPU & SOUVERAINETÉ)
# =============================================================================

# A. Détection du GPU (RTX 4050)
device = "cuda" if torch.cuda.is_available() else "cpu"
logger.info(f"🚀 Accélération matérielle : Utilisation de {device.upper()}")

# B. Initialisation du Client Instructor
base_client = OllamaClient(host="http://localhost:11434")
try:
    client = instructor.from_ollama(client=base_client, model="gemma4:e4b")
except (AttributeError, Exception):
    _raw_client = openai.OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
    client = instructor.patch(_raw_client, mode=instructor.Mode.JSON)
    logger.info("✅ Client Instructor patché (Standard stable).")

# C. Modèle d'embeddings (Mode Souverain + GPU)
try:
    embed_model = SentenceTransformer(
        'paraphrase-multilingual-MiniLM-L12-v2',
        device=device,  # Exploitation de ta RTX 4050
        model_kwargs={"local_files_only": True}  # Interdiction de connexion HuggingFace
    )
    logger.info(f"✅ Modèle d'embeddings chargé sur {device.upper()} en mode OFFLINE.")
except Exception as e:
    logger.error(f"❌ Erreur SentenceTransformer : {e}")
    embed_model = None

# D. Modèle spaCy
try:
    nlp_fr = spacy.load("fr_core_news_lg")
except OSError:
    logger.error("❌ spaCy fr_core_news_lg manquant.")
    nlp_fr = None

# =============================================================================
# 4. LOGIQUE MÉTIER & SEGMENTATION SÉMANTIQUE
# =============================================================================
def normalize_name(name: str) -> str:
    """Normalisation et résolution des synonymes institutionnels."""
    if not name or isinstance(name, list): return ""
    clean_name = str(name).strip().lower()
    return SYNONYMS.get(clean_name, clean_name)

def get_semantic_chunks(text: str, threshold: float = 0.4) -> List[str]:
    """Segmentation Sémantique : Sépare le texte par rupture thématique."""
    sentences = [s.strip() for s in text.split('. ') if len(s.strip()) > 10]
    if len(sentences) < 2 or not embed_model:
        return [text]

    # Inférence sur GPU
    embeddings = embed_model.encode(sentences, convert_to_numpy=True)
    chunks = []
    current_chunk = [sentences[0]]

    for i in range(len(sentences) - 1):
        dist = cosine(embeddings[i], embeddings[i+1])
        if dist > threshold:
            chunks.append(". ".join(current_chunk) + ".")
            current_chunk = [sentences[i+1]]
        else:
            current_chunk.append(sentences[i+1])
    
    chunks.append(". ".join(current_chunk) + ".")
    return chunks

def extract_osint_with_context(chunk: str, metadata: Dict[str, str]) -> List[OSINTRelation]:
    """Extraction assistée par Contextual Retrieval (Ancre de métadonnées)."""
    context_anchor = (
        f"DOC_CONTEXT | Source: {metadata.get('source')} | "
        f"Date: {metadata.get('date')} | Titre: {metadata.get('title')}\n\n"
    )
    
    try:
        response = client.chat.completions.create(
            model="gemma4:e4b",
            messages=[
                {"role": "system", "content": "Analyste OSINT Ba7ath. Extrais les relations de pouvoir factuelles."},
                {"role": "user", "content": f"{context_anchor} ANALYSE CE SEGMENT : {chunk}"}
            ],
            response_model=OSINTExtraction,
            max_retries=2
        )
        return response.relations
    except Exception as e:
        logger.error(f"❌ Erreur Extraction : {e}")
        return []

# =============================================================================
# 5. ORCHESTRATEUR PRINCIPAL (ARTICLECLEAN)
# =============================================================================
def process_article_osint(db: Session, article_id: int):
    """Pipeline complet avec gestion GPU et persistence SQL."""
    article = db.query(ArticleClean).filter(ArticleClean.id == article_id).first()
    if not article or not article.body_text:
        return

    logger.info(f"🚀 Traitement OSINT (GPU) de l'article {article_id}: {article.title}")

    # Résolution sécurisée de la date via created_at
    article_date = article.created_at.strftime("%Y-%m-%d") if article.created_at else "Date inconnue"

    metadata = {
        "title": article.title or "Sans titre",
        "date": article_date,
        "source": article.source_id or "Source inconnue"
    }

    # 1. Segmentation sémantique (Accélérée par RTX 4050)
    chunks = get_semantic_chunks(article.body_text)
    logger.info(f"🧩 {len(chunks)} thématiques détectées.")

    db_entities_map = {}

    for i, chunk in enumerate(chunks):
        logger.info(f"--- Analyse du Chunk {i+1}/{len(chunks)} ---")
        relations = extract_osint_with_context(chunk, metadata)
        
        for rel in relations:
            src_norm = normalize_name(rel.source)
            tgt_norm = normalize_name(rel.target)

            if not src_norm or not tgt_norm or src_norm == tgt_norm: continue
            if src_norm in MEDIA_ENTITIES or tgt_norm in MEDIA_ENTITIES: continue

            # 2. Synchronisation des Entités (Anti-Doublon)
            for raw, norm in [(rel.source, src_norm), (rel.target, tgt_norm)]:
                if norm not in db_entities_map:
                    ent = db.query(Entity).filter(Entity.normalized_name == norm).first()
                    if not ent:
                        ent = Entity(name=raw, normalized_name=norm, entity_type="Déduit (Gemma4)")
                        db.add(ent)
                        db.flush()
                    db_entities_map[norm] = ent.id

            # 3. Persistence de la Relation
            try:
                new_rel = Relationship(
                    source_id=db_entities_map[src_norm],
                    target_id=db_entities_map[tgt_norm],
                    relation_type=rel.relation.lower().replace(" ", "_"),
                    article_id=article.id,
                    confidence_score=rel.confidence,
                    context_snippet=rel.context
                )
                db.add(new_rel)
                logger.info(f"✅ Liaison validée : {src_norm} -> {tgt_norm}")
            except Exception:
                db.rollback()

    try:
        db.commit()
        logger.info(f"🏁 Article {article_id} traité avec succès sur {device.upper()}.")
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Échec commit : {e}")