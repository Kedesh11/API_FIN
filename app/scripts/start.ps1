# Script PowerShell pour démarrer le serveur avec l'environnement virtuel
# Usage: .\start.ps1

Write-Host "🚀 Démarrage de l'API Gestion Financière..." -ForegroundColor Green
Write-Host ""

# Vérifier si l'environnement virtuel existe
if (!(Test-Path ".\env\Scripts\python.exe")) {
    Write-Host "❌ Environnement virtuel introuvable!" -ForegroundColor Red
    Write-Host "💡 Créez-le avec: python -m venv env" -ForegroundColor Yellow
    exit 1
}

Write-Host "📦 Utilisation du Python de l'environnement virtuel..." -ForegroundColor Cyan
Write-Host "   Chemin: .\env\Scripts\python.exe" -ForegroundColor Gray
Write-Host ""
Write-Host "🔍 Lancement du diagnostic et du serveur..." -ForegroundColor Cyan
Write-Host ""

# Lancer le script de diagnostic avec le Python de l'env virtuel
& .\env\Scripts\python.exe start_server_debug.py

