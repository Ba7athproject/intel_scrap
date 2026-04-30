# scraper/pipelines/articles.py
import re
import asyncio
import random
import logging
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from typing import Dict, Any, List
from sqlalchemy import desc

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
logger = logging.getLogger(__name__)

async def safe_log(msg: str):
    """
    Envoie le log à la console système ET à l'interface React.
    Garantit que le scraper ne plante jamais à cause d'une déconnexion UI.
    """
    # 1. Trace console absolue et horodatée
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
    
    # 2. Envoi non-bloquant au Dashboard
    try:
        from api.routes.pipelines import emit_log
        await asyncio.wait_for(emit_log(msg), timeout=2.0)
    except Exception as e:
        # On n'étouffe plus l'erreur, on l'affiche dans le terminal pour le diagnostic
        print(f"⚠️ [ERREUR SSE] L'interface n'a pas reçu le log: {repr(e)}")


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
    """Phase 1 : Capture des rubriques (Deep Crawl)"""
    await asyncio.sleep(1.0)
    init_db()
    fetcher = ObscuraFetcher()
    sources = iter_enabled_sources()
    
    try:
        for src in sources:
            section_targets = build_section_urls(src)
            for target in section_targets:
                url = target["url"]
                await safe_log(f"[INFO] Deep Crawl rubrique {target['source_id']} -> {url}")

                try:
                    loop = asyncio.get_running_loop()
                    
                    # --- AMÉLIORATION TACTIQUE : On force l'attente du rendu JS ---
                    def fetch_deep():
                        # On attend que le réseau soit totalement inactif (networkidle)
                        # pour être sûr que les listes d'articles sont chargées.
                        return fetcher.fetch_html(url, wait_until="networkidle")

                    html = await asyncio.wait_for(
                        loop.run_in_executor(None, fetch_deep),
                        timeout=GLOBAL_FETCH_TIMEOUT
                    )

                    if html and len(html) > 5000: # Sécurité : un HTML de moins de 5000 octets est suspect
                        save_raw_page(
                            source_id=target["source_id"],
                            section_id=target["section_id"],
                            url=url,
                            html=html,
                            status=200,
                        )
                        rubrique_name = url.rstrip('/').split('/')[-1] or target['section_id']
                        await safe_log(f"[OK] Rubrique archivée : {rubrique_name} ({len(html)} octets)")
                    else:
                        await safe_log(f"⚠️ [VIDE] Page trop légère ignorée pour {url}")
                
                except Exception as exc:
                    await safe_log(f"[ERREUR] Échec fetch {url}: {exc}")
    except Exception as fatal_error:
        await safe_log(f"🚨 ERREUR CRITIQUE CRAWLER : {str(fatal_error)[:100]}")
    finally:
        await safe_log("[FIN] Exploration des rubriques terminée.")
        

def list_section_pages() -> List[RawPage]:
    """Récupère toutes les pages de section stockées en base."""
    with SessionLocal() as session:
        return session.query(RawPage).all()

import re
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

def looks_like_article_url(source_base: str, url: str) -> bool:
    """
    Filtre OSINT Ba7ath : Cible les véritables enquêtes et bloque le bruit.
    Combine la sécurité de base avec une détection heuristique avancée.
    """
    try:
        parsed_url = urlparse(url)
        parsed_base = urlparse(source_base)
        
        # Sécurité anti-fuite (empêche de cliquer sur des pubs ou liens externes)
        base_domain = parsed_base.netloc.replace("www.", "")
        url_domain = parsed_url.netloc.replace("www.", "")

        if parsed_url.netloc and url_domain != base_domain:
            return False

        url_lower = url.lower()

        # 1. LISTE NOIRE BLINDÉE : On bloque le strict nécessaire PLUS les "hubs"
        garbage_patterns = [
            "/equipe/", "/album/", "/membre/", "/podcasts/", 
            "/videos/", "/emission/", "/page/", "/author/",
            "/category/", "/categories/", "/tag/", "/rubrique/", 
            "wp-json", "xmlrpc",
            # --- Ajouts Spécifiques Inkyfada (Exclusion du bruit documentaire) ---
            "/themes/", "/webdocs/", "/podcast-themes/", 
            "/publications-medias-partenaires/", "most-readed", "/archive/"
        ]

        if any(pattern in url_lower for pattern in garbage_patterns):
            return False

        # --- 2. Spécifique Inkyfada ---
        # Inkyfada utilise un préfixe de langue obligatoire (/fr/, /ar/, /en/) suivi de la date
        if "inkyfada.com" in source_base:
            if bool(re.search(r'/(fr|ar|en)/\d{4}/\d{2}/\d{2}/', url_lower)):
                return True

        # --- 3. Spécifique Mosaïque ---
        if "mosaiquefm.net" in source_base:
            has_article_id = bool(re.search(r'/\d{6,8}/', url_lower))
            is_pagination = bool(re.search(r'/\d{1,3}$', url_lower))
            return has_article_id and not is_pagination

        # --- 4. Signature Universelle Moderne (Nawaat & Business News récent) ---
        # La quasi-totalité de leurs vrais articles contiennent la date dans l'URL.
        # Ex: /2026/04/24/superstition-peche-et-pollution/
        if bool(re.search(r'/\d{4}/\d{2}/\d{2}/', url_lower)):
            return True

        # --- 5. Signature Business News (Archives / Ancien format) ---
        if "businessnews.com.tn" in source_base and bool(re.search(r',\d+,\d+', url_lower)):
            return True

        # --- 6. Filet de sécurité OSINT (Pour les exceptions) ---
        # S'il n'y a pas de date, mais que le dernier segment de l'URL est très long
        # (4 tirets ou plus), c'est statistiquement le titre d'un article.
        path_segments = [s for s in parsed_url.path.split('/') if s]
        if path_segments:
            last_seg = path_segments[-1]
            if last_seg.count("-") >= 4:
                return True

        # Si l'URL ne valide aucune de ces signatures positives, elle est rejetée.
        return False

    except Exception as e:
        # Gestion d'erreurs : on log l'incident sans faire crasher l'aspiration
        logger.error(f"Ba7ath Filter Error sur {url} : {e}")
        return False
            
async def discover_articles_from_sections():
    """
    Analyse le HTML des rubriques pour alimenter la file d'attente.
    """
    await asyncio.sleep(1.0) # Pause tactique anti-race-condition
    init_db()
    fetcher = ObscuraFetcher()
    
    try:
        sources = {s["id"]: s for s in iter_enabled_sources()}
        sections_pages = list_section_pages()

        await safe_log(f"[START] Analyse de {len(sections_pages)} pages de rubriques...")

        for page in sections_pages:
            source = sources.get(page.source_id)
            if not source:
                continue

            base_url = source["base_url"]

            # --- ROUTAGE DES PARSEURS (Intelligence Ba7ath) ---
            if "mosaiquefm" in page.source_id:
                # Utilisation du parseur spécifique pour le JSON/Next.js de Mosaïque FM
                links = extract_links_mosaique_json(page.html, base_url)
            else:
                # Pour tous les autres médias (Business News, Nawaat, etc.)
                # On récupère le sélecteur CSS depuis le TOML (avec 'a[href]' comme filet de sécurité)
                link_selector = source.get("link_selector", "a[href]")
                
                # On injecte le sélecteur dans le parseur générique Selectolax
                links = extract_links_generic(page.html, base_url, link_selector=link_selector)

            count = 0
            for link in links:
                url = link["url"]

                # Application des règles anti-bruit
                if not looks_like_article_url(base_url, url):
                    continue

                if fetcher._is_blacklisted(url):
                    continue

                art = save_article_raw(
                    source_id=page.source_id,
                    section_id=page.section_id,
                    url=url,
                    title=link["text"] if link["text"] else None,
                )
                if art:
                    count += 1

            rubrique_name = page.url.rstrip('/').split('/')[-1]
            if not rubrique_name or rubrique_name == page.source_id:
                rubrique_name = page.section_id
            msg = f"[OK] Découverts : {count} candidats sur {rubrique_name}"
            await safe_log(msg)

    except Exception as e:
        await safe_log(f"🚨 ERREUR CRITIQUE DISCOVERY : {str(e)[:100]}")
    finally:
        await safe_log("[FIN] Phase de découverte terminée.")


async def _fetch_and_save_task(art, semaphore: asyncio.Semaphore, fetcher: ObscuraFetcher):
    """
    Tâche unitaire optimisée : Stratégie "Sniper" (domcontentloaded).
    On n'attend plus le chargement des médias lourds, on capture le texte instantanément.
    """
    async with semaphore:
        if fetcher._is_blacklisted(art.url):
            return False

        try:
            delay = random.uniform(JITTER_MIN, JITTER_MAX)
            await asyncio.sleep(delay)

            await safe_log(f"[QUEUE] Extraction : {art.url[:50]}...")

            loop = asyncio.get_running_loop()

            def quick_fetch():
                return fetcher.fetch_html(art.url, wait_until="domcontentloaded")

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

                short_title = art.url.split('/')[-1][:30]
                await safe_log(f"[SUCCÈS] Archivé : {short_title}...")
                return True
            else:
                await safe_log(f"⚠️ ÉCHEC : Page blanche retournée pour {art.url[:30]}")
                return False

        except asyncio.TimeoutError:
            await safe_log(f"[TIMEOUT] Cible trop lourde (45s) : {art.url[:40]}")
            logging.error(f"Timeout sur l'URL : {art.url}")
            return False
        except Exception as exc:
            logging.error(f"Incident technique sur {art.url} : {exc}")
            await safe_log(f"[ERREUR] Incident sur l'ID source {art.source_id}")
            return False


async def crawl_articles_massively(limit: int = 100):
    """
    Orchestrateur principal de masse.
    Répartit la charge entre les workers Obscura de manière sécurisée.
    """
    await asyncio.sleep(1.0) # Pause tactique anti-race-condition
    init_db()
    fetcher = ObscuraFetcher()
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

    try:
        all_pending = get_unfetched_articles(limit=limit)
        articles = [art for art in all_pending if not fetcher._is_blacklisted(art.url)]

        skipped = len(all_pending) - len(articles)
        if skipped > 0:
            await safe_log(f"[INFO] {skipped} articles ignorés (Filtre préventif).")

        if not articles:
            await safe_log("[STOP] Aucun article valide dans la file d'attente.")
            return

        await safe_log(f"[RUN] Lancement de la moissonneuse : {len(articles)} cibles.")

        tasks = [_fetch_and_save_task(art, semaphore, fetcher) for art in articles]
        await asyncio.gather(*tasks)

    except Exception as e:
        await safe_log(f"🚨 ERREUR CRITIQUE CRAWLER MASSIF : {str(e)[:100]}")
    finally:
        await safe_log(f"[FIN] Moissonnage terminé.")


def crawl_articles(limit: int = 20):
    """Point d'entrée pour la CLI Typer."""
    asyncio.run(crawl_articles_massively(limit=limit))