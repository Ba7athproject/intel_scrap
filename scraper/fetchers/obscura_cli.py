# scraper/fetchers/obscura_cli.py
import subprocess
import json
import os
import logging
import requests
import re
from typing import Literal, Optional, Dict, Any, List
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

# Configuration des types pour la navigation
WaitUntil = Literal["load", "domcontentloaded", "networkidle0"]

class ObscuraFetcher:
    """
    Orchestrateur de collecte pour le projet ba7ath.
    Intègre une gestion de liste noire pour éviter les sites bloquants (ex: TAP).
    """
    
    def __init__(self, 
                 binary: Optional[str] = None, 
                 node_worker_path: str = "scraper/fetchers/playwright_worker.mjs"):
        """
        Initialise l'orchestrateur avec ses outils et sa liste noire.
        """
        self.binary = binary or "obscura"
        self.node_worker_path = node_worker_path
        
        # Liste noire des domaines posant problème (Paywalls, Timeouts, Anti-bots agressifs)
        self.blacklist = [
            "tap.info.tn",      # Nécessite un abonnement, provoque des Timeouts
            "rnu.tn",           # Souvent instable pour le scraping intensif
            "facebook.com",     # Requiert une gestion spécifique des cookies/sessions
        ]

    def _is_blacklisted(self, url: str) -> bool:
        """
        Vérifie si l'URL appartient à un domaine de la liste noire.
        """
        domain = urlparse(url).netloc
        return any(bad_domain in domain for bad_domain in self.blacklist)

    def fetch_html(self, url: str, wait_until: WaitUntil = "networkidle0") -> str:
        """
        MODE HYBRIDE : Tente Obscura CLI, et bascule sur Requests si le body est vide.
        Indispensable pour Nawaat/BusinessNews qui bloquent le headless mais acceptent le statique.
        """
        if self._is_blacklisted(url):
            logging.warning(f"[SKIP] Domaine en liste noire : {url}")
            return ""

        # 1. Tentative via Obscura CLI (Binaire)
        html = ""
        cmd = [
            self.binary, "fetch", url,
            "--dump", "html",
            "--wait-until", wait_until,
        ]
        
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=60
            )
            html = proc.stdout
        except Exception as e:
            logging.error(f"Obscura CLI Error ({url}): {e}")

        # 2. VERIFICATION DU CONTENU (Detection de "Body Vide")
        # Si le body est quasi vide (ex: <form></form>), c'est un echec de rendu ou un blocage.
        is_empty_body = False
        if html:
            body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL | re.IGNORECASE)
            if body_match:
                body_content = body_match.group(1).strip()
                if len(body_content) < 200: # Seuil arbitraire pour un body "réel"
                    is_empty_body = True
            else:
                is_empty_body = True

        # 3. FALLBACK SUR REQUESTS (Statique)
        if not html or is_empty_body:
            logging.info(f"[FALLBACK] Tentative statique via Requests pour {url}")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            try:
                resp = requests.get(url, headers=headers, timeout=15)
                if resp.status_code == 200:
                    return resp.text
            except Exception as e:
                logging.error(f"Fallback Requests failed for {url}: {e}")
        
        return html

    def fetch_dynamic(self, url: str) -> Dict[str, Any]:
        """
        MODE COMPLEXE : Pilote Playwright pour le contenu dynamique.
        """
        if self._is_blacklisted(url):
            return {"error": "Blacklisted domain", "url": url, "content": ""}

        if not os.path.exists(self.node_worker_path):
            raise FileNotFoundError(f"Worker introuvable : {self.node_worker_path}")

        cmd = ["node", self.node_worker_path, url]

        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True,
                encoding="utf-8", errors="replace", check=True
            )
            data = json.loads(proc.stdout)
            
            if "error" in data:
                logging.error(f"[WORKER ERROR] {url}: {data['error']}")
                return {"error": data["error"], "url": url, "content": ""}
                
            return data

        except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
            logging.error(f"[FETCH ERROR] {url}: {str(e)}")
            return {"error": str(e), "url": url, "content": ""}

    def process_bulk_urls(self, urls: List[str]) -> List[Dict[str, Any]]:
        """
        Traitement parallèle de masse (Concurrence limitée à 4 pour Obscura).
        """
        # Filtrage préventif des URLs en liste noire avant de lancer les threads
        clean_urls = [u for u in urls if not self._is_blacklisted(u)]
        skipped_count = len(urls) - len(clean_urls)
        
        if skipped_count > 0:
            print(f"[INFO] {skipped_count} URLs ignorées (Liste noire).")

        with ThreadPoolExecutor(max_workers=4) as executor:
            # On utilise self.fetch_dynamic pour traiter chaque URL
            results = list(executor.map(self.fetch_dynamic, clean_urls))
        return results

# --- Exemple d'utilisation pédagogique ---
if __name__ == "__main__":
    fetcher = ObscuraFetcher()
    
    # Test d'évitement
    test_tap = "https://www.tap.info.tn/ar/actualite"
    print(f"[TEST] Tentative sur TAP : {fetcher.fetch_dynamic(test_tap).get('error')}")
    
    # Test normal
    test_url = "https://www.mosaiquefm.net"
    print(f"[TEST] Mode simple sur Mosaique : {len(fetcher.fetch_html(test_url))} octets.")