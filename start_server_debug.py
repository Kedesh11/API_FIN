#!/usr/bin/env python3
"""
Script de démarrage du serveur avec logs avancés et diagnostic
Usage: python start_server_debug.py
"""

import sys
import os
import logging
from pathlib import Path
import traceback

# Configuration du logging avancé
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)

def check_environment():
    """Vérifier l'environnement"""
    logger.info("=" * 80)
    logger.info("🔍 DIAGNOSTIC DE L'ENVIRONNEMENT")
    logger.info("=" * 80)
    
    # Python version
    logger.info(f"🐍 Python version: {sys.version}")
    logger.info(f"📁 Python executable: {sys.executable}")
    logger.info(f"📂 Working directory: {os.getcwd()}")
    
    # Vérifier les modules critiques
    critical_modules = [
        'fastapi', 'uvicorn', 'sqlalchemy', 'pydantic', 
        'psycopg2', 'alembic', 'jose', 'passlib'
    ]
    
    logger.info("\n📦 Vérification des modules critiques:")
    missing_modules = []
    
    for module_name in critical_modules:
        try:
            module = __import__(module_name)
            version = getattr(module, '__version__', 'N/A')
            logger.info(f"  ✅ {module_name:20s} version: {version}")
        except ImportError as e:
            logger.error(f"  ❌ {module_name:20s} MANQUANT!")
            missing_modules.append(module_name)
    
    if missing_modules:
        logger.error(f"\n❌ Modules manquants: {', '.join(missing_modules)}")
        logger.error("💡 Installez-les avec: pip install " + " ".join(missing_modules))
        return False
    
    return True


def check_database_connection():
    """Vérifier la connexion à la base de données"""
    logger.info("\n" + "=" * 80)
    logger.info("🗄️ VÉRIFICATION DE LA CONNEXION BASE DE DONNÉES")
    logger.info("=" * 80)
    
    try:
        from app.core.config import settings
        logger.info(f"📝 DATABASE_URL configurée: {settings.DATABASE_URL.split('@')[-1]}")
        
        from sqlalchemy import create_engine, text
        engine = create_engine(settings.DATABASE_URL)
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version();"))
            version = result.fetchone()[0]
            logger.info(f"✅ Connexion PostgreSQL réussie!")
            logger.info(f"📊 Version: {version.split(',')[0]}")
        
        engine.dispose()
        return True
        
    except Exception as e:
        logger.error(f"❌ Erreur de connexion à la base de données:")
        logger.error(f"   {type(e).__name__}: {e}")
        logger.error("\n💡 Suggestions:")
        logger.error("   1. Vérifiez que PostgreSQL est démarré")
        logger.error("   2. Vérifiez les paramètres dans .env")
        logger.error("   3. Exécutez: python diagnose_connection.py")
        return False


def check_models():
    """Vérifier que les modèles peuvent être importés"""
    logger.info("\n" + "=" * 80)
    logger.info("📋 VÉRIFICATION DES MODÈLES")
    logger.info("=" * 80)
    
    try:
        from app.models import (
            User, Family, Envelope, Transaction, Account,
            Investment, Portfolio, Notification, AuditLog
        )
        logger.info("✅ Tous les modèles importés avec succès")
        
        # Compter les tables
        from app.core.database import Base
        tables = Base.metadata.tables
        logger.info(f"📊 Nombre de tables définies: {len(tables)}")
        for table_name in sorted(tables.keys()):
            logger.info(f"   - {table_name}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'import des modèles:")
        logger.error(f"   {type(e).__name__}: {e}")
        traceback.print_exc()
        return False


def check_api_routes():
    """Vérifier que les routes API peuvent être chargées"""
    logger.info("\n" + "=" * 80)
    logger.info("🛣️ VÉRIFICATION DES ROUTES API")
    logger.info("=" * 80)
    
    try:
        from app.main import app
        
        routes = []
        for route in app.routes:
            if hasattr(route, 'methods') and hasattr(route, 'path'):
                for method in route.methods:
                    routes.append(f"{method:8s} {route.path}")
        
        logger.info(f"✅ Application FastAPI chargée avec succès")
        logger.info(f"📊 Nombre de routes: {len(routes)}")
        
        # Grouper par préfixe
        api_routes = [r for r in routes if '/api/' in r]
        logger.info(f"\n🔹 Routes API (/api/*): {len(api_routes)}")
        for route in sorted(api_routes)[:10]:  # Afficher les 10 premières
            logger.info(f"   {route}")
        if len(api_routes) > 10:
            logger.info(f"   ... et {len(api_routes) - 10} autres routes")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement de l'application:")
        logger.error(f"   {type(e).__name__}: {e}")
        traceback.print_exc()
        return False


def check_env_file():
    """Vérifier le fichier .env"""
    logger.info("\n" + "=" * 80)
    logger.info("⚙️ VÉRIFICATION DU FICHIER .ENV")
    logger.info("=" * 80)
    
    env_file = Path(".env")
    if not env_file.exists():
        logger.error("❌ Fichier .env introuvable!")
        logger.error("💡 Créez-le à partir de env.example")
        return False
    
    logger.info("✅ Fichier .env trouvé")
    
    # Vérifier les variables critiques
    critical_vars = [
        'DATABASE_URL', 'SECRET_KEY', 'DEBUG', 'LOG_LEVEL'
    ]
    
    content = env_file.read_text()
    lines = content.split('\n')
    
    found_vars = {}
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key = line.split('=')[0].strip()
            if key in critical_vars:
                # Masquer les valeurs sensibles
                value = line.split('=', 1)[1].strip()
                if 'PASSWORD' in key or 'SECRET' in key or 'KEY' in key:
                    value = '***' if value else '(vide)'
                found_vars[key] = value
    
    logger.info("\n📝 Variables critiques:")
    for var in critical_vars:
        if var in found_vars:
            logger.info(f"  ✅ {var:20s} = {found_vars[var][:50]}")
        else:
            logger.warning(f"  ⚠️ {var:20s} = (non définie)")
    
    return True


def start_server():
    """Démarrer le serveur avec logs détaillés"""
    logger.info("\n" + "=" * 80)
    logger.info("🚀 DÉMARRAGE DU SERVEUR")
    logger.info("=" * 80)
    
    try:
        import uvicorn
        from app.core.config import settings
        
        logger.info(f"🌐 Host: 0.0.0.0")
        logger.info(f"🔌 Port: 8000")
        logger.info(f"🔄 Reload: {settings.DEBUG}")
        logger.info(f"📊 Log level: {settings.LOG_LEVEL}")
        logger.info("\n" + "=" * 80)
        logger.info("✨ Le serveur démarre...")
        logger.info("=" * 80)
        logger.info("📖 Documentation: http://localhost:8000/docs")
        logger.info("❤️ Health Check: http://localhost:8000/health")
        logger.info("=" * 80)
        logger.info("\n👉 Appuyez sur Ctrl+C pour arrêter le serveur\n")
        
        # Configuration uvicorn avec logs détaillés
        log_config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S"
                },
                "access": {
                    "format": "%(asctime)s | ACCESS    | %(client_addr)s - %(request_line)s - %(status_code)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S"
                }
            },
            "handlers": {
                "default": {
                    "formatter": "default",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stderr"
                },
                "access": {
                    "formatter": "access",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout"
                }
            },
            "loggers": {
                "uvicorn": {"handlers": ["default"], "level": "DEBUG"},
                "uvicorn.error": {"level": "DEBUG"},
                "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
                "fastapi": {"handlers": ["default"], "level": "DEBUG"},
                "sqlalchemy.engine": {"handlers": ["default"], "level": "INFO"},
            }
        }
        
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=settings.DEBUG,
            log_level=settings.LOG_LEVEL.lower(),
            log_config=log_config,
            access_log=True
        )
        
    except KeyboardInterrupt:
        logger.info("\n\n🛑 Serveur arrêté par l'utilisateur")
    except Exception as e:
        logger.error(f"\n❌ ERREUR LORS DU DÉMARRAGE DU SERVEUR:")
        logger.error(f"   {type(e).__name__}: {e}")
        logger.error("\n📋 Trace complète:")
        traceback.print_exc()
        return False
    
    return True


def main():
    """Fonction principale"""
    print("\n")
    logger.info("╔" + "═" * 78 + "╗")
    logger.info("║" + " " * 20 + "🚀 DÉMARRAGE SERVEUR API 🚀" + " " * 30 + "║")
    logger.info("║" + " " * 15 + "Gestion Financière & Investissement" + " " * 28 + "║")
    logger.info("╚" + "═" * 78 + "╝")
    
    # Étape 1: Vérifier l'environnement
    if not check_environment():
        logger.error("\n❌ Échec de la vérification de l'environnement")
        sys.exit(1)
    
    # Étape 2: Vérifier le fichier .env
    if not check_env_file():
        logger.error("\n❌ Échec de la vérification du fichier .env")
        sys.exit(1)
    
    # Étape 3: Vérifier la connexion DB
    if not check_database_connection():
        logger.error("\n❌ Échec de la connexion à la base de données")
        sys.exit(1)
    
    # Étape 4: Vérifier les modèles
    if not check_models():
        logger.error("\n❌ Échec de la vérification des modèles")
        sys.exit(1)
    
    # Étape 5: Vérifier les routes API
    if not check_api_routes():
        logger.error("\n❌ Échec de la vérification des routes API")
        sys.exit(1)
    
    logger.info("\n" + "=" * 80)
    logger.info("✅ TOUS LES DIAGNOSTICS SONT PASSÉS")
    logger.info("=" * 80)
    
    # Étape 6: Démarrer le serveur
    start_server()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"\n💥 ERREUR FATALE:")
        logger.error(f"   {type(e).__name__}: {e}")
        traceback.print_exc()
        sys.exit(1)

