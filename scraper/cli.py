# scraper/cli.py
import typer
from typing import Optional
import sqlalchemy
import asyncio

from scraper.fetchers.obscura_cli import ObscuraFetcher
from scraper.pipelines.articles import (
    crawl_sections,
    discover_articles_from_sections,
    crawl_articles,
)
from scraper.pipelines.normalize import normalize_mosaique
from scraper.pipelines.osint import enrich_all_articles
from scraper.exporters.geojson import export_articles_to_geojson
from scraper.storage.db import SessionLocal
from scraper.storage.models import ArticleRaw, ArticlePage
from scraper.pipelines.distiller import distill_all_pages
from scraper.pipelines.articles import crawl_articles_massively


app = typer.Typer(
    add_completion=False,
    help="Outil de scraping et d'analyse OSINT pour les médias tunisiens."
)

@app.command("test-fetch")
def test_fetch(
    url: str = typer.Argument(..., help="URL à scraper via Obscura"),
):
    """
    Test simple : récupère le HTML via Obscura et affiche les 500 premiers caractères.
    """
    typer.echo(f"[INFO] Test de récupération sur : {url}")
    fetcher = ObscuraFetcher()
    try:
        html = fetcher.fetch_html(url)
        typer.echo("-" * 20)
        typer.echo(html[:500])
        typer.echo("-" * 20)
        typer.echo("[OK] Récupération réussie.")
    except Exception as e:
        typer.secho(f"[ERROR] Échec du fetch : {e}", fg=typer.colors.RED)


@app.command("crawl-media") # <--- IL MANQUAIT CETTE LIGNE
def crawl_media():
    """
    Parcourt les sections configurées dans media_sources.toml et stocke le HTML brut dans raw_pages.
    """
    typer.echo("[INFO] Démarrage du crawl des sections (rubriques)...")
    # On ajoute asyncio.run() pour exécuter la fonction asynchrone
    asyncio.run(crawl_sections()) 
    typer.echo("[OK] Crawl des sections terminé.")


@app.command("discover-articles")
def discover_articles():
    """
    Analyse les pages de section sauvegardées pour extraire et lister les URLs d'articles dans articles_raw.
    """
    typer.echo("[INFO] Analyse des sections pour découvrir de nouveaux articles...")
    # On ajoute asyncio.run() ici aussi
    asyncio.run(discover_articles_from_sections())
    typer.echo("[OK] Découverte terminée.")

@app.command("crawl-articles")
def crawl_articles_cmd(
    limit: int = typer.Option(100, help="Nombre d'articles à traiter en masse"),
):
    """
    Consomme la file d'attente via Obscura + Playwright de manière asynchrone.
    """
    
    typer.echo(f"[INFO] Démarrage du crawl asynchrone (Limite: {limit})...")
    asyncio.run(crawl_articles_massively(limit=limit))
    typer.echo("[OK] Processus de masse terminé.")


@app.command("normalize-articles")
def normalize_articles_cmd(
    source: str = typer.Option("mosaiquefm", help="ID du média à normaliser (ex: mosaiquefm)"),
    limit: int = typer.Option(50, help="Nombre max d'articles à traiter"),
):
    """
    Transforme le HTML brut des articles en données structurées (titre, date, texte) dans articles_clean.
    """
    typer.echo(f"[INFO] Normalisation des articles pour la source : {source} (Limite: {limit})")
    if source == "mosaiquefm":
        normalize_mosaique(limit=limit)
    else:
        typer.secho(f"[ERROR] Source non supportée pour la normalisation : {source}", fg=typer.colors.RED)


@app.command("enrich-osint")
def enrich_osint(
    limit: int = typer.Option(50, help="Nombre d'articles à enrichir avec des métadonnées OSINT")
):
    """
    Analyse les articles nettoyés pour extraire les lieux (GPS) et détecter les alertes (Corruption, GCT, etc.).
    """
    typer.echo(f"[INFO] Lancement de l'enrichissement OSINT sur {limit} articles...")
    try:
        enrich_all_articles(limit=limit)
        typer.echo("[OK] Enrichissement terminé.")
    except Exception as e:
        typer.secho(f"[ERROR] Erreur lors de l'enrichissement : {e}", fg=typer.colors.RED)

@app.command("export-map")
def export_map(
    output: str = typer.Option("ba7ath_map.geojson", help="Nom du fichier de sortie")
):
    """
    Génère un fichier GeoJSON à partir des données OSINT pour visualisation cartographique.
    """
    typer.echo(f"[INFO] Génération de la carte GeoJSON...")
    export_articles_to_geojson(output_path=output)

@app.command("reset-queue")
def reset_queue(
    hard: bool = typer.Option(False, "--hard", help="Supprime aussi tout le contenu HTML stocké")
):
    """
    Réinitialise la file d'attente du projet ba7ath.
    """
    session = SessionLocal()
    try:
        # 1. On remet la colonne 'fetched' à 0 (False)
        session.execute(sqlalchemy.text("UPDATE articles_raw SET fetched = 0"))
        message = "✅ File d'attente réinitialisée (statut 'fetched' remis à 0)."
        
        # 2. Option RESET TOTAL
        if hard:
            session.query(ArticlePage).delete()
            message = "🔥 RESET TOTAL : File d'attente et contenus HTML vidés."
            
        session.commit()
        typer.secho(message, fg=typer.colors.GREEN)
        
    except Exception as e:
        session.rollback()
        typer.secho(f"❌ Erreur : {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    finally:
        session.close()

# @app.command("parse-articles")
# def parse_articles(limit: int = 100):
    """
    Transforme le HTML brut en texte structuré (Parsing).
    """
#    process_pending_parses(limit=limit)

@app.command("distill")
def distill_cmd(
    limit: int = typer.Option(100, help="عدد الصفحات المراد تقطيرها")
):
    """
    Phase de distillation : Transforme le HTML brut en données clean.
    """
    typer.echo(f"[INFO] Lancement de la distillation (Limite: {limit})...")
    # استدعاء الدالة المستوردة من scraper.pipelines.distiller
    asyncio.run(distill_all_pages(limit=limit))

if __name__ == "__main__":
    app()