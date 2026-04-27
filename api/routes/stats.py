# api/routes/stats.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from api.dependencies import get_db
from scraper.storage.models import ArticleRaw, ArticleClean, ArticlePage

router = APIRouter(prefix="/stats", tags=["Dashboard"])

@router.get("", response_model=dict)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Récupère les KPIs pour ba7ath OSINT"""
    return {
        "raw_pages": db.query(ArticlePage).count(),
        "pending_articles": db.query(ArticleRaw).filter_by(fetched=False).count(),
        "clean_articles": db.query(ArticleClean).count(),
        "success_rate": 0.85, # Exemple statique à dynamiser plus tard
    }