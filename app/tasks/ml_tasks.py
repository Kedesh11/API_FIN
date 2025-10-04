from celery import Task
from sqlalchemy.orm import sessionmaker
from app.core.database import engine
from app.core.celery_app import celery_app
from app.models.ml import MLModel, MLRequest, MLResult, ModelType, ModelStatus, RequestStatus
from app.models.job import Job, JobType, JobStatus
from app.services.ml_service import MLService
import logging
import pandas as pd
from datetime import datetime
import uuid
import numpy as np

logger = logging.getLogger(__name__)

# Session factory pour les tâches
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class DatabaseTask(Task):
    """Tâche avec gestion automatique de la session DB"""
    
    def __init__(self):
        self._session = None

    @property
    def session(self):
        if self._session is None:
            self._session = SessionLocal()
        return self._session

    def after_return(self, *args, **kwargs):
        if self._session:
            self._session.close()
            self._session = None


@celery_app.task(bind=True, base=DatabaseTask)
def train_transaction_categorization_model(self, training_data_id: str):
    """Entraîner un modèle de catégorisation de transactions"""
    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import classification_report
        import joblib
        
        ml_service = MLService(self.session)
        
        # Récupérer les données d'entraînement
        training_data = ml_service.get_training_data(training_data_id)
        
        if not training_data:
            raise ValueError(f"Données d'entraînement {training_data_id} non trouvées")
        
        # Préparer les données
        descriptions = training_data['descriptions'].tolist()
        categories = training_data['categories'].tolist()
        
        # Vectorisation TF-IDF
        vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        
        X = vectorizer.fit_transform(descriptions)
        y = categories
        
        # Division train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Entraînement du modèle
        model = RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            n_jobs=-1
        )
        
        model.fit(X_train, y_train)
        
        # Évaluation
        y_pred = model.predict(X_test)
        accuracy = model.score(X_test, y_test)
        
        # Créer un nouveau modèle en base
        model_record = MLModel(
            name="Transaction Categorization Model",
            type=ModelType.TRANSACTION_CATEGORIZATION,
            version=f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            status=ModelStatus.ACTIVE,
            accuracy=accuracy,
            hyperparameters={
                "n_estimators": 100,
                "max_features": 1000,
                "ngram_range": (1, 2)
            },
            training_data_hash=training_data_id
        )
        
        self.session.add(model_record)
        self.session.commit()
        
        # Sauvegarder le modèle
        model_path = f"models/categorization_model_{model_record.id}.joblib"
        joblib.dump(model, model_path)
        
        vectorizer_path = f"models/vectorizer_{model_record.id}.joblib"
        joblib.dump(vectorizer, vectorizer_path)
        
        # Mettre à jour le modèle avec les chemins
        model_record.mlflow_model_uri = model_path
        self.session.commit()
        
        logger.info(f"Modèle de catégorisation entraîné: {model_record.id} (accuracy: {accuracy:.3f})")
        
        return {
            "status": "completed",
            "model_id": str(model_record.id),
            "accuracy": accuracy,
            "model_path": model_path
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de l'entraînement du modèle: {e}")
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def train_spending_forecast_model(self, user_id: str, family_id: str = None):
    """Entraîner un modèle de prévision de dépenses"""
    try:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.preprocessing import StandardScaler
        import joblib
        
        ml_service = MLService(self.session)
        
        # Récupérer les données historiques
        historical_data = ml_service.get_spending_historical_data(user_id, family_id)
        
        if len(historical_data) < 30:  # Au moins 30 jours de données
            raise ValueError("Données insuffisantes pour l'entraînement (minimum 30 jours)")
        
        # Préparer les features
        features = ['day_of_week', 'day_of_month', 'month', 'year', 'is_weekend']
        X = historical_data[features].values
        y = historical_data['daily_amount'].values
        
        # Normalisation
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Entraînement
        model = RandomForestRegressor(
            n_estimators=100,
            random_state=42,
            n_jobs=-1
        )
        
        model.fit(X_scaled, y)
        
        # Évaluation
        score = model.score(X_scaled, y)
        
        # Créer le modèle en base
        model_record = MLModel(
            name="Spending Forecast Model",
            type=ModelType.SPENDING_FORECAST,
            version=f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            status=ModelStatus.ACTIVE,
            accuracy=score,
            hyperparameters={
                "n_estimators": 100,
                "features": features
            }
        )
        
        self.session.add(model_record)
        self.session.commit()
        
        # Sauvegarder le modèle
        model_path = f"models/spending_forecast_{model_record.id}.joblib"
        joblib.dump(model, model_path)
        
        scaler_path = f"models/scaler_{model_record.id}.joblib"
        joblib.dump(scaler, scaler_path)
        
        model_record.mlflow_model_uri = model_path
        self.session.commit()
        
        logger.info(f"Modèle de prévision entraîné: {model_record.id} (R²: {score:.3f})")
        
        return {
            "status": "completed",
            "model_id": str(model_record.id),
            "score": score,
            "model_path": model_path
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de l'entraînement du modèle de prévision: {e}")
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def analyze_investment_with_ai(self, request_id: str):
    """Analyser un investissement avec l'IA"""
    try:
        from app.models.investment import Investment
        from app.models.ml import MLRequest
        
        # Récupérer la requête
        ml_request = self.session.query(MLRequest).filter(
            MLRequest.id == request_id
        ).first()
        
        if not ml_request:
            raise ValueError(f"Requête ML {request_id} non trouvée")
        
        # Mettre à jour le statut
        ml_request.status = RequestStatus.PROCESSING
        self.session.commit()
        
        # Récupérer l'investissement
        investment = self.session.query(Investment).filter(
            Investment.id == ml_request.input_data.get("investment_id")
        ).first()
        
        if not investment:
            raise ValueError("Investissement non trouvé")
        
        # Simulation Monte Carlo pour la prévision de rendement
        np.random.seed(42)
        n_simulations = 10000
        time_horizon = investment.expected_horizon_months / 12  # en années
        
        # Paramètres de simulation (à adapter selon les données de marché)
        expected_return = 0.08  # 8% annuel
        volatility = 0.15  # 15% de volatilité
        
        # Simulation
        returns = np.random.normal(expected_return, volatility, n_simulations)
        final_values = investment.amount_principal * np.exp(returns * time_horizon)
        
        # Calcul des métriques
        mean_return = np.mean(final_values)
        std_return = np.std(final_values)
        percentiles = {
            "p5": np.percentile(final_values, 5),
            "p25": np.percentile(final_values, 25),
            "p50": np.percentile(final_values, 50),
            "p75": np.percentile(final_values, 75),
            "p95": np.percentile(final_values, 95)
        }
        
        # Analyse de faisabilité
        probability_of_loss = np.sum(final_values < investment.amount_principal) / n_simulations
        
        if probability_of_loss < 0.1:
            feasibility = "ok"
            feasibility_score = 0.9
        elif probability_of_loss < 0.3:
            feasibility = "risky"
            feasibility_score = 0.6
        else:
            feasibility = "not_recommended"
            feasibility_score = 0.3
        
        # Allocation recommandée (simplifiée)
        recommended_allocation = {
            "stocks": 0.6,
            "bonds": 0.3,
            "cash": 0.1
        }
        
        # Créer le résultat
        result = MLResult(
            request_id=request_id,
            model_id=None,  # Pas de modèle spécifique pour cette analyse
            prediction={
                "feasibility": feasibility,
                "feasibility_score": feasibility_score,
                "expected_return_distribution": {
                    "mean": float(mean_return),
                    "std": float(std_return),
                    "percentiles": {k: float(v) for k, v in percentiles.items()}
                },
                "recommended_allocation": recommended_allocation,
                "probability_of_loss": float(probability_of_loss),
                "time_horizon_years": time_horizon
            },
            confidence=feasibility_score,
            explanation={
                "method": "Monte Carlo Simulation",
                "simulations": n_simulations,
                "risk_factors": ["market_volatility", "time_horizon"],
                "recommendation": f"Investissement {feasibility} avec {feasibility_score:.1%} de confiance"
            }
        )
        
        self.session.add(result)
        
        # Mettre à jour la requête
        ml_request.status = RequestStatus.COMPLETED
        ml_request.result_data = result.prediction
        ml_request.confidence_score = result.confidence
        ml_request.completed_at = datetime.utcnow()
        
        self.session.commit()
        
        logger.info(f"Analyse d'investissement terminée: {request_id}")
        
        return {
            "status": "completed",
            "request_id": request_id,
            "feasibility": feasibility,
            "feasibility_score": feasibility_score
        }
        
    except Exception as e:
        # Marquer la requête comme échouée
        if ml_request:
            ml_request.status = RequestStatus.FAILED
            ml_request.error_message = str(e)
            self.session.commit()
        
        logger.error(f"Erreur lors de l'analyse d'investissement: {e}")
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def detect_spending_anomalies(self, user_id: str, family_id: str = None, days: int = 30):
    """Détecter les anomalies de dépenses"""
    try:
        from sklearn.ensemble import IsolationForest
        from app.models.transaction import Transaction
        from app.models.audit import AuditLog, ActionType
        
        # Récupérer les transactions récentes
        from datetime import datetime, timedelta
        start_date = datetime.utcnow() - timedelta(days=days)
        
        transactions = self.session.query(Transaction).filter(
            Transaction.user_id == user_id,
            Transaction.family_id == family_id if family_id else None,
            Transaction.type == "expense",
            Transaction.transaction_date >= start_date.date(),
            Transaction.status == "completed"
        ).all()
        
        if len(transactions) < 10:
            return {"status": "insufficient_data", "anomalies": []}
        
        # Préparer les features
        amounts = [float(t.amount) for t in transactions]
        categories = [t.category or "unknown" for t in transactions]
        
        # Encoder les catégories
        category_encoding = {cat: i for i, cat in enumerate(set(categories))}
        encoded_categories = [category_encoding[cat] for cat in categories]
        
        # Features pour l'anomalie detection
        X = np.column_stack([amounts, encoded_categories])
        
        # Détection d'anomalies
        iso_forest = IsolationForest(contamination=0.1, random_state=42)
        anomaly_labels = iso_forest.fit_predict(X)
        
        # Identifier les anomalies
        anomalies = []
        for i, (transaction, label) in enumerate(zip(transactions, anomaly_labels)):
            if label == -1:  # Anomalie détectée
                anomaly_score = iso_forest.score_samples([X[i]])[0]
                anomalies.append({
                    "transaction_id": str(transaction.id),
                    "amount": float(transaction.amount),
                    "category": transaction.category,
                    "description": transaction.description,
                    "date": transaction.transaction_date.isoformat(),
                    "anomaly_score": float(anomaly_score)
                })
                
                # Créer un log d'audit
                audit_log = AuditLog(
                    family_id=family_id,
                    user_id=user_id,
                    target_type="transaction",
                    target_id=transaction.id,
                    action_type=ActionType.UPDATE,
                    description=f"Anomalie de dépense détectée: {transaction.amount}€",
                    metadata={
                        "anomaly_score": float(anomaly_score),
                        "detection_method": "IsolationForest"
                    }
                )
                self.session.add(audit_log)
        
        self.session.commit()
        
        logger.info(f"Détection d'anomalies terminée: {len(anomalies)} anomalies trouvées")
        
        return {
            "status": "completed",
            "anomalies": anomalies,
            "total_transactions": len(transactions)
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la détection d'anomalies: {e}")
        raise
