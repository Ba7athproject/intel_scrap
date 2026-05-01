# scraper/storage/models.py
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Float, UniqueConstraint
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

    # --- NOUVEAU : Lien bidirectionnel vers les entités extraites ---
    entities = relationship("ArticleEntity", back_populates="article", cascade="all, delete-orphan")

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

# ==============================================================================
# 🧠 ARCHITECTURE OSINT : GRAPHES DE CONNAISSANCES (NER & RELATIONS)
# ==============================================================================

class Entity(Base):
    """
    Table des Nœuds (Nodes) : Stocke les entités uniques (Personnes, Organisations, Lieux).
    """
    __tablename__ = "entities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), index=True, nullable=False)
    normalized_name = Column(String(255), index=True, unique=True, nullable=False)
    entity_type = Column(String(50), index=True, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    article_links = relationship("ArticleEntity", back_populates="entity", cascade="all, delete-orphan")
    relations_as_source = relationship("Relationship", foreign_keys="Relationship.source_id", back_populates="source_entity", cascade="all, delete-orphan")
    relations_as_target = relationship("Relationship", foreign_keys="Relationship.target_id", back_populates="target_entity", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Entity(name='{self.name}', type='{self.entity_type}')>"


class ArticleEntity(Base):
    """
    Table Pivot (Context) : Relie une Entité à un Article purifié.
    Permet de documenter la fréquence d'apparition.
    """
    __tablename__ = "article_entities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("articles_clean.id", ondelete="CASCADE"), nullable=False)
    entity_id = Column(Integer, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False)
    frequency = Column(Integer, default=1)

    __table_args__ = (UniqueConstraint('article_id', 'entity_id', name='uix_article_entity'), {'extend_existing': True})

    article = relationship("ArticleClean", back_populates="entities")
    entity = relationship("Entity", back_populates="article_links")


class Relationship(Base):
    """
    Table des Arêtes (Edges) : Stocke les liens factuels entre deux entités.
    Fournit la preuve documentaire (context_snippet) extraite par l'IA.
    """
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(Integer, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False)
    target_id = Column(Integer, ForeignKey("entities.id", ondelete="CASCADE"), nullable=False)
    relation_type = Column(String(100), index=True, nullable=False)
    
    article_id = Column(Integer, ForeignKey("articles_clean.id", ondelete="CASCADE"), nullable=False)
    confidence_score = Column(Float, default=1.0)
    context_snippet = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    source_entity = relationship("Entity", foreign_keys=[source_id], back_populates="relations_as_source")
    target_entity = relationship("Entity", foreign_keys=[target_id], back_populates="relations_as_target")

    def __repr__(self):
        return f"<Relationship({self.source_id} -[{self.relation_type}]-> {self.target_id})>"