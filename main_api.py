# main_api.py
import os
import logging
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from api.routes import stats, pipelines

from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleRaw, ArticleClean, ArticlePage
from scraper.pipelines.articles import crawl_sections, discover_articles_from_sections, crawl_articles_massively
from scraper.pipelines.distiller import distill_all_pages

# Importation des routes modulaires
from api.routes import stats
# Note: Tu devras créer ces fichiers dans api/routes/ pour qu'ils fonctionnent
# from api.routes import pipelines, articles 

# 1. Initialisation de l'application (DOIT être avant l'inclusion des routes)
app = FastAPI(
    title="Ba7ath OSINT API", 
    description="Moteur de renseignement pour le suivi des avoirs mal acquis en Tunisie",
    version="1.0.0"
)

# 2. Configuration des logs pro
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Ba7athAPI")

# 3. Configuration CORS (Zinc/Slate Dashboard sur port 5174)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Inclusion des routeurs (Après l'initialisation de l'app)
app.include_router(stats.router, prefix="/api")
# app.include_router(pipelines.router, prefix="/api")
# app.include_router(articles.router, prefix="/api")

app.include_router(stats.router, prefix="/api")
app.include_router(pipelines.router, prefix="/api") 

# --- ENDPOINTS DE DONNÉES ---

@app.get("/api/map-data")
def get_map_geojson():
    """Sert le fichier GeoJSON pour la carte Leaflet"""
    file_path = "ba7ath_map.geojson"
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="Fichier GeoJSON ba7ath_map.geojson introuvable")

@app.get("/api/articles/latest")
def get_latest_articles(limit: int = 10):
    """Pour l'affichage 'Derniers articles' dans la sidebar du dashboard"""
    session = SessionLocal()
    try:
        articles = session.query(ArticleClean).order_by(ArticleClean.id.desc()).limit(limit).all()
        return [
            {
                "id": a.id,
                "title": a.title,
                "url": a.url,
                "date": a.published_at,
                "source": a.source_id
            } for a in articles
        ]
    finally:
        session.close()

# --- ENDPOINTS DE COMMANDE (PIPELINES) ---

@app.post("/api/pipeline/run/{task_name}")
async def run_pipeline_task(task_name: str, background_tasks: BackgroundTasks):
    """
    Déclencheur de pipelines avec gestion correcte des tâches async/sync.
    """
    # On définit les appels directement sans lambda pour que FastAPI gère l'async/await
    if task_name == "crawl-media":
        background_tasks.add_task(crawl_sections)
    elif task_name == "discover":
        background_tasks.add_task(discover_articles_from_sections)
    elif task_name == "crawl-articles":
        # On passe la fonction et ses arguments séparément
        background_tasks.add_task(crawl_articles_massively, limit=20)
    elif task_name == "distill":
        background_tasks.add_task(distill_all_pages, limit=50)
    else:
        raise HTTPException(status_code=400, detail="Tâche OSINT inconnue")

    logger.info(f"Pipeline ba7ath activé : {task_name}")
    return {"status": "processing", "message": f"Action {task_name} démarrée."}

if __name__ == "__main__":
    import uvicorn
    # Lancement sur le port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)