# api/routes/pipelines.py
import asyncio
import logging
from fastapi import APIRouter, Request, BackgroundTasks
from sse_starlette.sse import EventSourceResponse

# --- IMPORTS DES MOTEURS BA7ATH ---
# On centralise les imports depuis tes pipelines éprouvés
from scraper.pipelines.articles import (
    crawl_sections as crawl_all_sections, 
    discover_articles_from_sections,
    crawl_articles_massively 
)
from scraper.pipelines.distiller import distill_all_pages

logger = logging.getLogger("Ba7athAPI")
router = APIRouter(prefix="/pipelines", tags=["Engine"])

# File d'attente globale pour les logs SSE
log_queue = asyncio.Queue()

async def emit_log(message: str):
    """Injecte un message dans le flux SSE du Dashboard."""
    await log_queue.put(message)

# --- WRAPPERS DE TÂCHES (Background) ---
# Note : Le store useBa7athStore.js écoute les mots [FIN] ou [SUCCESS] 
# pour repasser les boutons en mode "Play".

async def task_crawl_media():
    try:
        await emit_log("[START] Lancement du crawler de rubriques...")
        await crawl_all_sections() 
        await emit_log("[FIN] Les rubriques sont à jour.")
    except Exception as e:
        await emit_log(f"[ERREUR CRITIQUE] Crawl Media : {str(e)}")
    finally:
        await emit_log("___PIPELINE_END___")

async def task_discover():
    try:
        await emit_log("[START] Analyse des rubriques pour nouveaux articles...")
        await discover_articles_from_sections()
        await emit_log("[FIN] Phase de découverte terminée.")
    except Exception as e:
        await emit_log(f"[ERREUR CRITIQUE] Discovery : {str(e)}")

# --- WRAPPERS DE TÂCHES (Background) ---

async def task_crawl_media():
    try:
        await emit_log("[START] Lancement du crawler de rubriques...")
        await crawl_all_sections() 
        await emit_log("[FIN] Les rubriques sont à jour.")
    except Exception as e:
        await emit_log(f"[ERREUR CRITIQUE] Crawl Media : {str(e)}")
    finally:
        await emit_log("___PIPELINE_END___")

async def task_discover():
    try:
        await emit_log("[START] Analyse des rubriques pour nouveaux articles...")
        await discover_articles_from_sections()
        await emit_log("[FIN] Phase de découverte terminée.")
    except Exception as e:
        await emit_log(f"[ERREUR CRITIQUE] Discovery : {str(e)}")
    finally:
        await emit_log("___PIPELINE_END___")

async def task_crawl_articles():
    """Tâche de capture massive (Bouton 'Crawler' du Dashboard)"""
    try:
        await emit_log("[START] Lancement de la capture massive (HTML)...")
        # Cette fonction puise dans article_pages pour télécharger les contenus
        await crawl_articles_massively() 
        await emit_log("[FIN] Capture terminée. Les articles sont en zone 'Brut'.")
    except Exception as e:
        await emit_log(f"[ERREUR CRITIQUE] Crawler : {str(e)}")
    finally:
        # Crucial pour débloquer l'UI si le script s'arrête
        await emit_log("___PIPELINE_END___")

async def task_distill():
    try:
        await emit_log("[START] Lancement de la distillation (Scoring & IA)...")
        await distill_all_pages(limit=100)
        # On s'assure d'envoyer [FIN] pour que le store libère le bouton
        await emit_log("[FIN] Purification terminée.")
    except Exception as e:
        await emit_log(f"[ERREUR CRITIQUE] Distillation : {str(e)}")
    finally:
        await emit_log("___PIPELINE_END___")

# --- ENDPOINTS DE COMMANDE ---
# Vérifie que dans ton App.jsx, les taskName correspondent bien à ces routes

@router.post("/run/crawl-media")
async def run_crawl_media(bt: BackgroundTasks):
    bt.add_task(task_crawl_media)
    return {"status": "started", "pipeline": "crawl-media"}

@router.post("/run/discover")
async def run_discover(bt: BackgroundTasks):
    bt.add_task(task_discover)
    return {"status": "started", "pipeline": "discover"}

@router.post("/run/crawl-articles")
async def run_crawl_articles(bt: BackgroundTasks):
    """Route pour l'unité 'Crawler' - Appellée via /api/pipelines/run/crawl-articles"""
    bt.add_task(task_crawl_articles)
    return {"status": "started", "pipeline": "crawl-articles"}

@router.post("/run/distill")
async def run_distill(bt: BackgroundTasks):
    """Route pour l'unité 'Distiller' - Appellée via /api/pipelines/run/distill"""
    bt.add_task(task_distill)
    return {"status": "started", "pipeline": "distill"}
    
async def log_generator(request: Request):
    while True:
        if await request.is_disconnected():
            logger.info("Client déconnecté du flux SSE.")
            break
        try:
            msg = await asyncio.wait_for(log_queue.get(), timeout=1.0)
            yield { "event": "message", "data": msg }
        except asyncio.TimeoutError:
            yield {"comment": "ba7ath-heartbeat"}

@router.get("/stream")
async def stream_logs(request: Request):
    return EventSourceResponse(log_generator(request))