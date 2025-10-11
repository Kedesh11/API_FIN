from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from fastapi import HTTPException, status
from app.models.transaction import Transaction, TransactionType, TransactionStatus
from app.models.envelope import Envelope
from app.models.account import Account
from app.schemas.transaction import TransactionCreate, TransactionUpdate, TransactionFilters
from datetime import datetime, date, timedelta
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


class TransactionService:
    """Service pour la gestion des transactions"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_transaction(
        self,
        user_id: str,
        transaction_data: TransactionCreate,
        family_id: Optional[str] = None
    ) -> Transaction:
        """Créer une nouvelle transaction"""
        try:
            # Vérifier que l'enveloppe existe si spécifiée
            if transaction_data.envelope_id:
                envelope = self.db.query(Envelope).filter(
                    Envelope.id == transaction_data.envelope_id,
                    Envelope.deleted_at.is_(None)
                ).first()
                
                if not envelope:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Enveloppe non trouvée"
                    )
                
                # Vérifier les permissions sur l'enveloppe
                if envelope.family_id:
                    if envelope.family_id != family_id:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="Accès non autorisé à cette enveloppe"
                        )
                elif envelope.user_id != user_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Accès non autorisé à cette enveloppe"
                    )
            
            # Vérifier le compte si spécifié
            if transaction_data.account_id:
                account = self.db.query(Account).filter(
                    Account.id == transaction_data.account_id
                ).first()
                
                if not account:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Compte non trouvé"
                    )
            
            # Créer la transaction
            transaction = Transaction(
                user_id=user_id,
                family_id=family_id,
                envelope_id=transaction_data.envelope_id,
                account_id=transaction_data.account_id,
                amount=transaction_data.amount,
                currency=transaction_data.currency,
                type=transaction_data.type,
                status=TransactionStatus.COMPLETED,
                description=transaction_data.description,
                merchant=transaction_data.merchant,
                category=transaction_data.category,
                subcategory=transaction_data.subcategory,
                transaction_date=transaction_data.transaction_date,
                value_date=transaction_data.value_date,
                tags=transaction_data.tags,
                notes=transaction_data.notes,
                created_by=user_id
            )
            
            self.db.add(transaction)
            
            # Mettre à jour le solde de l'enveloppe si applicable
            if transaction_data.envelope_id:
                self._update_envelope_balance(
                    envelope_id=transaction_data.envelope_id,
                    amount=float(transaction_data.amount),
                    transaction_type=transaction_data.type
                )
            
            self.db.commit()
            self.db.refresh(transaction)
            
            logger.info(f"Transaction créée: {transaction.description} - {transaction.amount}")
            
            return transaction
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la création de la transaction: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la création de la transaction"
            )
    
    def get_transaction(
        self,
        transaction_id: str,
        user_id: str
    ) -> Optional[Transaction]:
        """Récupérer une transaction par ID"""
        transaction = self.db.query(Transaction).filter(
            Transaction.id == transaction_id
        ).first()
        
        if not transaction:
            return None
        
        # Vérifier les permissions
        if transaction.user_id != user_id:
            # Vérifier si l'utilisateur a accès via une famille
            if not transaction.family_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Accès non autorisé à cette transaction"
                )
        
        return transaction
    
    def get_transactions(
        self,
        user_id: str,
        filters: Optional[TransactionFilters] = None,
        family_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Transaction]:
        """Récupérer les transactions avec filtres"""
        query = self.db.query(Transaction)
        
        # Filtrer par utilisateur ou famille
        if family_id:
            query = query.filter(Transaction.family_id == family_id)
        else:
            query = query.filter(Transaction.user_id == user_id)
        
        # Appliquer les filtres
        if filters:
            if filters.envelope_id:
                query = query.filter(Transaction.envelope_id == filters.envelope_id)
            
            if filters.account_id:
                query = query.filter(Transaction.account_id == filters.account_id)
            
            if filters.category:
                query = query.filter(Transaction.category == filters.category)
            
            if filters.merchant:
                query = query.filter(Transaction.merchant.ilike(f"%{filters.merchant}%"))
            
            if filters.type:
                query = query.filter(Transaction.type == filters.type)
            
            if filters.date_from:
                query = query.filter(Transaction.transaction_date >= filters.date_from)
            
            if filters.date_to:
                query = query.filter(Transaction.transaction_date <= filters.date_to)
            
            if filters.amount_min:
                query = query.filter(Transaction.amount >= filters.amount_min)
            
            if filters.amount_max:
                query = query.filter(Transaction.amount <= filters.amount_max)
            
            if filters.tags:
                # Filtrer par tags (PostgreSQL JSONB)
                for tag in filters.tags:
                    query = query.filter(Transaction.tags.contains([tag]))
        
        return query.order_by(Transaction.transaction_date.desc()).offset(skip).limit(limit).all()
    
    def update_transaction(
        self,
        transaction_id: str,
        user_id: str,
        transaction_update: TransactionUpdate
    ) -> Transaction:
        """Mettre à jour une transaction"""
        try:
            transaction = self.get_transaction(transaction_id, user_id)
            
            if not transaction:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Transaction non trouvée"
                )
            
            # Sauvegarder l'ancien montant et enveloppe pour ajustement
            old_amount = float(transaction.amount)
            old_envelope_id = str(transaction.envelope_id) if transaction.envelope_id else None
            old_type = transaction.type
            
            # Mettre à jour les champs fournis
            update_data = transaction_update.dict(exclude_unset=True)
            
            for field, value in update_data.items():
                if hasattr(transaction, field):
                    setattr(transaction, field, value)
            
            transaction.updated_at = datetime.utcnow()
            
            # Ajuster les soldes des enveloppes si nécessaire
            new_amount = float(transaction.amount)
            new_envelope_id = str(transaction.envelope_id) if transaction.envelope_id else None
            new_type = transaction.type
            
            if old_envelope_id or new_envelope_id:
                # Réverser l'ancienne transaction
                if old_envelope_id:
                    self._update_envelope_balance(
                        envelope_id=old_envelope_id,
                        amount=old_amount,
                        transaction_type=old_type,
                        reverse=True
                    )
                
                # Appliquer la nouvelle transaction
                if new_envelope_id:
                    self._update_envelope_balance(
                        envelope_id=new_envelope_id,
                        amount=new_amount,
                        transaction_type=new_type
                    )
            
            self.db.commit()
            self.db.refresh(transaction)
            
            logger.info(f"Transaction mise à jour: {transaction.id}")
            
            return transaction
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour de la transaction: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la mise à jour de la transaction"
            )
    
    def delete_transaction(
        self,
        transaction_id: str,
        user_id: str
    ) -> bool:
        """Supprimer une transaction"""
        try:
            transaction = self.get_transaction(transaction_id, user_id)
            
            if not transaction:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Transaction non trouvée"
                )
            
            # Réverser l'impact sur l'enveloppe
            if transaction.envelope_id:
                self._update_envelope_balance(
                    envelope_id=str(transaction.envelope_id),
                    amount=float(transaction.amount),
                    transaction_type=transaction.type,
                    reverse=True
                )
            
            self.db.delete(transaction)
            self.db.commit()
            
            logger.info(f"Transaction supprimée: {transaction_id}")
            
            return True
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la suppression de la transaction: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la suppression de la transaction"
            )
    
    def get_transaction_stats(
        self,
        user_id: str,
        family_id: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> Dict[str, Any]:
        """Récupérer les statistiques des transactions"""
        query = self.db.query(Transaction)
        
        # Filtrer par utilisateur ou famille
        if family_id:
            query = query.filter(Transaction.family_id == family_id)
        else:
            query = query.filter(Transaction.user_id == user_id)
        
        # Filtrer par date
        if date_from:
            query = query.filter(Transaction.transaction_date >= date_from)
        if date_to:
            query = query.filter(Transaction.transaction_date <= date_to)
        
        transactions = query.all()
        
        # Calculer les statistiques
        total_income = sum(
            float(t.amount) for t in transactions 
            if t.type == TransactionType.INCOME
        )
        total_expense = sum(
            float(t.amount) for t in transactions 
            if t.type == TransactionType.EXPENSE
        )
        
        # Par catégorie
        categories = {}
        for t in transactions:
            if t.category:
                if t.category not in categories:
                    categories[t.category] = 0
                categories[t.category] += float(t.amount)
        
        # Par commerçant
        merchants = {}
        for t in transactions:
            if t.merchant:
                if t.merchant not in merchants:
                    merchants[t.merchant] = 0
                merchants[t.merchant] += float(t.amount)
        
        # Tendance mensuelle
        monthly_trend = self._calculate_monthly_trend(transactions)
        
        return {
            "total_amount": total_income - total_expense,
            "total_income": total_income,
            "total_expense": total_expense,
            "transaction_count": len(transactions),
            "average_amount": (total_income + total_expense) / len(transactions) if transactions else 0,
            "categories": dict(sorted(categories.items(), key=lambda x: x[1], reverse=True)[:10]),
            "merchants": dict(sorted(merchants.items(), key=lambda x: x[1], reverse=True)[:10]),
            "monthly_trend": monthly_trend
        }
    
    def _update_envelope_balance(
        self,
        envelope_id: str,
        amount: float,
        transaction_type: TransactionType,
        reverse: bool = False
    ):
        """Mettre à jour le solde d'une enveloppe en fonction d'une transaction"""
        envelope = self.db.query(Envelope).filter(
            Envelope.id == envelope_id,
            Envelope.deleted_at.is_(None)
        ).first()
        
        if not envelope:
            return
        
        # Calculer l'impact sur le solde
        if transaction_type == TransactionType.INCOME:
            impact = amount if not reverse else -amount
        elif transaction_type == TransactionType.EXPENSE:
            impact = -amount if not reverse else amount
        else:  # TRANSFER
            impact = 0  # Les transferts sont gérés différemment
        
        envelope.balance = float(envelope.balance) + impact
        envelope.updated_at = datetime.utcnow()
    
    def _calculate_monthly_trend(self, transactions: List[Transaction]) -> List[Dict]:
        """Calculer la tendance mensuelle des transactions"""
        monthly_data = {}
        
        for t in transactions:
            month_key = t.transaction_date.strftime("%Y-%m")
            
            if month_key not in monthly_data:
                monthly_data[month_key] = {
                    "month": month_key,
                    "income": 0,
                    "expense": 0,
                    "count": 0
                }
            
            monthly_data[month_key]["count"] += 1
            
            if t.type == TransactionType.INCOME:
                monthly_data[month_key]["income"] += float(t.amount)
            elif t.type == TransactionType.EXPENSE:
                monthly_data[month_key]["expense"] += float(t.amount)
        
        # Convertir en liste et trier
        trend = sorted(monthly_data.values(), key=lambda x: x["month"])
        
        return trend
    
    def categorize_transaction(
        self,
        transaction_id: str,
        category: str,
        subcategory: Optional[str] = None,
        confidence: Optional[float] = None,
        model_version: Optional[str] = None
    ) -> Transaction:
        """Catégoriser une transaction avec ML"""
        try:
            transaction = self.db.query(Transaction).filter(
                Transaction.id == transaction_id
            ).first()
            
            if not transaction:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Transaction non trouvée"
                )
            
            transaction.category = category
            transaction.subcategory = subcategory
            transaction.ml_category_confidence = confidence
            transaction.ml_category_model_version = model_version
            transaction.is_ml_categorized = True
            transaction.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(transaction)
            
            return transaction
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la catégorisation: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la catégorisation"
            )

