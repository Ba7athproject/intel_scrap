# api/routes/dossiers.py
import logging
from fastapi import APIRouter
from sqlalchemy import desc
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleClean

logger = logging.getLogger(__name__)
# Le préfixe devient /dossiers pour éviter toute confusion
router = APIRouter(prefix="/dossiers", tags=["Data"])

@router.get("/purified")
def get_all_purified_dossiers():
    """
    API Ba7ath : Récupère TOUTES les enquêtes purifiées depuis la table 'articles_clean'.
    """
    try:
        with SessionLocal() as session:
            articles = session.query(ArticleClean)\
                .order_by(desc(ArticleClean.score))\
                .all()
                
            result = []
            for art in articles:
                result.append({
                    "id": art.id,
                    "title": art.title or "Titre non extrait",
                    "url": art.url,
                    "score": art.score or 0,
                    "source": art.source_id,
                    "date": art.created_at.strftime("%Y-%m-%d") if art.created_at else "N/A"
                })
                
            return {"total": len(result), "articles": result}
            
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des dossiers purifiés : {e}")
        return {"total": 0, "articles": [], "error": str(e)}