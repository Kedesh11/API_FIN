#!/usr/bin/env python3
"""
Script de test de connexion et migration automatique
Usage: python test_and_migrate.py
"""

import sys
import os
import subprocess
from pathlib import Path

# Ajouter le répertoire racine au path
sys.path.insert(0, str(Path(__file__).parent))

# Charger les variables d'environnement
from dotenv import load_dotenv
load_dotenv()

try:
    import psycopg2
    from sqlalchemy import create_engine
    from app.core.config import settings
except ImportError as e:
    print(f"❌ Erreur d'import: {e}")
    print("💡 Assurez-vous que toutes les dépendances sont installées")
    sys.exit(1)


def test_connexion():
    """Tester la connexion à PostgreSQL"""
    print("🔍 Test de connexion à PostgreSQL...")
    print(f"   Base de données: {settings.DATABASE_URL.split('@')[-1]}")
    
    try:
        # Essayer avec SQLAlchemy
        engine = create_engine(settings.DATABASE_URL)
        connection = engine.connect()
        connection.close()
        engine.dispose()
        
        print("✅ Connexion PostgreSQL réussie!")
        return True
        
    except Exception as e:
        print(f"❌ Échec de la connexion PostgreSQL")
        print(f"   Erreur: {type(e).__name__}: {e}")
        print("\n💡 Suggestions:")
        print("   1. Vérifiez que PostgreSQL est démarré")
        print("   2. Vérifiez l'utilisateur et le mot de passe dans .env")
        print("   3. Vérifiez que la base de données existe")
        print("   4. Vérifiez les permissions de l'utilisateur")
        return False


def run_migrations():
    """Exécuter les migrations Alembic"""
    print("\n🔄 Génération de la migration initiale...")
    
    try:
        # Vérifier s'il existe déjà des migrations
        versions_dir = Path("alembic/versions")
        versions_dir.mkdir(parents=True, exist_ok=True)
        
        existing_migrations = list(versions_dir.glob("*.py"))
        
        if not existing_migrations:
            print("   Création de la migration initiale...")
            # Créer une migration initiale
            result = subprocess.run(
                ["alembic", "revision", "--autogenerate", "-m", "Initial migration"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print("   ✅ Migration créée avec succès")
                print(result.stdout)
            else:
                print(f"   ⚠️ Avertissement lors de la création: {result.stderr}")
        else:
            print(f"   ℹ️ {len(existing_migrations)} migration(s) existante(s) trouvée(s)")
        
        # Appliquer les migrations
        print("\n🚀 Application des migrations...")
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ Migrations appliquées avec succès!")
            print(result.stdout)
            return True
        else:
            print(f"❌ Erreur lors de l'application des migrations:")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"❌ Erreur lors de l'exécution des migrations: {e}")
        return False


def main():
    """Fonction principale"""
    print("=" * 60)
    print("🔧 Script de Test et Migration - API Gestion Financière")
    print("=" * 60)
    print()
    
    # Étape 1: Tester la connexion
    if not test_connexion():
        print("\n❌ Impossible de continuer sans connexion à la base de données")
        sys.exit(1)
    
    # Étape 2: Exécuter les migrations
    print()
    if run_migrations():
        print("\n" + "=" * 60)
        print("🎉 Processus terminé avec succès!")
        print("=" * 60)
        print("\n💡 Prochaines étapes:")
        print("   1. Exécuter le script de peuplement: python seed_data.py")
        print("   2. Lancer le serveur: python manage.py dev-server")
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print("❌ Le processus a échoué")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()

