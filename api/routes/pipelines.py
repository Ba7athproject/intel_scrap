# api/routes/pipelines.py
import asyncio
import logging
from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

# Configuration du logger pour le suivi interne
logger = logging.getLogger("Ba7athAPI")

# Initialisation du routeur avec le préfixe correct
router = APIRouter(prefix="/pipelines", tags=["Engine"])

# File d'attente globale (Shared Queue) pour capturer les logs des scrapers
log_queue = asyncio.Queue()

async def emit_log(message: str):
    """
    Fonction pivot : Elle est appelée par tes scripts (articles.py, distiller.py)
    pour injecter un message dans le flux temps réel du Dashboard.
    """
    await log_queue.put(message)

async def log_generator(request: Request):
    """
    Générateur asynchrone qui distribue les messages au Frontend.
    Gère la déconnexion et le maintien de la session (heartbeat).
    """
    while True:
        # Si le journaliste ferme l'onglet, on arrête la boucle
        if await request.is_disconnected():
            logger.info("Client déconnecté du flux SSE.")
            break
        
        try:
            # On attend un message de la file d'attente pendant 1 seconde
            msg = await asyncio.wait_for(log_queue.get(), timeout=1.0)
            yield {
                "event": "message", # Format standard SSE
                "data": msg
            }
        except asyncio.TimeoutError:
            # Si aucun log n'arrive, on envoie un ping pour garder la connexion vivante
            yield {"comment": "ba7ath-heartbeat"}

@router.get("/stream")
async def stream_logs(request: Request):
    """
    Point d'entrée (Endpoint) pour le Hook React useLogStream.
    Adresse finale : http://localhost:8000/api/pipelines/stream
    """
    return EventSourceResponse(log_generator(request))