@echo off
title Ba7ath Project Starter

:: ---------------------------------------------------------
:: FIX ABSOLU : Force le répertoire de travail actuel
:: Cela garantit que .\.venv et .\frontend seront trouvés
:: même si le script est lancé en mode Administrateur.
:: ---------------------------------------------------------
cd /d "%~dp0"

echo ==========================================
echo    Demarrage de l'ecosysteme Ba7ath...
echo ==========================================

:: 1. Lancement de Obscura (Serveur de Stealth Scraping)
echo [+] Lancement de Obscura sur le port 9222...
:: Sécurité : On active l'environnement virtuel au cas où obscura y serait installé
start "Obscura Server" cmd /k "call .\.venv\Scripts\activate.bat && obscura serve --port 9222 --workers 4 --stealth"

:: 2. Lancement du Backend (API Python)
echo [+] Activation de l'environnement virtuel et lancement de l'API...
start "Ba7ath API" cmd /k "call .\.venv\Scripts\activate.bat && python main_api.py"

:: 3. Lancement du Frontend (React/Vite)
echo [+] Lancement du Frontend NPM...
start "Ba7ath Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo [OK] Toutes les requetes de lancement ont ete envoyees.
echo [!] Verifiez les trois fenetres pour s'assurer qu'il n'y a pas d'erreur (texte en rouge).
pause