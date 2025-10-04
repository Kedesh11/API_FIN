from celery import Task
from sqlalchemy.orm import sessionmaker
from app.core.database import engine
from app.core.celery_app import celery_app
from app.models.transaction import TransactionImport, Transaction
from app.models.job import Job, JobType, JobStatus
from app.services.transaction_service import TransactionService
import logging
import pandas as pd
from datetime import datetime
import uuid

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
def import_transactions_from_csv(self, import_id: str, file_path: str):
    """Importer des transactions depuis un fichier CSV"""
    try:
        # Récupérer l'import
        import_record = self.session.query(TransactionImport).filter(
            TransactionImport.id == import_id
        ).first()
        
        if not import_record:
            raise ValueError(f"Import {import_id} non trouvé")
        
        # Mettre à jour le statut
        import_record.status = "processing"
        import_record.progress_percentage = 0
        self.session.commit()
        
        # Lire le fichier CSV
        df = pd.read_csv(file_path)
        total_records = len(df)
        import_record.total_records = total_records
        self.session.commit()
        
        imported_count = 0
        failed_count = 0
        errors = []
        
        # Traiter chaque ligne
        for index, row in df.iterrows():
            try:
                # Convertir la ligne en transaction
                transaction_data = {
                    "user_id": import_record.user_id,
                    "family_id": import_record.family_id,
                    "account_id": import_record.account_id,
                    "amount": float(row.get("amount", 0)),
                    "currency": row.get("currency", "EUR"),
                    "type": row.get("type", "expense"),
                    "description": row.get("description", ""),
                    "merchant": row.get("merchant"),
                    "category": row.get("category"),
                    "subcategory": row.get("subcategory"),
                    "transaction_date": pd.to_datetime(row.get("date")).date(),
                    "value_date": pd.to_datetime(row.get("value_date")).date() if row.get("value_date") else None,
                    "notes": row.get("notes"),
                    "reference": row.get("reference")
                }
                
                # Créer la transaction
                transaction = Transaction(**transaction_data)
                self.session.add(transaction)
                imported_count += 1
                
                # Mettre à jour le progrès
                progress = (index + 1) / total_records * 100
                import_record.progress_percentage = progress
                import_record.imported_records = imported_count
                self.session.commit()
                
            except Exception as e:
                failed_count += 1
                error_msg = f"Ligne {index + 1}: {str(e)}"
                errors.append(error_msg)
                logger.error(f"Erreur lors de l'import ligne {index + 1}: {e}")
        
        # Finaliser l'import
        import_record.status = "completed"
        import_record.progress_percentage = 100
        import_record.imported_records = imported_count
        import_record.failed_records = failed_count
        import_record.error_details = {"errors": errors} if errors else None
        import_record.completed_at = datetime.utcnow()
        self.session.commit()
        
        logger.info(f"Import terminé: {imported_count} importés, {failed_count} échoués")
        
        return {
            "status": "completed",
            "imported": imported_count,
            "failed": failed_count,
            "errors": errors
        }
        
    except Exception as e:
        # Marquer l'import comme échoué
        if import_record:
            import_record.status = "failed"
            import_record.error_details = {"error": str(e)}
            self.session.commit()
        
        logger.error(f"Erreur lors de l'import: {e}")
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def categorize_transactions_batch(self, transaction_ids: list):
    """Catégoriser un lot de transactions avec ML"""
    try:
        from app.services.ml_service import MLService
        
        ml_service = MLService(self.session)
        
        # Récupérer les transactions
        transactions = self.session.query(Transaction).filter(
            Transaction.id.in_(transaction_ids),
            Transaction.category.is_(None)
        ).all()
        
        categorized_count = 0
        
        for transaction in transactions:
            try:
                # Utiliser le service ML pour catégoriser
                category_result = ml_service.categorize_transaction(transaction)
                
                if category_result:
                    transaction.category = category_result.get("category")
                    transaction.subcategory = category_result.get("subcategory")
                    transaction.ml_category_confidence = category_result.get("confidence")
                    transaction.ml_category_model_version = category_result.get("model_version")
                    transaction.is_ml_categorized = True
                    
                    categorized_count += 1
                
            except Exception as e:
                logger.error(f"Erreur lors de la catégorisation de {transaction.id}: {e}")
        
        self.session.commit()
        
        logger.info(f"Catégorisation terminée: {categorized_count}/{len(transactions)} transactions")
        
        return {
            "status": "completed",
            "categorized": categorized_count,
            "total": len(transactions)
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la catégorisation en lot: {e}")
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def generate_monthly_report(self, user_id: str, family_id: str, month: str):
    """Générer un rapport mensuel"""
    try:
        from app.services.report_service import ReportService
        
        report_service = ReportService(self.session)
        
        # Générer le rapport
        report_data = report_service.generate_monthly_report(
            user_id=user_id,
            family_id=family_id,
            month=month
        )
        
        # TODO: Sauvegarder le rapport et envoyer par email
        
        logger.info(f"Rapport mensuel généré pour {user_id}/{family_id} - {month}")
        
        return {
            "status": "completed",
            "report_data": report_data
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la génération du rapport: {e}")
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def sync_account_transactions(self, account_id: str):
    """Synchroniser les transactions d'un compte externe"""
    try:
        from app.services.account_service import AccountService
        
        account_service = AccountService(self.session)
        
        # Synchroniser le compte
        sync_result = account_service.sync_account(account_id)
        
        logger.info(f"Synchronisation terminée pour le compte {account_id}")
        
        return {
            "status": "completed",
            "sync_result": sync_result
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la synchronisation du compte: {e}")
        raise
