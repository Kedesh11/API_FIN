#!/usr/bin/env python3
"""
Script de diagnostic de connexion PostgreSQL
Usage: python diagnose_connection.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

try:
    import psycopg2
except ImportError:
    print("❌ psycopg2 n'est pas installé")
    sys.exit(1)

print("=" * 70)
print("🔍 Diagnostic de connexion PostgreSQL")
print("=" * 70)
print()

# Configurations à tester
configs = [
    {
        "name": "Config 1: managment comme serveur",
        "host": "managment",
        "port": 5432,
        "dbname": "FinanceDB",
        "user": "postgres",
        "password": "    "
    },
    {
        "name": "Config 2: localhost comme serveur, managment comme utilisateur",
        "host": "localhost",
        "port": 5432,
        "dbname": "FinanceDB",
        "user": "managment",
        "password": "    "
    },
    {
        "name": "Config 3: managment comme serveur, managment comme utilisateur",
        "host": "managment",
        "port": 5432,
        "dbname": "FinanceDB",
        "user": "managment",
        "password": "    "
    },
    {
        "name": "Config 4: localhost comme serveur, postgres comme utilisateur",
        "host": "localhost",
        "port": 5432,
        "dbname": "FinanceDB",
        "user": "postgres",
        "password": "    "
    },
]

successful_config = None

for i, config in enumerate(configs, 1):
    print(f"\n📋 Test {i}/4: {config['name']}")
    print(f"   Host: {config['host']}")
    print(f"   Port: {config['port']}")
    print(f"   Database: {config['dbname']}")
    print(f"   User: {config['user']}")
    print(f"   Password: {'****' if config['password'].strip() else '(4 espaces)'}")
    
    try:
        conn = psycopg2.connect(
            host=config['host'],
            port=config['port'],
            dbname=config['dbname'],
            user=config['user'],
            password=config['password']
        )
        
        # Récupérer quelques infos
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        
        cursor.execute("SELECT current_database();")
        current_db = cursor.fetchone()[0]
        
        cursor.execute("SELECT current_user;")
        current_user = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print("   ✅ CONNEXION RÉUSSIE!")
        print(f"   📊 PostgreSQL version: {version.split(',')[0]}")
        print(f"   📁 Base actuelle: {current_db}")
        print(f"   👤 Utilisateur actuel: {current_user}")
        
        successful_config = config
        break
        
    except psycopg2.OperationalError as e:
        print(f"   ❌ Échec: {e}")
    except Exception as e:
        print(f"   ❌ Erreur: {type(e).__name__}: {e}")

print("\n" + "=" * 70)

if successful_config:
    print("🎉 Configuration fonctionnelle trouvée!")
    print("=" * 70)
    
    from urllib.parse import quote
    encoded_password = quote(successful_config['password'])
    
    db_url = f"postgresql://{successful_config['user']}:{encoded_password}@{successful_config['host']}:{successful_config['port']}/{successful_config['dbname']}"
    
    print(f"\n📝 Chaîne de connexion à utiliser dans .env:")
    print(f"DATABASE_URL={db_url}")
    print()
    
    # Proposer de mettre à jour .env
    response = input("Voulez-vous mettre à jour le fichier .env? (o/N): ").lower()
    if response == 'o':
        env_path = Path(".env")
        if env_path.exists():
            content = env_path.read_text(encoding='utf-8')
            lines = content.split('\n')
            
            # Remplacer DATABASE_URL
            updated = False
            for i, line in enumerate(lines):
                if line.startswith('DATABASE_URL='):
                    lines[i] = f"DATABASE_URL={db_url}"
                    updated = True
                    break
            
            if not updated:
                lines.append(f"DATABASE_URL={db_url}")
            
            env_path.write_text('\n'.join(lines), encoding='utf-8')
            print("✅ Fichier .env mis à jour!")
        else:
            env_path.write_text(f"DATABASE_URL={db_url}\n", encoding='utf-8')
            print("✅ Fichier .env créé!")
        
        print("\n💡 Prochaines étapes:")
        print("   1. python test_and_migrate.py")
        print("   2. python seed_data.py")
    
    sys.exit(0)
else:
    print("❌ Aucune configuration fonctionnelle trouvée")
    print("=" * 70)
    print()
    print("💡 Suggestions:")
    print("   1. Vérifiez que PostgreSQL est démarré")
    print("   2. Vérifiez le nom du serveur (hostname)")
    print("   3. Vérifiez le nom d'utilisateur PostgreSQL")
    print("   4. Vérifiez le mot de passe")
    print("   5. Vérifiez que la base 'FinanceDB' existe")
    print()
    print("📖 Pour créer manuellement la base:")
    print("   python init_database.py")
    
    sys.exit(1)

