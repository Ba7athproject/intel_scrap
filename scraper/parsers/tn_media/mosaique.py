import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def extract_links_mosaique_json(html_content: str, base_url: str):
    """
    Extrait les articles directement du bloc JSON Next.js de Mosaique FM.
    Plus fiable et 100% insensible aux changements de design.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    script = soup.find('script', id='__NEXT_DATA__')
    
    if not script:
        return []
        
    try:
        data = json.loads(script.string)
        # On cible le cœur de la donnée Next.js
        items = data.get('props', {}).get('pageProps', {}).get('pagedata', {}).get('items', [])
        
        links = []
        for item in items:
            path = item.get('link')
            if path:
                links.append({
                    "url": urljoin(base_url, path),
                    "text": item.get('title', '')
                })
        return links
    except Exception:
        return []