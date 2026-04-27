# scraper/core/settings.py
from pathlib import Path
from typing import Any, Dict, List
import tomli

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"
MEDIA_SOURCES_FILE = CONFIG_DIR / "media_sources.toml"

def load_media_sources() -> Dict[str, Any]:
    with MEDIA_SOURCES_FILE.open("rb") as f:
        data = tomli.load(f)
    return data

def iter_enabled_sources() -> List[Dict[str, Any]]:
    data = load_media_sources()
    sources = data.get("sources", [])
    return [s for s in sources if s.get("enabled", True)]