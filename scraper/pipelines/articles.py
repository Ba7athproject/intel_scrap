# scraper/pipelines/articles.py
import re
import asyncio
import random
import logging
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from typing import Dict, Any, List

from scraper.fetchers.obscura_cli import ObscuraFetcher
from scraper.core.settings import iter_enabled_sources
from scraper.storage.repo import (
    init_db,
    save_raw_page,
    save_article_raw,
    get_unfetched_articles,
    save_article_page,
    mark_article_fetched,
)
from scraper.storage.db import SessionLocal
from scraper.storage.models import RawPage
# from api.routes.pipelines import emit_log  # Supprimé car circulaire au niveau module
from scraper.parsers.tn_media.mosaique import extract_links_mosaique_json
from scraper.parsers.generic import extract_links_generic

# --- CONFIGURATION BA7ATH ---
# Timeout global pour le rendu dynamique via Obscura (90s est parfait pour la presse lourde)
GLOBAL_FETCH_TIMEOUT = 90.0
# Nombre de navigateurs simultanés (Workers) : 2 maximum pour garantir la furtivité
MAX_CONCURRENCY = 2
# Jitter (délai aléatoire) pour éviter les attaques simultanées sur le port CDP
JITTER_MIN = 2.0
JITTER_MAX = 5.0

def build_section_urls(source: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Construit les URLs complètes des rubriques à partir de la configuration.
    """
    base_url = source["base_url"]
    source_id = source["id"]
    sections = source.get("sections", [])
    urls = []
    for sec in sections:
        if not sec.get("enabled", True):
            continue
        section_id = sec["id"]
        path = sec["path"]
        full_url = urljoin(base_url, path)
        urls.append({
            "source_id": source_id,
            "section_id": section_id,
            "url": full_url,
        })
    return urls


async def crawl_sections():
    """
    Fetch les pages de section (rubriques) et les stocke dans raw_pages.
    Converti en async pour le monitoring en temps réel.
    """
    from api.routes.pipelines import emit_log
    init_db()
    fetcher = ObscuraFetcher()
    sources = iter_enabled_sources()
    for src in sources:
        section_targets = build_section_urls(src)
        for target in section_targets:
            url = target["url"]
            msg = f"[INFO] Exploration rubrique {target['source_id']} -> {url}"
            print(msg)
            await emit_log(msg) # Envoi au Dashboard

            try:
                # Utilisation de wait_until pour garantir le chargement des listes d'articles
                # NOUVELLE LIGNE (On attend que le réseau se calme pour que les articles apparaissent)
                html = fetcher.fetch_html(url, wait_until="load")
                if html:
                    save_raw_page(
                        source_id=target["source_id"],
                        section_id=target["section_id"],
                        url=url,
                        html=html,
                        status=200,
                    )
                    await emit_log(f"[OK] Rubrique archivée : {url}")
            except Exception as exc:
                err_msg = f"Échec fetch section {url}: {exc}"
                logging.error(err_msg)
                await emit_log(f"[ERREUR] {err_msg}")


def list_section_pages() -> List[RawPage]:
    """Récupère toutes les pages de section stockées en base."""
    with SessionLocal() as session:
        return session.query(RawPage).all()


def looks_like_article_url(source_base: str, url: str) -> bool:
    """
    Filtre sémantique et technique pour séparer les vrais articles
    des pages de navigation (le 'bruit').
    """
    parsed = urlparse(url)
    path = parsed.path.lower()

    # 1. Vérification du domaine d'origine
    if parsed.netloc and parsed.netloc != urlparse(source_base).netloc:
        return False

    # 2. Liste noire étendue (Le bruit de Mosaïque FM est tenace)
    garbage_patterns = [
        "/equipe/", "/album/", "/video/", "/membre/",
        "/podcasts/", "/videos/", "/rubrique/", "/emission/",
        "/page/", "/direct/", "/flash-infos"
    ]

    # --- CORRECTION DE LA FAILLE ---
    # On rejette STRICTEMENT ET IMMÉDIATEMENT si un motif de la liste noire est présent.
    # Plus d'exception : si c'est une /video/, on bloque, même s'il y a un ID.
    if any(pattern in path for pattern in garbage_patterns):
        return False

    # 3. Signature spécifique Mosaique FM : ID numérique unique
    # Un article valide ressemble à : /ar/rubrique/sous-rubrique/1514583/titre
    if "mosaiquefm.net" in source_base:
        # La Regex cherche un bloc de 6 à 8 chiffres entouré de slashes
        # C'est l'identifiant unique de l'article dans leur CMS.
        has_article_id = bool(re.search(r'/\d{6,8}/', path))

        # Sécurité supplémentaire : on refuse les URLs qui finissent par un petit chiffre (pagination)
        is_pagination = bool(re.search(r'/\d{1,3}$', path))

        return has_article_id and not is_pagination

    # 4. Fallback générique pour les autres sources (TAP, Business News)
    # On exige au moins 3 segments pour éviter les pages de rubriques simples
    segments = [s for s in path.split('/') if s]
    return len(segments) >= 3

async def discover_articles_from_sections():
    """
    Analyse le HTML des rubriques pour alimenter la file d'attente.
    """
    from api.routes.pipelines import emit_log
    init_db()
    fetcher = ObscuraFetcher()
    sources = {s["id"]: s for s in iter_enabled_sources()}
    sections_pages = list_section_pages()

    await emit_log(f"[START] Analyse de {len(sections_pages)} pages de rubriques...")

    for page in sections_pages:
        source = sources.get(page.source_id)
        if not source:
            continue

        base_url = source["base_url"]

        # --- SÉLECTION DU PARSEUR (Spécifique vs Générique) ---
        if "mosaiquefm" in page.source_id:
            # On utilise ton nouveau parseur JSON Next.js
            links = extract_links_mosaique_json(page.html, base_url)
        else:
            # Fallback pour les autres médias tunisiens
            links = extract_links_generic(page.html, base_url)

        count = 0
        for link in links:
            url = link["url"]

            # --- FILTRES BA7ATH ---
            # On garde tes filtres de sécurité pour éviter les doublons et le bruit
            if not looks_like_article_url(base_url, url):
                continue

            if fetcher._is_blacklisted(url):
                continue
            # ----------------------

            art = save_article_raw(
                source_id=page.source_id,
                section_id=page.section_id,
                url=url,
                title=link["text"] if link["text"] else None,
            )
            if art:
                count += 1

        msg = f"[OK] Découverts : {count} candidats sur {page.url}"
        print(msg)
        await emit_log(msg)

    await emit_log("[FIN] Phase de découverte terminée.")

# --- LOGIQUE ASYNCHRONE POUR CRAWL MASSIF ---

async def _fetch_and_save_task(art, semaphore: asyncio.Semaphore, fetcher: ObscuraFetcher):
    """
    Tâche unitaire optimisée : Stratégie "Sniper" (domcontentloaded).
    On n'attend plus le chargement des médias lourds, on capture le texte instantanément.
    """
    from api.routes.pipelines import emit_log
    async with semaphore:
        if fetcher._is_blacklisted(art.url):
            return False

        try:
            delay = random.uniform(JITTER_MIN, JITTER_MAX)
            await asyncio.sleep(delay)

            await emit_log(f"[QUEUE] Extraction : {art.url[:50]}...")

            loop = asyncio.get_event_loop()

            # --- PIVOT TACTIQUE BA7ATH ---
            # On utilise une fonction encapsulée pour appeler fetch_html avec l'option rapide
            def quick_fetch():
                return fetcher.fetch_html(art.url, wait_until="domcontentloaded")

            # Le timeout est réduit : si le texte n'est pas là en 45s, c'est mort.
            html_content = await asyncio.wait_for(
                loop.run_in_executor(None, quick_fetch),
                timeout=45.0
            )

            if html_content:
                save_article_page(
                    article_id=art.id,
                    source_id=art.source_id,
                    url=art.url,
                    html=html_content,
                    status=200,
                )
                mark_article_fetched(art.id)

                # Récupération d'un bout d'URL pour faire un beau titre dans le log
                short_title = art.url.split('/')[-1][:30]
                await emit_log(f"[SUCCÈS] Archivé : {short_title}...")
                return True
            else:
                await emit_log(f"⚠️ ÉCHEC : Page blanche retournée pour {art.url[:30]}")
                return False

        except asyncio.TimeoutError:
            await emit_log(f"[TIMEOUT] Cible trop lourde (45s) : {art.url[:40]}")
            logging.error(f"Timeout sur l'URL : {art.url}")
            return False
        except Exception as exc:
            logging.error(f"Incident technique sur {art.url} : {exc}")
            await emit_log(f"[ERREUR] Incident sur l'ID source {art.source_id}")
            return False


async def crawl_articles_massively(limit: int = 100):
    """
    Orchestrateur principal de masse.
    Répartit la charge entre les workers Obscura de manière sécurisée.
    """
    from api.routes.pipelines import emit_log
    init_db()
    fetcher = ObscuraFetcher()
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

    all_pending = get_unfetched_articles(limit=limit)
    articles = [art for art in all_pending if not fetcher._is_blacklisted(art.url)]

    skipped = len(all_pending) - len(articles)
    if skipped > 0:
        await emit_log(f"[INFO] {skipped} articles ignorés (Filtre préventif).")

    if not articles:
        await emit_log("[STOP] Aucun article valide dans la file d'attente.")
        return

    await emit_log(f"[RUN] Lancement de la moissonneuse : {len(articles)} cibles.")

    tasks = [_fetch_and_save_task(art, semaphore, fetcher) for art in articles]
    await asyncio.gather(*tasks)

    await emit_log(f"[FIN] Moissonnage terminé.")


def crawl_articles(limit: int = 20):
    """Point d'entrée pour la CLI Typer."""
    asyncio.run(crawl_articles_massively(limit=limit))
