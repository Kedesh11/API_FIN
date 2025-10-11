#!/usr/bin/env python3
"""
Script d'initialisation de la base de données PostgreSQL
Usage: python init_database.py
"""

import sys
import getpass
from pathlib import Path

# Ajouter le répertoire racine au path
sys.path.insert(0, str(Path(__file__).parent))

try:
    import psycopg2
    from psycopg2 import sql
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
except ImportError:
    print("❌ psycopg2 n'est pas installé")
    print("💡 Installez-le avec: pip install psycopg2-binary")
    sys.exit(1)


def create_database_and_user():
    """Créer la base de données et l'utilisateur"""
    print("=" * 70)
    print("🔧 Initialisation de la Base de Données PostgreSQL")
    print("=" * 70)
    print()
    
    # Demander les informations de connexion admin
    print("📋 Informations de connexion PostgreSQL (utilisateur admin):")
    admin_host = input("   Host [localhost]: ").strip() or "localhost"
    admin_port = input("   Port [5432]: ").strip() or "5432"
    admin_user = input("   Utilisateur admin [postgres]: ").strip() or "postgres"
    admin_password = getpass.getpass("   Mot de passe admin: ")
    
    print("\n📋 Configuration de la nouvelle base de données:")
    db_name = input("   Nom de la base [FinanceDB]: ").strip() or "FinanceDB"
    db_user = input("   Utilisateur [managment]: ").strip() or "managment"
    db_password = getpass.getpass("   Mot de passe (ou 4 espaces): ")
    
    # Si l'utilisateur veut vraiment 4 espaces
    if not db_password:
        use_spaces = input("   Utiliser 4 espaces comme mot de passe? (o/N): ").lower()
        if use_spaces == 'o':
            db_password = "    "
        else:
            print("❌ Mot de passe vide non autorisé")
            sys.exit(1)
    
    try:
        # Connexion au serveur PostgreSQL
        print("\n🔌 Connexion au serveur PostgreSQL...")
        conn = psycopg2.connect(
            host=admin_host,
            port=admin_port,
            user=admin_user,
            password=admin_password,
            dbname="postgres"  # Base par défaut
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        print("✅ Connexion réussie!")
        
        # Vérifier si l'utilisateur existe
        print(f"\n👤 Vérification de l'utilisateur '{db_user}'...")
        cursor.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s",
            (db_user,)
        )
        user_exists = cursor.fetchone()
        
        if user_exists:
            print(f"   ℹ️ L'utilisateur '{db_user}' existe déjà")
            update_password = input(f"   Mettre à jour le mot de passe? (o/N): ").lower()
            if update_password == 'o':
                cursor.execute(
                    sql.SQL("ALTER USER {} WITH PASSWORD %s").format(
                        sql.Identifier(db_user)
                    ),
                    (db_password,)
                )
                print(f"   ✅ Mot de passe mis à jour pour '{db_user}'")
        else:
            # Créer l'utilisateur
            print(f"   Création de l'utilisateur '{db_user}'...")
            cursor.execute(
                sql.SQL("CREATE USER {} WITH PASSWORD %s").format(
                    sql.Identifier(db_user)
                ),
                (db_password,)
            )
            print(f"   ✅ Utilisateur '{db_user}' créé avec succès")
        
        # Vérifier si la base existe
        print(f"\n🗄️ Vérification de la base de données '{db_name}'...")
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_name,)
        )
        db_exists = cursor.fetchone()
        
        if db_exists:
            print(f"   ℹ️ La base '{db_name}' existe déjà")
        else:
            # Créer la base de données
            print(f"   Création de la base de données '{db_name}'...")
            cursor.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(db_name),
                    sql.Identifier(db_user)
                )
            )
            print(f"   ✅ Base de données '{db_name}' créée avec succès")
        
        # Accorder tous les privilèges
        print(f"\n🔐 Attribution des privilèges...")
        cursor.execute(
            sql.SQL("GRANT ALL PRIVILEGES ON DATABASE {} TO {}").format(
                sql.Identifier(db_name),
                sql.Identifier(db_user)
            )
        )
        print(f"   ✅ Privilèges accordés à '{db_user}' sur '{db_name}'")
        
        # Fermer la connexion admin
        cursor.close()
        conn.close()
        
        # Tester la connexion avec le nouvel utilisateur
        print(f"\n🔍 Test de connexion avec '{db_user}'...")
        test_conn = psycopg2.connect(
            host=admin_host,
            port=admin_port,
            user=db_user,
            password=db_password,
            dbname=db_name
        )
        test_conn.close()
        print("✅ Connexion test réussie!")
        
        # Afficher la chaîne de connexion
        print("\n" + "=" * 70)
        print("🎉 Initialisation terminée avec succès!")
        print("=" * 70)
        
        # Encoder le mot de passe pour l'URL
        from urllib.parse import quote
        encoded_password = quote(db_password)
        
        print(f"\n📝 Chaîne de connexion pour .env:")
        print(f"   DATABASE_URL=postgresql://{db_user}:{encoded_password}@{admin_host}:{admin_port}/{db_name}")
        print()
        
        # Proposer de mettre à jour .env
        update_env = input("Mettre à jour le fichier .env automatiquement? (o/N): ").lower()
        if update_env == 'o':
            env_content = Path(".env").read_text() if Path(".env").exists() else ""
            
            # Remplacer ou ajouter DATABASE_URL
            lines = env_content.split('\n')
            updated = False
            for i, line in enumerate(lines):
                if line.startswith('DATABASE_URL='):
                    lines[i] = f"DATABASE_URL=postgresql://{db_user}:{encoded_password}@{admin_host}:{admin_port}/{db_name}"
                    updated = True
                    break
            
            if not updated:
                lines.append(f"DATABASE_URL=postgresql://{db_user}:{encoded_password}@{admin_host}:{admin_port}/{db_name}")
            
            Path(".env").write_text('\n'.join(lines), encoding='utf-8')
            print("   ✅ Fichier .env mis à jour")
        
        print("\n💡 Prochaines étapes:")
        print("   1. Exécuter: python test_and_migrate.py")
        print("   2. Exécuter: python seed_data.py")
        print("   3. Lancer l'API: python manage.py dev-server")
        
        return True
        
    except psycopg2.Error as e:
        print(f"\n❌ Erreur PostgreSQL: {e}")
        print(f"   Code: {e.pgcode}")
        print(f"   Détails: {e.pgerror}")
        return False
        
    except Exception as e:
        print(f"\n❌ Erreur: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    success = create_database_and_user()
    sys.exit(0 if success else 1)

