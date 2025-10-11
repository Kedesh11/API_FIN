@echo off
REM Script de démarrage rapide avec vérification des dépendances
REM Usage: quick_start.bat

echo.
echo ================================================================================
echo              API Gestion Financiere - Demarrage Rapide                      
echo ================================================================================
echo.

REM Vérifier l'environnement virtuel
if not exist ".\env\Scripts\python.exe" (
    echo Environnement virtuel introuvable!
    pause
    exit /b 1
)

echo Verification de l'installation des dependances...
.\env\Scripts\python.exe -c "import fastapi" 2>nul
if errorlevel 1 (
    echo.
    echo Installation des dependances en cours...
    echo Cela peut prendre quelques minutes...
    echo.
    .\env\Scripts\python.exe -m pip install -q fastapi uvicorn sqlalchemy psycopg2-binary pydantic pydantic-settings python-jose[cryptography] passlib[bcrypt] python-dotenv
    echo Dependances installees!
    echo.
)

echo.
echo ================================================================================
echo                         DEMARRAGE DU SERVEUR
echo ================================================================================
echo.
echo URL principale : http://localhost:8000
echo Documentation  : http://localhost:8000/docs
echo Health Check   : http://localhost:8000/health
echo.
echo Appuyez sur Ctrl+C pour arreter le serveur
echo ================================================================================
echo.

REM Lancer le serveur directement
.\env\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause

