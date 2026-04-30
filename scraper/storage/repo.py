# scraper/storage/repo.py
from datetime import datetime, timezone
from typing import Optional, List
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import select, update

from scraper.storage.db import SessionLocal, Base, engine
from scraper.storage.models import RawPage, ArticleRaw, ArticlePage, ArticleClean

def init_db():
    """Initialise la base de données."""
    Base.metadata.create_all(bind=engine)

@contextmanager
def get_session():
    """Gestionnaire de contexte pour les sessions SQLAlchemy."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()

# === RawPage ===

def save_raw_page(
    source_id: str,
    section_id: Optional[str],
    url: str,
    html: str,
    status: Optional[int] = None,
) -> RawPage:
    with get_session() as session:
        try:
            page = RawPage(
                source_id=source_id,
                section_id=section_id,
                url=url,
                html=html,
                status=status,
            )
            session.add(page)
            session.flush() 
            return page
        except IntegrityError:
            session.rollback()
            # On met à jour l'existant avec le nouveau HTML et la nouvelle date
            stmt = (
                update(RawPage)
                .where(RawPage.url == url)
                .values(
                    html=html,
                    status=status,
                    fetched_at=datetime.now(timezone.utc)
                )
            )
            session.execute(stmt)
            # Récupération pour retour
            stmt_sel = select(RawPage).where(RawPage.url == url)
            return session.execute(stmt_sel).scalar_one_or_none()

# === ArticleRaw ===

def save_article_raw(
    source_id: str,
    section_id: Optional[str],
    url: str,
    title: Optional[str] = None,
) -> ArticleRaw:
    with get_session() as session:
        try:
            art = ArticleRaw(
                source_id=source_id,
                section_id=section_id,
                url=url,
                title=title,
            )
            session.add(art)
            session.flush()
            return art
        except IntegrityError:
            # CRITIQUE : Rollback nécessaire ici aussi
            session.rollback()
            stmt = select(ArticleRaw).where(ArticleRaw.url == url)
            return session.execute(stmt).scalar_one_or_none()

def get_unfetched_articles(limit: int = 20) -> List[ArticleRaw]:
    with SessionLocal() as session:
        stmt = (
            select(ArticleRaw)
            .where(ArticleRaw.fetched == False)
            .limit(limit)
        )
        return session.execute(stmt).scalars().all()

def mark_article_fetched(article_id: int):
    with get_session() as session:
        stmt = (
            update(ArticleRaw)
            .where(ArticleRaw.id == article_id)
            .values(fetched=True)
        )
        session.execute(stmt)

# === ArticlePage ===

def save_article_page(
    article_id: int,
    source_id: str,
    url: str,
    html: str,
    status: Optional[int] = None,
) -> ArticlePage:
    with get_session() as session:
        page = ArticlePage(
            article_id=article_id,
            source_id=source_id,
            url=url,
            html=html,
            status=status,
        )
        session.add(page)
        session.flush()
        return page

def get_article_pages_by_source(source_id: str, limit: int = 50) -> List[ArticlePage]:
    with SessionLocal() as session:
        stmt = (
            select(ArticlePage)
            .where(ArticlePage.source_id == source_id)
            .limit(limit)
        )
        return session.execute(stmt).scalars().all()

# === ArticleClean ===

def save_article_clean(
    article_page_id: int,
    source_id: str,
    url: str,
    title: Optional[str],
    published_at: Optional[datetime],
    body_text: Optional[str],
    language: Optional[str],
) -> ArticleClean:
    with get_session() as session:
        try:
            art = ArticleClean(
                article_page_id=article_page_id,
                source_id=source_id,
                url=url,
                title=title,
                published_at=published_at,
                body_text=body_text,
                language=language,
            )
            session.add(art)
            session.flush()
            return art
        except IntegrityError:
            # Obligatoire : Rollback la transaction brisée
            session.rollback()
            # On récupère l'existant. Grâce à expire_on_commit=False dans db.py,
            # cet objet restera lisible après le return.
            stmt = select(ArticleClean).where(ArticleClean.url == url)
            existing = session.execute(stmt).scalar_one_or_none()
            return existing