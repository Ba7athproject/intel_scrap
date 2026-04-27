# scraper/pipelines/osint.py
import re
import json
from datetime import datetime, timezone
from typing import List, Dict, Any
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleClean

# Base de données géographique pour le géo-parsing tunisien
# Les doublons ont été nettoyés pour garantir l'unicité de l'indexation
TUNISIA_GEO_DB = {
    "جرجيس": {"lat": 33.5040, "lon": 11.1122},
    "تونس": {"lat": 36.8065, "lon": 10.1815},
    "بنزرت": {"lat": 37.2744, "lon": 9.8739},
    "تطاوين": {"lat": 32.9297, "lon": 10.4518},
    "القصرين": {"lat": 35.1676, "lon": 8.8365},
    "صفاقس": {"lat": 34.7400, "lon": 10.7600},
    "سوسة": {"lat": 35.8256, "lon": 10.6369},
    "قابس": {"lat": 33.8815, "lon": 10.0982},
    "قفصة": {"lat": 34.4250, "lon": 8.7842},
    "مدنين": {"lat": 33.3549, "lon": 10.4926},
    "القيروان": {"lat": 35.6781, "lon": 10.0963},
    "سيدي بوزيد": {"lat": 35.0382, "lon": 9.4849},
    "باجة": {"lat": 36.7333, "lon": 9.1833},
    "جندوبة": {"lat": 36.5011, "lon": 8.7802},
}

class OSINTEnricher:
    """
    Analyseur OSINT spécialisé pour le contexte tunisien.
    Gère la normalisation arabe et la désambiguïsation géographique.
    """
    def __init__(self):
        # Liste de surveillance pour les thématiques d'investigation ba7ath
        self.watch_list = {
            "Corruption": r"(فساد|رشاوي|اختلاس|تهريب|استغلال نفوذ|صفقة مشبوهة)",
            "Environment": r"(المجمع الكيميائي|تلوث|فسفاط|شط السلام|نفايات)",
            "Economy": r"(تضخم|قرض|البنك المركزي|ميزانية|أزمة مالية|صندوق النقد)"
        }

    def _normalize_arabic(self, text: str) -> str:
        """
        Normalise le texte arabe pour une recherche robuste (Alif, Tashkeel, etc.).
        """
        if not text: return ""
        # Supprimer les accents (Tashkeel)
        text = re.sub(r"[\u064B-\u0652]", "", text)
        # Normaliser les différentes formes d'Alif
        text = re.sub(r"[أإآا]", "ا", text)
        # Normaliser Ya et Ta Marbuta pour plus de flexibilité
        text = re.sub(r"ى", "ي", text)
        text = re.sub(r"ة", "ه", text)
        return text

    def _should_ignore_tunis(self, context: str, has_other_cities: bool) -> bool:
        """
        Détermine si 'تونس' désigne le pays ou la capitale.
        Filtre le 'bruit' sur la carte.
        """
        # Si le contexte mentionne explicitement la capitale ou le centre-ville
        if re.search(r"(تونس العاصمة|بالعاصمة|مدينة تونس|باب البحر|لافاييت)", context):
            return False
        # Si d'autres villes spécifiques sont mentionnées, on ignore 'Tunis' (pays)
        return has_other_cities

    def enrich_article(self, title: str, body: str) -> Dict[str, Any]:
        """
        Analyse croisée du titre et du corps pour extraire les entités OSINT.
        """
        full_text = f"{title or ''} {body or ''}"
        norm_text = self._normalize_arabic(full_text)
        
        found_locations = []
        found_alerts = set()

        # 1. Extraction des villes spécialisées (Hors Tunis)
        specialized_cities = {k: v for k, v in TUNISIA_GEO_DB.items() if k != "تونس"}
        for city, coords in specialized_cities.items():
            norm_city = self._normalize_arabic(city)
            if city in full_text or norm_city in norm_text:
                # Priorité 2 si présent dans le titre, sinon 1
                priority = 2 if (title and city in title) else 1
                found_locations.append({
                    "city": city,
                    "lat": coords["lat"],
                    "lon": coords["lon"],
                    "priority": priority
                })

        # 2. Gestion spécifique de la capitale Tunis (Désambiguïsation)
        if "تونس" in full_text:
            has_others = len(found_locations) > 0
            if not self._should_ignore_tunis(full_text, has_others):
                coords = TUNISIA_GEO_DB["تونس"]
                found_locations.append({
                    "city": "تونس",
                    "lat": coords["lat"],
                    "lon": coords["lon"],
                    "priority": 1
                })

        # 3. Détection des Alertes Investigations
        for category, pattern in self.watch_list.items():
            norm_pattern = self._normalize_arabic(pattern)
            if re.search(pattern, full_text) or re.search(norm_pattern, norm_text):
                found_alerts.add(category)

        return {
            "locations": found_locations,
            "alerts": list(found_alerts),
            "processed_at": datetime.now(timezone.utc).isoformat()
        }

def enrich_all_articles(limit: int = 50):
    """
    Pipeline principal : Analyse les articles 'Clean' et met à jour osint_meta.
    """
    enricher = OSINTEnricher()
    
    with SessionLocal() as session:
        # On ne traite que les articles sans métadonnées OSINT
        articles = (
            session.query(ArticleClean)
            .filter(ArticleClean.osint_meta == None)
            .limit(limit)
            .all()
        )
        
        if not articles:
            print("[INFO] Aucun nouvel article à enrichir.")
            return

        print(f"[INFO] Analyse OSINT en cours pour {len(articles)} articles...")
        
        for art in articles:
            try:
                # Analyse basée sur le couple Titre + Corps
                metadata = enricher.enrich_article(art.title, art.body_text)
                art.osint_meta = metadata
                
                # Feedback visuel console
                if metadata["locations"]:
                    cities = [loc["city"] for loc in metadata["locations"]]
                    print(f"[GEO] {art.title[:45]}... -> {', '.join(cities)}")
                if metadata["alerts"]:
                    print(f"      └─ ALERTES : {', '.join(metadata['alerts'])}")
            except Exception as e:
                print(f"[ERROR] Échec sur l'article ID {art.id} : {e}")

        session.commit()
        print(f"[OK] {len(articles)} articles enrichis et sauvegardés.")