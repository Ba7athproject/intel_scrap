# Ba7ath Pulse Project

Ba7ath Pulse est un écosystème d'investigation OSINT (Open Source Intelligence) spécialisé dans la surveillance, le scraping, et l'analyse de données en temps réel pour le suivi socio-économique et l'analyse de thématiques d'intérêt public (corruption, économie, environnement) en Tunisie.

## 🎯 Objectifs
L'objectif principal du projet est d'automatiser la collecte de données via le scraping de sources médiatiques (telles que MosaiqueFM), de nettoyer et structurer ces informations ("distillation"), puis de les enrichir avec des métadonnées géographiques et des signaux d'alertes OSINT (ex: Corruption, GCT, Économie). Les données enrichies sont par la suite projetées sur une interface cartographique pour analyse.

## ⚙️ Fonctionnement du Système
Le système Ba7ath est composé de plusieurs sous-systèmes travaillant de manière asynchrone :
1. **Le Serveur Obscura** : Un moteur de navigation "headless" (CDP) permettant un scraping furtif (stealth) pour contourner les mécanismes anti-bots.
2. **Le Scraper Engine** : Un ensemble de scripts Python (gérés via une CLI Typer) qui orchestre la découverte de liens, la collecte des pages (via Playwright et Obscura), le nettoyage des articles, l'extraction OSINT (LLM/Regex) et la génération de données cartographiques.
3. **L'API Backend (FastAPI)** : Expose les endpoints nécessaires pour déclencher les tâches de scraping en arrière-plan, interagir avec la base de données, configurer les filtres, et servir les données géographiques.
4. **Le Frontend Dashboard** : Une application React + Vite permettant la visualisation de ces données sur une carte de la Tunisie avec un système d'alerte et de filtres.

## 📁 Modules et Architecture

* `api/` : Contient l'API FastAPI et ses routes modulaires (`stats`, `pipelines`, `dossiers`). Le point d'entrée principal est `main_api.py`.
* `scraper/` : Le cœur du moteur de scraping (CLI point d'entrée : `scraper/cli.py`).
  * `fetchers/` : Logique de récupération de pages via Obscura et les workers Playwright.
  * `pipelines/` : Processus de traitement incluant la découverte (`crawl_sections`), la normalisation, la distillation du HTML, et l'enrichissement OSINT.
  * `storage/` : Configuration de la base de données SQLite et modèles SQLAlchemy (`ArticleRaw`, `ArticleClean`).
  * `exporters/` : Module pour l'exportation des données OSINT vers des formats de visualisation, tels que `ba7ath_map.geojson`.
* `frontend/` : Application Dashboard développée en React.js, stylisée avec Tailwind CSS et intégrant Leaflet pour la cartographie.
* `config/` : Dossier contenant les configurations des sources (`media_sources.toml`) et les filtres de données (`filter_config.json`).
* `data/` : Contient la base de données SQLite (`ba7ath_data.db`) et les répertoires de stockage des fichiers HTML bruts.
* `start.bat` : Script d'amorçage permettant de lancer en un clic l'intégralité de la stack (Obscura, API, Frontend).

## 🚀 Démarrage Rapide

La méthode la plus simple pour démarrer l'écosystème entier sur un environnement Windows est de lancer le script batch fourni :
```cmd
.\start.bat
```
Ce script s'occupe de :
1. Lancer **Obscura Server** sur le port 9222.
2. Activer l'environnement virtuel (`.venv`) et démarrer l'**API FastAPI** sur le port 8000.
3. Lancer le **Frontend Vite** dans le dossier `frontend/`.

## 💻 CLI (Command Line Interface)
Le moteur de scraping peut être contrôlé de manière très granulaire via le fichier `cli.py` :
- `python -m scraper.cli crawl-media` : Parcourt les sections de presse.
- `python -m scraper.cli discover-articles` : Découvre de nouvelles URLs d'articles à analyser.
- `python -m scraper.cli crawl-articles` : Télécharge massivement les articles découverts.
- `python -m scraper.cli distill` : Nettoie et extrait la donnée utile (titres, dates, contenu).
- `python -m scraper.cli enrich-osint` : Ajoute la dimension GPS et les tags de risques (Corruption, Blanchiment).
- `python -m scraper.cli export-map` : Génère le fichier `.geojson` utilisé par l'interface web.

## 🛡️ Résilience et Furtivité
Le système exploite le protocole CDP via l'exécutable Obscura pour naviguer sur le web sans être détecté par les protections de type Cloudflare, tout en gardant des processus asynchrones pour assurer une grande vélocité de scraping. L'utilisation d'une file d'attente (base de données SQLite) permet au scraper de reprendre son travail de manière atomique en cas d'interruption.
