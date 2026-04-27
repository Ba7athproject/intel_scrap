# api/dependencies.py
from scraper.storage.db import SessionLocal

def get_db():
    """
    Générateur de session de base de données.
    Utilisé comme dépendance dans les routes FastAPI.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()