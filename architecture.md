# Architecture du Projet Ba7ath Pulse

Ba7ath Pulse est un écosystème d'investigation OSINT (Open Source Intelligence) conçu pour la surveillance, l'analyse socio-économique et le suivi des problématiques d'intérêt public (corruption, environnement, économie) en Tunisie. Le projet combine un moteur de scraping asynchrone robuste et un dashboard de visualisation moderne.

## 📁 Structure du Projet

```text
scrap_headless/
├── architecture.md           # Documentation d'architecture (ce fichier)
├── ba7ath_map.geojson        # Données OSINT exportées pour la carte
├── pyproject.toml            # Configuration et dépendances Python
├── test_ba7ath_flow.py       # Script de test de flux complet
├── obscura.exe               # Moteur de navigation headless (CDP)
├── config/                   # Fichiers de configuration (sources média...)
├── data/                     # Base de données SQLite & Stockage HTML brut
├── frontend/                 # Application Dashboard (React + Vite)
│   ├── src/
│   │   ├── components/       # Composants UI (DashboardMap.jsx...)
│   │   ├── App.jsx           # Logique principale du Dashboard
│   │   ├── main.jsx          # Point d'entrée React
│   │   └── index.css         # Design system & Tailwind
│   ├── tailwind.config.js    # Configuration Tailwind CSS
│   └── vite.config.jsx       # Configuration du build Vite
└── scraper/                  # Moteur de scraping & analyse OSINT
    ├── cli.py                # Interface ligne de commande (Typer)
    ├── core/                 # Paramètres et logique centrale
    ├── exporters/            # Exportation des données (GeoJSON, CSV...)
    ├── fetchers/             # Workers Playwright, Obscura, Queue Manager
    ├── parsers/              # Logique d'extraction par média (ex: MosaiqueFM)
    ├── pipelines/            # Traitement (Normalization, Distiller, OSINT)
    └── storage/              # Modèles de données (SQLAlchemy) et accès DB
```

## 🏗️ Vue d'ensemble du système

Le système est divisé en deux parties principales :
1.  **Scraper Engine (Python/Playwright)** : Collecte, distille et enrichit les données OSINT.
2.  **Frontend Dashboard (React/Vite)** : Visualise les données géolocalisées et les signaux d'alerte.

```mermaid
graph TD
    A[Sources Média - RSS/Sections] -->|Discovery| B(Scraper Engine)
    B -->|Async Fetch| C{Obscura + Playwright}
    C -->|Raw HTML| D[(SQLite / Raw Storage)]
    D -->|Distillation| E[Pipeline de Normalisation]
    E -->|IA / Regex| F[Extraction OSINT & Géo]
    F -->|Export| G[ba7ath_map.geojson]
    G -->|Consommation| H[Dashboard React]
    H -->|Visualisation| I[Carte Leaflet & Signaux]
```

---

## 📂 Modules du Scraper

Le moteur de scraping est structuré de manière modulaire dans le dossier `scraper/` :

### 1. Discovery & Fetching (`fetchers/`)
- **ObscuraFetcher** : Interface avec le moteur `obscura.exe` (Proxy/CDP).
- **Playwright Worker** : Script Node.js (`playwright_worker.mjs`) utilisé par Python pour naviguer de manière asynchrone et contourner les protections anti-bot.
- **Queue Manager** : Gère la file d'attente des URLs à traiter.

### 2. Traitement & Analyse (`pipelines/`)
- **Normalization** : Nettoyage du HTML brut en texte structuré (titre, auteur, date).
- **Distiller** : Raffinement des données (via LLM ou heuristiques) pour extraire la substance investigative.
- **OSINT Enrichment** : 
    - Extraction de coordonnées GPS.
    - Détection d'entités (Lieux, Organisations).
    - Attribution de tags de risque (Corruption, GCT, Blanchiment).

### 3. Persistance & Export (`storage/` & `exporters/`)
- **SQLAlchemy Models** : Gestion des tables `articles_raw`, `articles_clean`, etc.
- **GeoJSON Exporter** : Génère le fichier pivot `ba7ath_map.geojson` utilisé par le frontend.

---

## 💻 Stack Technique

### Backend (Moteur d'analyse)
- **Langage** : Python 3.11+
- **Framework CLI** : Typer
- **Orchestration** : Playwright (Headless) + Obscura (CDP Bridge)
- **Base de données** : SQLite (via SQLAlchemy)

### Frontend (Dashboard)
- **Framework** : React + Vite
- **Styling** : Tailwind CSS (Thème Slate/Moderne)
- **Cartographie** : Leaflet / React-Leaflet
- **Icônes** : Lucide React

---

## 🔄 Flux de Données (Workflow)

1.  **Découverte** : `python -m scraper.cli discover-articles` parcourt les rubriques cibles.
2.  **Collecte de Masse** : `python -m scraper.cli crawl-articles` télécharge le contenu HTML via des workers asynchrones.
3.  **Distillation** : `python -m scraper.cli distill` transforme le chaos du HTML en données d'investigation propres.
4.  **Enrichissement** : `python -m scraper.cli enrich-osint` ajoute la dimension géographique et les métadonnées de risque.
5.  **Visualisation** : Le dashboard React charge le GeoJSON généré pour afficher les points chauds sur la carte de la Tunisie.

---

## 🛡️ Sécurité & Résilience
- **Headless Stealth** : Utilisation de `domcontentloaded` et de timeouts personnalisés pour minimiser l'empreinte de détection.
- **Atomicité** : Les pipelines traitent les articles de manière atomique pour permettre une reprise après interruption.
- **Isolation** : Le worker Playwright est isolé du script principal pour éviter les fuites de mémoire.
