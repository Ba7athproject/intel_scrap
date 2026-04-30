# scraper/exporters/geojson.py
import json
import logging
import random
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleClean

def export_articles_to_geojson(output_path: str = "ba7ath_map.geojson"):
    """
    Génère le fichier GeoJSON pivot pour le Dashboard Ba7ath.
    
    Améliorations incluses :
    1. Mapping sémantique : risk_tag pour le filtrage React.
    2. Jittering : évite la superposition des points.
    3. Robustesse : gestion sécurisée des attributs manquants (date).
    """
    geojson = {"type": "FeatureCollection", "features": []}

    with SessionLocal() as session:
        # Récupération des articles purifiés ayant des métadonnées OSINT
        articles = session.query(ArticleClean).filter(ArticleClean.osint_meta.isnot(None)).all()
        
        if not articles:
            logging.info("[EXPORT] Aucun article géolocalisé trouvé en base.")
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(geojson, f)
            return 0

        points_count = 0
        for art in articles:
            meta = art.osint_meta
            
            # Désérialisation sécurisée
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except Exception as e:
                    logging.error(f"Erreur décodage JSON pour article {art.id}: {e}")
                    continue
            
            locations = meta.get("locations", [])
            if not locations:
                continue

            # --- LOGIQUE DE PRÉCISION OSINT ---
            best_location = sorted(locations, key=lambda x: x.get('priority', 0), reverse=True)[0]

            # --- DÉSENTRELACEMENT (JITTERING) ---
            lon = float(best_location["lon"]) + random.uniform(-0.005, 0.005)
            lat = float(best_location["lat"]) + random.uniform(-0.005, 0.005)

            # --- RÉCUPÉRATION SÉCURISÉE DE LA DATE ---
            # On tente de récupérer 'published_at', sinon 'created_at', sinon None
            date_obj = getattr(art, 'published_at', getattr(art, 'created_at', None))
            formatted_date = date_obj.isoformat() if date_obj and hasattr(date_obj, 'isoformat') else None

            # --- MAPPING SÉMANTIQUE POUR REACT ---
            alerts_raw = meta.get("alerts", [])
            alerts_upper = [a.upper() for a in alerts_raw]
            risk_tag = "Général"
            
            if any("CORRUPTION" in a or "MALVERSATION" in a for a in alerts_upper):
                risk_tag = "Corruption"
            elif any("GCT" in a or "POLLUTION" in a or "CHIMIQUE" in a for a in alerts_upper):
                risk_tag = "GCT"
            elif any("ECONOMY" in a or "FINANCE" in a or "COMMERCE" in a for a in alerts_upper):
                risk_tag = "Economy"

            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [lon, lat]
                },
                "properties": {
                    "title": art.title,
                    "url": art.url,
                    "city": best_location["city"],
                    "risk_tag": risk_tag, 
                    "alerts": alerts_raw,
                    "date": formatted_date,
                    "score": getattr(art, 'score', 0)
                }
            }
            geojson["features"].append(feature)
            points_count += 1

    # Écriture propre
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(geojson, f, ensure_ascii=False, indent=2)
        print(f"[GEO-OK] {points_count} points OSINT exportés (Mapping: OK | Jittering: OK)")
    except IOError as e:
        print(f"🚨 Erreur lors de l'écriture du GeoJSON : {e}")
        
    return points_count

if __name__ == "__main__":
    export_articles_to_geojson()