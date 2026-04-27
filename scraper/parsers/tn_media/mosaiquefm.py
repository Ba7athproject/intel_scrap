# scraper/parsers/tn_media/mosaiquefm.py
from datetime import datetime
from typing import Optional, Dict, Any
import json
import html as html_module
from selectolax.parser import HTMLParser


def parse_mosaique_article(html: str) -> Dict[str, Any]:
    """
    Analyse le HTML d'un article Mosaique FM.
    Stratégie : 
    1. Extraction précise du bloc __NEXT_DATA__ (JSON interne).
    2. Fallback sur le JSON-LD (Schema.org).
    3. Fallback sur les Meta tags (OpenGraph).
    4. Extraction de secours via le DOM (Sélecteurs CSS).
    """
    result = {
        "title": None,
        "published_at": None,
        "body_text": None,
        "language": "ar",
    }

    tree = HTMLParser(html)

    # === 1. Extraction du bloc __NEXT_DATA__ (Le plus fiable) ===
    # Note : L'ID exact dans le HTML est "__NEXT_DATA__" (avec doubles underscores)
    next_data_script = tree.css_first('script[id="__NEXT_DATA__"]')
    article_data = {}

    if next_data_script:
        try:
            parsed = json.loads(next_data_script.text())
            # Chemin exact vérifié : props -> pageProps -> pagedata (tout en minuscules)
            article_data = parsed.get("props", {}).get("pageProps", {}).get("pagedata", {}).get("article", {})
        except (json.JSONDecodeError, KeyError):
            article_data = {}

    # === 2. Extraction du Titre ===
    # Priorité : JSON Next.js > Meta OG > Title tag
    result["title"] = article_data.get("title")
    
    if not result["title"]:
        og_node = tree.css_first('meta[property="og:title"]')
        result["title"] = og_node.attributes.get("content") if og_node else None
        
    if not result["title"]:
        title_tag = tree.css_first("title")
        result["title"] = title_tag.text(strip=True).split('|')[0].strip() if title_tag else None

    # === 3. Extraction de la Date ===
    # Dans le flux réel, la date est dans article -> startPublish -> date
    start_publish = article_data.get("startPublish")
    if isinstance(start_publish, dict):
        raw_date = start_publish.get("date")
        if raw_date:
            result["published_at"] = parse_mosaique_date(raw_date)
    
    # Fallback JSON-LD (Headline & Date)
    if not result["published_at"] or not result["title"]:
        json_ld_script = tree.css_first('script[type="application/ld+json"]')
        if json_ld_script:
            try:
                ld_data = json.loads(json_ld_script.text())
                items = ld_data if isinstance(ld_data, list) else [ld_data]
                for item in items:
                    if item.get("@type") == "NewsArticle":
                        if not result["title"]: result["title"] = item.get("headline")
                        if not result["published_at"]: 
                            result["published_at"] = parse_iso_date(item.get("datePublished"))
                        break
            except Exception:
                pass

    # === 4. Extraction du Corps de Texte ===
    # Tentative A : Depuis la clé 'description' du JSON (contient le HTML de l'article)
    content_source = article_data.get("description")
    if content_source:
        result["body_text"] = extract_text_from_html(content_source)

    # Tentative B : Fallback DOM (Si le JSON est incomplet)
    # On fouille les conteneurs classiques de Mosaique FM
    if not result["body_text"]:
        content_node = tree.css_first("article, .content-article, .article-body")
        if content_node:
            paragraphs = []
            for p in content_node.css("p"):
                txt = p.text(strip=True)
                # Filtre les éléments parasites
                if len(txt) > 25 and not any(skip in txt for skip in ["إشترك", "تابعنا", "الأكثر قراءة"]):
                    paragraphs.append(txt)
            
            if paragraphs:
                result["body_text"] = "\n\n".join(paragraphs)
            else:
                # Si pas de balises <p>, on extrait tout le texte avec séparateur
                result["body_text"] = content_node.text(separator='\n', strip=True)

    return result


def extract_text_from_html(html_content: str) -> Optional[str]:
    """
    Décode les entités et extrait le texte d'un fragment HTML.
    Utilise '\n\n' comme séparateur pour reconstruire les paragraphes.
    """
    if not html_content:
        return None
    
    # Décodage des entités (ex: \u003cp -> <p)
    decoded = html_module.unescape(html_content)
    
    # On utilise un div parent pour garantir la structure
    temp_tree = HTMLParser(f"<div>{decoded}</div>")
    
    # Extraction avec séparateur de paragraphe
    text = temp_tree.text(separator='\n\n', strip=True)
    
    return text if len(text) > 10 else None


def parse_mosaique_date(raw: str) -> Optional[datetime]:
    """Parse le format Mosaique : 2026-04-26 09:55:00.000000"""
    if not raw:
        return None
    try:
        # On tronque à 19 caractères pour garder YYYY-MM-DD HH:MM:SS
        return datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


def parse_iso_date(raw: str) -> Optional[datetime]:
    """Parse le format ISO Schema.org : 2026-04-26T09:55:00+00:00"""
    if not raw:
        return None
    try:
        raw = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(raw[:26])
        return dt.replace(tzinfo=None)  # Stockage en UTC naïf
    except (ValueError, TypeError):
        return None