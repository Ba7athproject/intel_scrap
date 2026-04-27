# scraper/pipelines/normalize.py
from typing import List

from scraper.storage.repo import (
    init_db,
    get_article_pages_by_source,
    save_article_clean,
)
from scraper.parsers.tn_media.mosaiquefm import parse_mosaique_article

def normalize_mosaique(limit: int = 50):
    """
    Normalise les articles Mosaique en ArticleClean (titre, date, texte).
    """
    init_db()
    pages = get_article_pages_by_source("mosaiquefm", limit=limit)
    print(f"[INFO] Found {len(pages)} Mosaique article pages to normalize")

    for page in pages:
        print(f"[INFO] Normalize {page.url}")
        data = parse_mosaique_article(page.html)
        art_clean = save_article_clean(
            article_page_id=page.id,
            source_id=page.source_id,
            url=page.url,
            title=data.get("title"),
            published_at=data.get("published_at"),
            body_text=data.get("body_text"),
            language=data.get("language"),
        )
        print(f"[OK] Saved ArticleClean id={art_clean.id} url={art_clean.url}")