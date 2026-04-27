# scraper/exporters/geojson.py
import json
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleClean

def export_articles_to_geojson(output_path: str = "ba7ath_map.geojson"):
    """
    Génère un fichier GeoJSON en sélectionnant la localisation la plus pertinente 
    par article pour éviter la surcharge de la carte.
    """
    geojson = {"type": "FeatureCollection", "features": []}

    with SessionLocal() as session:
        # Récupération des articles ayant subi l'enrichissement OSINT
        articles = session.query(ArticleClean).filter(ArticleClean.osint_meta.isnot(None)).all()
        
        if not articles:
            print("[DEBUG] Aucun article avec osint_meta trouvé en base.")
            return

        print(f"[DEBUG] Articles analysés pour export : {len(articles)}")
        
        points_count = 0
        for art in articles:
            meta = art.osint_meta
            
            # Gestion de la sérialisation SQLite
            if isinstance(meta, str):
                meta = json.loads(meta)
            
            locations = meta.get("locations", [])
            
            if not locations:
                continue

            # --- LOGIQUE DE PRÉCISION OSINT ---
            # On trie les localisations par priorité (2 = Titre, 1 = Corps)
            # et on ne garde que la meilleure pour éviter les doublons sur Tunis
            best_location = sorted(locations, key=lambda x: x.get('priority', 0), reverse=True)[0]

            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(best_location["lon"]), float(best_location["lat"])]
                },
                "properties": {
                    "title": art.title,
                    "url": art.url,
                    "city": best_location["city"],
                    "alerts": meta.get("alerts", []),
                    "date": art.published_at.isoformat() if art.published_at else None,
                    "priority": best_location.get("priority", 1)
                }
            }
            geojson["features"].append(feature)
            points_count += 1

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False, indent=2)
    
    print(f"[OK] {points_count} points de données uniques exportés dans : {output_path}")

if __name__ == "__main__":
    export_articles_to_geojson()