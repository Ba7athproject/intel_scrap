# main_api.py
import os
import json
import logging
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# Importations Ba7ath Storage & Logic
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleClean
from scraper.pipelines.articles import crawl_sections, discover_articles_from_sections, crawl_articles_massively
from scraper.pipelines.distiller import distill_all_pages

# Importation des routes modulaires
from api.routes import stats, pipelines, dossiers

# 1. Initialisation de l'application
app = FastAPI(
    title="Ba7ath Pulse API", 
    description="Moteur de renseignement pour le suivi des problématiques d'intérêt public en Tunisie",
    version="1.1.0"
)

# 2. Configuration des logs professionnels
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Ba7athAPI")

# 3. Configuration CORS (Adaptée pour ton Dashboard Vite)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"], # Support des ports Vite standards
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Chemins de fichiers (Constantes)
GEOJSON_PATH = "ba7ath_map.geojson"
FILTER_CONFIG_PATH = "config/filter_config.json"

# --- ENDPOINTS DE CONFIGURATION (MANAGEMENT) ---

@app.get("/api/config/filters")
async def get_filter_config():
    """Récupère la configuration des tags et couleurs depuis le fichier JSON."""
    if not os.path.exists(FILTER_CONFIG_PATH):
        # Création d'une config par défaut si le fichier n'existe pas
        default_config = {
            "Corruption": {"color": "rose", "label_ar": "تنبيه فساد"},
            "Economy": {"color": "emerald", "label_ar": "مؤشرات اقتصادية"},
            "GCT": {"color": "amber", "label_ar": "متابعة المجمع الكيميائي"}
        }
        os.makedirs(os.path.dirname(FILTER_CONFIG_PATH), exist_ok=True)
        with open(FILTER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(default_config, f, indent=2, ensure_ascii=False)
        return default_config

    with open(FILTER_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

@app.post("/api/config/filters")
async def save_filter_config(config: dict):
    """Sauvegarde la nouvelle configuration des filtres envoyée par le Dashboard."""
    try:
        os.makedirs(os.path.dirname(FILTER_CONFIG_PATH), exist_ok=True)
        with open(FILTER_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        logger.info("Configuration des filtres mise à jour.")
        return {"status": "success", "message": "Configuration sauvegardée"}
    except Exception as e:
        logger.error(f"Erreur sauvegarde config : {e}")
        raise HTTPException(status_code=500, detail="Impossible de sauvegarder la configuration")

# --- ENDPOINTS DE DONNÉES ---

@app.get("/api/map-data")
def get_map_geojson():
    """Sert le fichier GeoJSON pour la carte Leaflet (avec Jittering et Clustering)"""
    if os.path.exists(GEOJSON_PATH):
        return FileResponse(GEOJSON_PATH)
    raise HTTPException(status_code=404, detail="Fichier cartographique introuvable")

@app.get("/api/articles/latest")
def get_latest_articles(limit: int = 10):
    """Récupère les derniers articles purifiés pour la sidebar"""
    session = SessionLocal()
    try:
        articles = session.query(ArticleClean).order_by(ArticleClean.id.desc()).limit(limit).all()
        return [
            {
                "id": a.id,
                "title": a.title,
                "url": a.url,
                "date": a.published_at, # Assure-toi que ce champ existe dans ton modèle
                "risk_tag": a.osint_meta.get('alerts', ['Général'])[0] if a.osint_meta else "Général"
            } for a in articles
        ]
    finally:
        session.close()

# --- ENDPOINTS DE COMMANDE (PIPELINES) ---

@app.post("/api/pipelines/run/{task_name}")
async def run_pipeline_task(task_name: str, background_tasks: BackgroundTasks):
    """Déclencheur de pipelines Ba7ath (BackgroundTask pour ne pas bloquer l'API)"""
    
    if task_name == "crawl-media":
        background_tasks.add_task(crawl_sections)
    elif task_name == "discover":
        background_tasks.add_task(discover_articles_from_sections)
    elif task_name == "crawl-articles":
        background_tasks.add_task(crawl_articles_massively, limit=50)
    elif task_name == "distill":
        background_tasks.add_task(distill_all_pages, limit=100)
    else:
        raise HTTPException(status_code=400, detail="Unité de traitement inconnue")

    logger.info(f"Pipeline activé : {task_name}")
    return {"status": "processing", "task": task_name}

# 5. Inclusion des routeurs modulaires (Stats & SSE)
app.include_router(stats.router, prefix="/api")
app.include_router(pipelines.router, prefix="/api")
app.include_router(dossiers.router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    # Lancement sur le port 8000
    uvicorn.run(app, host="127.0.0.1", port=8000)