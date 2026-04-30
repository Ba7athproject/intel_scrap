# scraper/parsers/generic.py
import logging
from typing import List, Dict
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

def extract_links_generic(html: str, base_url: str, link_selector: str = "") -> List[Dict[str, str]]:
    """
    Parseur générique Ba7ath : Mode "Aspiration Intégrale" (Chalutier).
    Ignore les sélecteurs CSS (trop fragiles) et aspire absolument tous les liens.
    L'intelligence de filtrage (slug tracking) fera le tri ensuite.
    """
    links_data = []
    seen_urls = set()
    
    try:
        soup = BeautifulSoup(html, "html.parser")
        # Extraction du domaine de base pour la sécurité anti-fuite
        base_domain = urlparse(base_url).netloc.replace("www.", "")
        
        # ASPIRATION TOTALE DE TOUS LES LIENS (On abandonne les sélecteurs TOML)
        elements = soup.find_all("a", href=True)
            
        for tag in elements:
            href = str(tag.get("href")).strip()
            
            # Rejet du bruit HTML immédiat (ancres locales, JS, emails)
            if not href or href.startswith(("#", "javascript:", "mailto:")):
                continue
                
            # Résolution des URLs relatives
            full_url = urljoin(base_url, href)
            
            # Sécurité anti-fuite : on ne sort pas du domaine du média cible
            href_domain = urlparse(full_url).netloc.replace("www.", "")
            if base_domain not in href_domain:
                continue
            
            # Dédoublonnage instantané pour alléger la file d'attente
            if full_url in seen_urls:
                continue
                
            seen_urls.add(full_url)
            
            # Nettoyage propre du texte du lien (souvent utile comme titre temporaire)
            text = " ".join(tag.get_text(strip=True).split())
            
            links_data.append({
                "url": full_url,
                "text": text
            })
            
    except Exception as e:
        logger.error(f"Erreur d'extraction générique sur {base_url} : {e}")
        
    return links_data