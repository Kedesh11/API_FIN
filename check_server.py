#!/usr/bin/env python3
"""
Script pour vérifier si le serveur API est démarré et fonctionnel
Usage: python check_server.py
"""

import sys
import time

try:
    import requests
except ImportError:
    print("❌ Module 'requests' manquant")
    print("💡 Installez-le avec: pip install requests")
    sys.exit(1)


def check_server(base_url: str = "http://localhost:8000", max_retries: int = 5):
    """Vérifier si le serveur répond"""
    print("=" * 70)
    print("🔍 Vérification du Serveur API")
    print("=" * 70)
    print()
    
    for attempt in range(1, max_retries + 1):
        print(f"🔄 Tentative {attempt}/{max_retries}...")
        
        try:
            # Test du endpoint racine
            response = requests.get(f"{base_url}/", timeout=2)
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Serveur opérationnel!")
                print(f"   Version: {data.get('version', 'N/A')}")
                print(f"   Message: {data.get('message', 'N/A')}")
                print()
                
                # Test du health check
                health_response = requests.get(f"{base_url}/health", timeout=2)
                if health_response.status_code == 200:
                    health = health_response.json()
                    print(f"✅ Health Check: {health.get('status', 'N/A')}")
                    print(f"   Environment: {health.get('environment', 'N/A')}")
                
                print()
                print("=" * 70)
                print("🎉 Le serveur fonctionne correctement!")
                print("=" * 70)
                print()
                print("📖 URLs utiles:")
                print(f"   - API: {base_url}")
                print(f"   - Docs: {base_url}/docs")
                print(f"   - Health: {base_url}/health")
                print()
                return True
            else:
                print(f"⚠️ Status code inattendu: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"   ⏳ Serveur pas encore démarré, attente...")
            
        except requests.exceptions.Timeout:
            print(f"   ⏱️ Timeout, nouvelle tentative...")
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
        
        if attempt < max_retries:
            time.sleep(2)
    
    print()
    print("=" * 70)
    print("❌ Le serveur ne répond pas")
    print("=" * 70)
    print()
    print("💡 Suggestions:")
    print("   1. Vérifiez que le serveur a démarré: .\start.bat")
    print("   2. Consultez les logs dans le dossier logs/")
    print("   3. Vérifiez qu'aucun autre processus n'utilise le port 8000")
    print()
    return False


if __name__ == "__main__":
    success = check_server()
    sys.exit(0 if success else 1)

