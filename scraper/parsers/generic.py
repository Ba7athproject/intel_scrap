# scraper/parsers/generic.py
from typing import List, Dict
from urllib.parse import urljoin
from selectolax.parser import HTMLParser

def extract_links_generic(html: str, base_url: str) -> List[Dict[str, str]]:
    """
    Parse générique : extrait tous les liens internes plausibles comme articles.
    On filtrera ensuite par domaine / patterns.
    """
    tree = HTMLParser(html)
    links = []
    for a in tree.css("a"):
        href = a.attributes.get("href")
        if not href:
            continue
        href = href.strip()
        # Ignorer ancres et JS
        if href.startswith("#") or href.startswith("javascript:"):
            continue
        full_url = urljoin(base_url, href)
        text = (a.text() or "").strip()
        links.append({"url": full_url, "text": text})
    return links