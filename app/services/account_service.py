from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.account import Account, AccountSync, AccountType, AccountStatus
from app.schemas.account import AccountCreate, AccountUpdate
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AccountService:
    """Service pour la gestion des comptes bancaires"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_account(
        self,
        user_id: str,
        account_data: AccountCreate,
        family_id: Optional[str] = None
    ) -> Account:
        """Créer un nouveau compte"""
        try:
            # Créer le compte
            account = Account(
                user_id=user_id,
                family_id=family_id or account_data.family_id,
                name=account_data.name,
                type=account_data.type,
                status=AccountStatus.ACTIVE,
                balance=account_data.balance or 0,
                currency=account_data.currency,
                credit_limit=account_data.credit_limit,
                provider=account_data.provider,
                external_account_id=account_data.external_account_id,
                provider_metadata=account_data.provider_metadata
            )
            
            self.db.add(account)
            self.db.commit()
            self.db.refresh(account)
            
            logger.info(f"Compte créé: {account.name} par utilisateur {user_id}")
            
            return account
            
        except Exception as e:
            logger.error(f"Erreur lors de la création du compte: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la création du compte"
            )
    
    def get_account(
        self,
        account_id: str,
        user_id: str
    ) -> Optional[Account]:
        """Récupérer un compte par ID"""
        account = self.db.query(Account).filter(
            Account.id == account_id
        ).first()
        
        if not account:
            return None
        
        # Vérifier les permissions
        if account.user_id != user_id:
            # Vérifier si l'utilisateur a accès via une famille
            if not account.family_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Accès non autorisé à ce compte"
                )
        
        return account
    
    def get_user_accounts(
        self,
        user_id: str,
        family_id: Optional[str] = None,
        include_inactive: bool = False
    ) -> List[Account]:
        """Récupérer tous les comptes d'un utilisateur ou famille"""
        query = self.db.query(Account)
        
        # Filtrer par utilisateur ou famille
        if family_id:
            query = query.filter(Account.family_id == family_id)
        else:
            query = query.filter(Account.user_id == user_id)
        
        # Filtrer les comptes inactifs
        if not include_inactive:
            query = query.filter(Account.status == AccountStatus.ACTIVE)
        
        return query.order_by(Account.created_at).all()
    
    def update_account(
        self,
        account_id: str,
        user_id: str,
        account_update: AccountUpdate
    ) -> Account:
        """Mettre à jour un compte"""
        try:
            account = self.get_account(account_id, user_id)
            
            if not account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Compte non trouvé"
                )
            
            # Mettre à jour les champs fournis
            update_data = account_update.dict(exclude_unset=True)
            
            for field, value in update_data.items():
                if hasattr(account, field):
                    setattr(account, field, value)
            
            account.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(account)
            
            logger.info(f"Compte mis à jour: {account.name}")
            
            return account
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour du compte: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la mise à jour du compte"
            )
    
    def delete_account(
        self,
        account_id: str,
        user_id: str
    ) -> bool:
        """Supprimer un compte (définitif)"""
        try:
            account = self.get_account(account_id, user_id)
            
            if not account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Compte non trouvé"
                )
            
            # Vérifier s'il y a des transactions associées
            from app.models.transaction import Transaction
            transaction_count = self.db.query(Transaction).filter(
                Transaction.account_id == account_id
            ).count()
            
            if transaction_count > 0:
                # Plutôt que de supprimer, on désactive le compte
                account.status = AccountStatus.CLOSED
                account.updated_at = datetime.utcnow()
                self.db.commit()
                logger.info(f"Compte fermé (avec transactions): {account.name}")
            else:
                # Suppression définitive si aucune transaction
                self.db.delete(account)
                self.db.commit()
                logger.info(f"Compte supprimé: {account_id}")
            
            return True
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la suppression du compte: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la suppression du compte"
            )
    
    def sync_account(
        self,
        account_id: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Synchroniser un compte externe"""
        try:
            account = self.get_account(account_id, user_id)
            
            if not account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Compte non trouvé"
                )
            
            if not account.provider or not account.external_account_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Ce compte n'est pas connecté à un fournisseur externe"
                )
            
            # Créer un enregistrement de synchronisation
            sync = AccountSync(
                account_id=account_id,
                sync_type="manual",
                status="pending"
            )
            
            self.db.add(sync)
            self.db.commit()
            self.db.refresh(sync)
            
            # TODO: Implémenter la synchronisation réelle avec le fournisseur
            # Pour l'instant, on simule une synchronisation réussie
            sync.status = "completed"
            sync.transactions_imported = 0
            sync.transactions_updated = 0
            sync.transactions_failed = 0
            sync.completed_at = datetime.utcnow()
            
            account.last_sync_at = datetime.utcnow()
            
            self.db.commit()
            
            logger.info(f"Compte synchronisé: {account.name}")
            
            return {
                "sync_id": str(sync.id),
                "status": sync.status,
                "transactions_imported": sync.transactions_imported,
                "message": "Synchronisation réussie"
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la synchronisation du compte: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la synchronisation du compte"
            )
    
    def get_account_stats(
        self,
        user_id: str,
        family_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Récupérer les statistiques des comptes"""
        accounts = self.get_user_accounts(user_id, family_id, include_inactive=True)
        
        total_balance = sum(float(a.balance) for a in accounts if a.status == AccountStatus.ACTIVE)
        
        # Par type
        by_type = {}
        for account in accounts:
            type_name = account.type.value
            if type_name not in by_type:
                by_type[type_name] = {
                    "count": 0,
                    "total_balance": 0,
                    "active_count": 0
                }
            
            by_type[type_name]["count"] += 1
            if account.status == AccountStatus.ACTIVE:
                by_type[type_name]["total_balance"] += float(account.balance)
                by_type[type_name]["active_count"] += 1
        
        # Par statut
        by_status = {}
        for account in accounts:
            status_name = account.status.value
            by_status[status_name] = by_status.get(status_name, 0) + 1
        
        return {
            "total_accounts": len(accounts),
            "active_accounts": by_status.get("active", 0),
            "total_balance": total_balance,
            "by_type": by_type,
            "by_status": by_status
        }
    
    def update_account_balance(
        self,
        account_id: str,
        amount: float,
        operation: str = "add"
    ) -> Account:
        """Mettre à jour le solde d'un compte"""
        try:
            account = self.db.query(Account).filter(
                Account.id == account_id
            ).first()
            
            if not account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Compte non trouvé"
                )
            
            if operation == "add":
                account.balance = float(account.balance) + amount
            elif operation == "subtract":
                account.balance = float(account.balance) - amount
            elif operation == "set":
                account.balance = amount
            else:
                raise ValueError(f"Opération invalide: {operation}")
            
            account.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(account)
            
            return account
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour du solde: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la mise à jour du solde"
            )

