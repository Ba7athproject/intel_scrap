# scraper/pipelines/distiller.py
import re
import json
import logging
import asyncio
from bs4 import BeautifulSoup
from sqlalchemy import inspect
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticlePage, ArticleClean
# from api.routes.pipelines import emit_log # Supprimé car circulaire au niveau module

# --- RÉGLAGE ÉDITORIAL BA7ATH ---
# Dictionnaire bilingue pour le scoring de pertinence investigative
KEYWORDS_SCORE = {
    # Alerte Rouge (Corruption & Malversations)
    "corruption": 6, "blanchiment": 6, "malversation": 6, "offshore": 6,
    "فساد": 6, "تبييض": 6, "اختلاس": 6, "رشاوي": 6, "نصب": 6, "تحيل": 6, "استيلاء": 6,
    
    # Justice & Police (Poids lourd)
    "enquête": 3, "tribunal": 3, "confiscation": 3, "douane": 3, "arrestation": 3,
    "تحقيق": 3, "محكمة": 3, "ديوانة": 3, "مصادرة": 3, "إيقاف": 3, "سجن": 3, "قضاء": 3,
    "جنايات": 3, "جرائم": 3, "نيابة": 3, "إيداع": 3, "حجز": 3, "مداهمة": 3,
    
    # Contexte Institutionnel (Points de complément)
    "ministère": 1, "banque": 1, "audit": 1, "rapport": 1, "gouvernement": 1,
    "وزارة": 1, "وزير": 1, "بنك": 1, "تقرير": 1, "حكومة": 1, "اقتصاد": 1, "أموال": 1
}

MIN_SCORE_REQUIRED = 2 
MIN_CHAR_COUNT = 250 

def extract_from_nextjs(soup):
    """
    Exploration récursive du bloc JSON __NEXT_DATA__ pour trouver le contenu.
    Méthode privilégiée pour Mosaique FM (Architecture Next.js).
    """
    script_tag = soup.find('script', id='__NEXT_DATA__')
    if not script_tag: return None, None
        
    try:
        data = json.loads(script_tag.string)
        props = data.get('props', {}).get('pageProps', {})
        pagedata = props.get('pagedata', {})
        
        # Mosaïque FM change la clé selon le type de page (item, items, ou article)
        item = pagedata.get('item') or pagedata.get('article')
        if not item and pagedata.get('items'):
            item = pagedata.get('items')[0]

        if not item: return None, None
            
        title = item.get('title', '').strip()
        # Fusion des champs de texte pour une analyse complète
        content_parts = [
            item.get('intro', ''),
            item.get('body', ''),
            item.get('description', '')
        ]
        raw_content = " ".join(filter(None, content_parts))
        
        # Nettoyage profond du HTML incrusté dans le JSON (balises <p>, <strong>, etc.)
        text_clean = BeautifulSoup(raw_content, "html.parser").get_text(separator=' ', strip=True)
        
        return title, text_clean
    except Exception as e:
        logging.error(f"Erreur d'extraction JSON : {e}")
        return None, None

async def distill_all_pages(limit: int = 50): 
    """
    Unité de distillation : transforme le HTML brut en données structurées Ba7ath.
    """
    from api.routes.pipelines import emit_log
    session = SessionLocal()
    try:
        # 1. Vérification de la présence du marqueur de traitement
        has_distilled_col = 'distilled' in inspect(ArticlePage).columns
        
        # Sélection des pages non encore distillées
        query = session.query(ArticlePage)
        if has_distilled_col:
            query = query.filter(ArticlePage.distilled == False)
        
        pages = query.order_by(ArticlePage.id.asc()).limit(limit).all()
        
        if not pages:
            await emit_log("[DISTILL] Aucun article en attente dans la file.")
            return

        await emit_log(f"[START] Distillation de {len(pages)} pages...")
        
        # Pré-chargement des URLs pour éviter les doublons dans ArticleClean
        existing_urls = {u[0] for u in session.query(ArticleClean.url).all()}
        count_added = 0
        
        for page in pages:
            # Marquage immédiat : évite de reboucler sur un échec au prochain tour
            if has_distilled_col:
                page.distilled = True
                
            if page.url in existing_urls:
                continue

            # --- PHASE D'EXTRACTION ---
            soup = BeautifulSoup(page.html, "html.parser")
            title, text_clean = extract_from_nextjs(soup)

            # Fallback si l'architecture JSON Next.js n'a rien renvoyé
            if not text_clean or len(text_clean) < 150:
                title = soup.title.string.replace("| Mosaique FM", "").strip() if soup.title else "Sans titre"
                # Recherche des sélecteurs classiques de secours
                main = soup.find('div', class_=re.compile(r'content|article|desc'))
                text_clean = main.get_text(separator=' ', strip=True) if main else soup.get_text(separator=' ', strip=True)

            # --- PHASE DE SCORING ---
            score = 0
            if text_clean:
                text_lower = text_clean.lower()
                for word, weight in KEYWORDS_SCORE.items():
                    if word.lower() in text_lower:
                        score += weight

            char_len = len(text_clean) if text_clean else 0

            # --- PHASE DE VALIDATION ET SAUVEGARDE ---
            if score >= MIN_SCORE_REQUIRED and char_len >= MIN_CHAR_COUNT:
                # CORRECTION : article_page_id et body_text pour correspondre au modèle ArticleClean
                new_article = ArticleClean(
                    article_page_id=page.id,
                    source_id=page.source_id,
                    url=page.url,
                    title=title[:512] if title else "Article sans titre",
                    body_text=text_clean, 
                    score=score
                )
                session.add(new_article)
                existing_urls.add(page.url)
                count_added += 1
                await emit_log(f"✅ PURIFIÉ | {score} pts | {title[:40]}...")
            else:
                await emit_log(f"❌ REJETÉ | Score {score} ({char_len} chars) | {page.url.split('/')[-1][:30]}...")

            # Commit par lots pour optimiser SQLite et libérer les verrous régulièrement
            if count_added % 10 == 0: session.commit()

        session.commit()
        await emit_log(f"[FIN] +{count_added} purifiés. Le stock 'Brut' a été digéré.")
        
    except Exception as e:
        session.rollback()
        logging.error(f"Erreur critique dans le pipeline distill : {e}")
        await emit_log(f"🚨 ERREUR : {str(e)[:100]}")
    finally:
        session.close()