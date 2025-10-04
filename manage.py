#!/usr/bin/env python3
"""
Script de gestion pour l'API Gestion Financière
Usage: python manage.py <command>
"""

import sys
import os
import subprocess
import asyncio
from pathlib import Path

# Ajouter le répertoire racine au path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.database import create_tables, drop_tables
from app.core.config import settings


def run_command(command: str):
    """Exécuter une commande système"""
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("Erreur:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de l'exécution de '{command}': {e}")
        if e.stdout:
            print("Sortie:", e.stdout)
        if e.stderr:
            print("Erreur:", e.stderr)
        return False


def init_db():
    """Initialiser la base de données"""
    print("🔧 Initialisation de la base de données...")
    try:
        create_tables()
        print("✅ Tables créées avec succès")
    except Exception as e:
        print(f"❌ Erreur lors de la création des tables: {e}")
        return False
    return True


def reset_db():
    """Réinitialiser la base de données"""
    print("🗑️ Réinitialisation de la base de données...")
    try:
        drop_tables()
        create_tables()
        print("✅ Base de données réinitialisée avec succès")
    except Exception as e:
        print(f"❌ Erreur lors de la réinitialisation: {e}")
        return False
    return True


def run_migrations():
    """Exécuter les migrations Alembic"""
    print("🔄 Exécution des migrations...")
    return run_command("alembic upgrade head")


def create_migration(message: str):
    """Créer une nouvelle migration"""
    print(f"📝 Création de migration: {message}")
    return run_command(f'alembic revision --autogenerate -m "{message}"')


def run_tests():
    """Exécuter les tests"""
    print("🧪 Exécution des tests...")
    return run_command("pytest tests/ -v")


def run_dev_server():
    """Lancer le serveur de développement"""
    print("🚀 Lancement du serveur de développement...")
    return run_command("uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")


def run_celery_worker():
    """Lancer le worker Celery"""
    print("⚙️ Lancement du worker Celery...")
    return run_command("celery -A app.core.celery_app worker --loglevel=info")


def run_celery_beat():
    """Lancer Celery Beat"""
    print("⏰ Lancement de Celery Beat...")
    return run_command("celery -A app.core.celery_app beat --loglevel=info")


def run_flower():
    """Lancer Flower pour monitoring Celery"""
    print("🌸 Lancement de Flower...")
    return run_command("celery -A app.core.celery_app flower --port=5555")


def install_deps():
    """Installer les dépendances"""
    print("📦 Installation des dépendances...")
    return run_command("pip install -r requirements.txt")


def format_code():
    """Formater le code avec black et isort"""
    print("🎨 Formatage du code...")
    success = True
    success &= run_command("black app/")
    success &= run_command("isort app/")
    success &= run_command("flake8 app/")
    return success


def docker_up():
    """Lancer Docker Compose"""
    print("🐳 Lancement de Docker Compose...")
    return run_command("docker-compose up -d")


def docker_down():
    """Arrêter Docker Compose"""
    print("🛑 Arrêt de Docker Compose...")
    return run_command("docker-compose down")


def docker_logs():
    """Afficher les logs Docker"""
    print("📋 Logs Docker...")
    return run_command("docker-compose logs -f")


def show_help():
    """Afficher l'aide"""
    print("""
🔧 Gestionnaire API Gestion Financière

Commandes disponibles:

📦 Installation et Configuration:
  install-deps    Installer les dépendances
  init-db         Initialiser la base de données
  reset-db        Réinitialiser la base de données

🔄 Migrations:
  migrate         Exécuter les migrations
  create-migration <message>  Créer une nouvelle migration

🚀 Serveurs:
  dev-server      Lancer le serveur de développement
  celery-worker   Lancer le worker Celery
  celery-beat     Lancer Celery Beat
  flower          Lancer Flower (monitoring)

🐳 Docker:
  docker-up       Lancer Docker Compose
  docker-down     Arrêter Docker Compose
  docker-logs     Afficher les logs Docker

🧪 Tests et Qualité:
  test            Exécuter les tests
  format          Formater le code

📋 Informations:
  help            Afficher cette aide

Exemples:
  python manage.py init-db
  python manage.py create-migration "Ajout des enveloppes"
  python manage.py dev-server
  python manage.py docker-up
""")


def main():
    """Fonction principale"""
    if len(sys.argv) < 2:
        show_help()
        return

    command = sys.argv[1]
    
    commands = {
        "install-deps": install_deps,
        "init-db": init_db,
        "reset-db": reset_db,
        "migrate": run_migrations,
        "create-migration": lambda: create_migration(sys.argv[2] if len(sys.argv) > 2 else "Migration"),
        "dev-server": run_dev_server,
        "celery-worker": run_celery_worker,
        "celery-beat": run_celery_beat,
        "flower": run_flower,
        "docker-up": docker_up,
        "docker-down": docker_down,
        "docker-logs": docker_logs,
        "test": run_tests,
        "format": format_code,
        "help": show_help,
    }
    
    if command in commands:
        success = commands[command]()
        if not success:
            sys.exit(1)
    else:
        print(f"❌ Commande inconnue: {command}")
        print("Utilisez 'python manage.py help' pour voir les commandes disponibles")
        sys.exit(1)


if __name__ == "__main__":
    main()
