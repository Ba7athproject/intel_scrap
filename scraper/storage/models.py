# scraper/storage/models.py
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from scraper.storage.db import Base

class RawPage(Base):
    """Stocke le HTML brut des pages de rubriques/sections."""
    __tablename__ = "raw_pages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(String(50), nullable=False)
    section_id = Column(String(50), nullable=True)
    url = Column(String(1024), nullable=False, unique=True)
    fetched_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    status = Column(Integer, nullable=True)
    html = Column(Text, nullable=False)

class ArticleRaw(Base):
    """File d'attente des URLs découvertes."""
    __tablename__ = "articles_raw"
    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(String(50), nullable=False)
    section_id = Column(String(50), nullable=True)
    url = Column(String(1024), nullable=False, unique=True)
    title = Column(String(512), nullable=True)
    discovered_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    fetched = Column(Boolean, nullable=False, default=False)

class ArticlePage(Base):
    """HTML complet de l'article (Preuve OSINT)."""
    __tablename__ = "article_pages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("articles_raw.id"), nullable=False)
    source_id = Column(String(50), nullable=False)
    url = Column(String(1024), nullable=False)
    fetched_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    status = Column(Integer, nullable=True)
    html = Column(Text, nullable=False)
    
    # --- CORRECTIF : Marqueur de distillation pour le pipeline ---
    distilled = Column(Boolean, default=False, nullable=False)

class ArticleClean(Base):
    """Données purifiées prêtes pour l'analyse investigative."""
    __tablename__ = "articles_clean"
    __table_args__ = {'extend_existing': True}
    id = Column(Integer, primary_key=True, autoincrement=True)
    article_page_id = Column(Integer, ForeignKey("article_pages.id"), nullable=True)
    source_id = Column(String(50), nullable=False)
    url = Column(String(1024), nullable=False, unique=True)
    title = Column(String(512), nullable=True)
    body_text = Column(Text, nullable=True)
    score = Column(Integer, default=0) # Pour le tri par pertinence
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    osint_meta = Column(JSON, nullable=True)

class ParsedArticle(Base):
    """Données pour le site ba7ath."""
    __tablename__ = "parsed_articles"
    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey("articles_raw.id"), unique=True)
    source_id = Column(String(50))
    title = Column(String(512))
    body_text = Column(Text)
    parsed_at = Column(DateTime, default=datetime.utcnow)
    raw_info = relationship("ArticleRaw")