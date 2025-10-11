@echo off
REM Script Batch pour démarrer le serveur avec l'environnement virtuel
REM Usage: start.bat

echo.
echo ================================================================================================
echo                        Demarrage de l'API Gestion Financiere                              
echo ================================================================================================
echo.

REM Vérifier si l'environnement virtuel existe
if not exist ".\env\Scripts\python.exe" (
    echo Environnement virtuel introuvable!
    echo Creez-le avec: python -m venv env
    pause
    exit /b 1
)

echo Utilisation du Python de l'environnement virtuel...
echo.
echo Lancement du diagnostic et du serveur...
echo.

REM Lancer le script de diagnostic avec le Python de l'env virtuel
.\env\Scripts\python.exe start_server_debug.py

pause

