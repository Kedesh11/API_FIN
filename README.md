# API Gestion Financière & Investissement

API backend pour l'application mobile de gestion financière avec IA et investissement.

## 🚀 Fonctionnalités

### MVP (Phase 1)
- ✅ Authentification JWT avec refresh tokens
- ✅ Gestion des utilisateurs et devices
- ✅ Système de familles/comptes partagés
- ✅ Enveloppes budgétaires hiérarchiques
- ✅ Transactions manuelles
- ✅ Audit et traçabilité
- ✅ Notifications

### Phase 2 (À venir)
- 🔄 Import automatique de transactions (OFX/CSV)
- 🔄 Machine Learning pour catégorisation et prévisions
- 🔄 Module d'investissement avec IA
- 🔄 Dashboard Plotly interactif
- 🔄 Intégrations Open Banking

### Phase 3 (À venir)
- 🔄 Optimisation de portefeuille
- 🔄 Gamification
- 🔄 ML embarqué mobile

## 🛠️ Technologies

- **Backend**: FastAPI (Python)
- **Base de données**: PostgreSQL
- **Cache**: Redis
- **ML**: scikit-learn, TensorFlow, MLflow
- **Authentification**: JWT + OAuth2
- **Visualisations**: Plotly
- **Background Jobs**: Celery

## 📦 Installation

### Prérequis
- Python 3.11+
- PostgreSQL 14+
- Redis 6+

### Installation

1. **Cloner le repository**
```bash
git clone <repository-url>
cd gestion-financiere-api
```

2. **Créer un environnement virtuel**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configuration**
```bash
cp env.example .env
# Éditer .env avec vos paramètres
```

5. **Base de données**
```bash
# Créer la base de données PostgreSQL
createdb gestion_financiere

# Migrations
alembic upgrade head
```

6. **Lancer l'application**
```bash
uvicorn app.main:app --reload
```

L'API sera disponible sur http://localhost:8000

## 📚 Documentation API

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🏗️ Architecture

```
app/
├── api/v1/           # Endpoints API
├── core/            # Configuration et utilitaires
├── models/          # Modèles SQLAlchemy
├── schemas/         # Schémas Pydantic
├── services/        # Logique métier
└── main.py          # Point d'entrée
```

## 🔐 Authentification

L'API utilise JWT avec refresh tokens :

```bash
# Inscription
POST /api/v1/auth/signup
{
  "email": "user@example.com",
  "password": "password123",
  "first_name": "John",
  "last_name": "Doe"
}

# Connexion
POST /api/v1/auth/login
{
  "email": "user@example.com",
  "password": "password123"
}
```

## 👥 Gestion des familles

```bash
# Créer une famille
POST /api/v1/families
{
  "name": "Famille Dupont",
  "description": "Compte familial"
}

# Inviter un membre
POST /api/v1/families/{family_id}/invite
{
  "email": "member@example.com",
  "role": "member"
}
```

## 💰 Enveloppes budgétaires

```bash
# Créer une enveloppe
POST /api/v1/envelopes
{
  "name": "Épargne",
  "type": "epargne",
  "goal_amount": 10000
}

# Créer une sous-enveloppe
POST /api/v1/envelopes
{
  "name": "Vacances",
  "type": "epargne",
  "parent_envelope_id": "envelope-uuid"
}
```

## 📊 Transactions

```bash
# Ajouter une transaction
POST /api/v1/transactions
{
  "amount": 50.00,
  "type": "expense",
  "description": "Courses",
  "category": "alimentation",
  "envelope_id": "envelope-uuid",
  "transaction_date": "2024-01-15"
}
```

## 🧪 Tests

```bash
# Tests unitaires
pytest

# Tests avec couverture
pytest --cov=app

# Tests d'intégration
pytest tests/integration/
```

## 🚀 Déploiement

### Docker

```bash
# Build
docker build -t gestion-financiere-api .

# Run
docker run -p 8000:8000 gestion-financiere-api
```

### Production

1. Configurer les variables d'environnement
2. Lancer les migrations : `alembic upgrade head`
3. Démarrer l'application avec un serveur ASGI (uvicorn, gunicorn)

## 📈 Monitoring

- **Health Check**: `/health`
- **Métriques**: `/metrics` (Prometheus)
- **Logs**: JSON structuré avec correlation IDs

## 🔒 Sécurité

- Chiffrement AES-256 pour les données sensibles
- Validation des entrées avec Pydantic
- Rate limiting
- CORS configuré
- Headers de sécurité

## 📝 Roadmap

### Phase 1 (MVP) - En cours
- [x] Authentification
- [x] Gestion utilisateurs
- [x] Système familles
- [ ] Enveloppes et transactions
- [ ] Dashboard de base

### Phase 2
- [ ] ML pour catégorisation
- [ ] Import automatique
- [ ] Module investissement
- [ ] Notifications avancées

### Phase 3
- [ ] Optimisation portefeuille
- [ ] Gamification
- [ ] Intégrations externes

## 🤝 Contribution

1. Fork le projet
2. Créer une branche feature
3. Commit vos changements
4. Push vers la branche
5. Ouvrir une Pull Request

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.
