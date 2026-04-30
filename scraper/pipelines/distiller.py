# scraper/pipelines/distiller.py
import os
import re
import json
import logging
import random  # Pour la dispersion géographique (Jitter)
from bs4 import BeautifulSoup
from sqlalchemy import inspect
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticlePage, ArticleClean

# --- RÉGLAGE ÉDITORIAL (SCORE DE PURIFICATION) ---
# Sert uniquement à filtrer le "bruit" avant l'analyse OSINT
KEYWORDS_SCORE = {
    "corruption": 6, "blanchiment": 6, "malversation": 6, "offshore": 6,
    "فساد": 6, "تبييض": 6, "اختلاس": 6, "رشاوي": 6, "نصب": 6, "تحيل": 6, "استيلاء": 6,
    "enquête": 3, "tribunal": 3, "confiscation": 3, "douane": 3, "arrestation": 3,
    "تحقيق": 3, "محكمة": 3, "ديوانة": 3, "مصادرة": 3, "إيقاف": 3, "سجن": 3, "قضاء": 3,
    "جنايات": 3, "جرائم": 3, "نيابة": 3, "إيداع": 3, "حجز": 3, "مداهمة": 3,
    "ministère": 1, "banque": 1, "audit": 1, "rapport": 1, "gouvernement": 1,
    "وزارة": 1, "وزير": 1, "بنك": 1, "تقرير": 1, "حكومة": 1, "اقتصاد": 1, "أموال": 1
}

# Base de données géographique simplifiée pour la Tunisie
TUNISIAN_CITIES = {
    "تونس": {"lat": 36.8065, "lon": 10.1815},
    "القصرين": {"lat": 35.1678, "lon": 8.8349},
    "قفصة": {"lat": 34.4250, "lon": 8.7842},
    "صفاقس": {"lat": 34.7400, "lon": 10.7600},
    "سوسة": {"lat": 35.8256, "lon": 10.6369},
    "قابس": {"lat": 33.8814, "lon": 10.0983},
    "بنزرت": {"lat": 37.2744, "lon": 9.8739},
    "مدنين": {"lat": 33.3542, "lon": 10.4917},
    "القيروان": {"lat": 35.6781, "lon": 10.0963},
    "جندوبة": {"lat": 36.5011, "lon": 8.7802},
    "نابل": {"lat": 36.4561, "lon": 10.7376},
    "باجة": {"lat": 36.7256, "lon": 9.1817},
    "جرجيس": {"lat": 33.5019, "lon": 11.1155}
}

MIN_SCORE_REQUIRED = 2 
MIN_CHAR_COUNT = 250 

def load_filter_config():
    """Charge la configuration dynamique des filtres OSINT."""
    config_path = os.path.join(os.getcwd(), "config", "filter_config.json")
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Erreur de lecture de {config_path}: {e}")
    return {}

def extract_osint_metadata(text, title):
    """
    Analyseur OSINT Ba7ath : Extrait les lieux avec dispersion spatiale 
    et identifie les risques de manière DYNAMIQUE via le fichier JSON.
    """
    full_text = f"{title} {text}".lower()
    found_locations = []
    found_alerts = []

    # 1. Extraction des lieux avec Micro-Dispersion (Jitter)
    for city, coords in TUNISIAN_CITIES.items():
        if city in title or city in text:
            priority = 2 if city in title else 1
            
            # Création d'un rayon de dispersion (évite l'empilement parfait des marqueurs)
            jitter_lat = random.uniform(-0.02, 0.02)
            jitter_lon = random.uniform(-0.02, 0.02)
            
            found_locations.append({
                "city": city, 
                "lat": coords["lat"] + jitter_lat, 
                "lon": coords["lon"] + jitter_lon, 
                "priority": priority
            })

    # 2. Classification des alertes (Logique Dynamique)
    config = load_filter_config()
    for tag, settings in config.items():
        if tag == "Default":
            continue # On ignore le tag par défaut pour la détection
            
        keywords = settings.get("keywords", [])
        # Si un des mots-clés configurés est trouvé dans le texte
        if any(word.lower() in full_text for word in keywords):
            found_alerts.append(tag)

    # 3. Fallback en cas d'absence de localisation
    if not found_locations:
        jitter_lat = random.uniform(-0.05, 0.05)
        jitter_lon = random.uniform(-0.05, 0.05)
        found_locations.append({
            "city": "Tunisie (Général)", 
            "lat": 36.8065 + jitter_lat, 
            "lon": 10.1815 + jitter_lon, 
            "priority": 0
        })

    return {
        "locations": found_locations,
        "alerts": found_alerts,
        "extracted_at": True
    }

def extract_from_nextjs(soup):
    """Extraction Next.js pour Mosaïque FM."""
    script_tag = soup.find('script', id='__NEXT_DATA__')
    if not script_tag: return None, None
    try:
        data = json.loads(script_tag.string)
        props = data.get('props', {}).get('pageProps', {})
        pagedata = props.get('pagedata', {})
        item = pagedata.get('item') or pagedata.get('article')
        if not item and pagedata.get('items'): item = pagedata.get('items')[0]
        if not item: return None, None
        title = item.get('title', '').strip()
        content_parts = [item.get('intro', ''), item.get('body', ''), item.get('description', '')]
        raw_content = " ".join(filter(None, content_parts))
        text_clean = BeautifulSoup(raw_content, "html.parser").get_text(separator=' ', strip=True)
        return title, text_clean
    except Exception as e:
        logging.error(f"Erreur d'extraction JSON : {e}")
        return None, None

async def distill_all_pages(limit: int = 50): 
    """Pipeline de distillation Ba7ath : Purification + Enrichissement OSINT."""
    from scraper.pipelines.articles import safe_log
    session = SessionLocal()
    try:
        has_distilled_col = 'distilled' in inspect(ArticlePage).columns
        query = session.query(ArticlePage)
        if has_distilled_col:
            query = query.filter(ArticlePage.distilled == False)
        
        pages = query.order_by(ArticlePage.id.asc()).limit(limit).all()
        
        # CORRECTION : Envoi du signal [STOP] pour débloquer l'interface React
        if not pages:
            await safe_log("[STOP] Aucun article en attente de distillation.")
            return

        await safe_log(f"[START] Distillation de {len(pages)} pages...")
        existing_urls = {u[0] for u in session.query(ArticleClean.url).all()}
        count_added = 0
        
        for page in pages:
            if has_distilled_col: page.distilled = True
            if page.url in existing_urls: continue

            # 1. Purification
            soup = BeautifulSoup(page.html, "html.parser")
            title, text_clean = extract_from_nextjs(soup)

            if not text_clean or len(text_clean) < 150:
                title = soup.title.string.replace("| Mosaique FM", "").strip() if soup.title else "Sans titre"
                main = soup.find('div', class_=re.compile(r'content|article|desc'))
                text_clean = main.get_text(separator=' ', strip=True) if main else soup.get_text(separator=' ', strip=True)

            # 2. Scoring (Filtrage initial)
            score = 0
            if text_clean:
                text_lower = text_clean.lower()
                for word, weight in KEYWORDS_SCORE.items():
                    if word.lower() in text_lower: score += weight

            # 3. Enrichissement OSINT & Sauvegarde
            if score >= MIN_SCORE_REQUIRED and len(text_clean) >= MIN_CHAR_COUNT:
                # ANALYSE OSINT (Génère désormais des coordonnées dispersées et scanne les keywords dynamiques)
                osint_meta = extract_osint_metadata(text_clean, title)

                new_article = ArticleClean(
                    article_page_id=page.id,
                    source_id=page.source_id,
                    url=page.url,
                    title=title[:512],
                    body_text=text_clean, 
                    score=score,
                    osint_meta=osint_meta
                )
                session.add(new_article)
                existing_urls.add(page.url)
                count_added += 1
                await safe_log(f"[OK] PURIFIE | {score} pts | {title[:40]}...")
            else:
                await safe_log(f"[REJETE] Score {score} | {page.url.split('/')[-1][:30]}...")

            if count_added % 10 == 0: session.commit()


        session.commit()
        await safe_log(f"[FIN] +{count_added} purifiés et localisés.")
        
    except Exception as e:
        session.rollback()
        logging.error(f"Erreur critique distill : {e}")
        # CORRECTION : Ajout du mot clé 'ERREUR CRITIQUE' écouté par Zustand
        await safe_log(f"🚨 ERREUR CRITIQUE : {str(e)[:100]}")
    finally:
        session.close()