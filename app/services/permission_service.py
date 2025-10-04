from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, date
from app.models.family import FamilyMember
from app.models.transaction import Transaction
from app.models.envelope import Envelope
from app.models.investment import Investment
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


class PermissionService:
    """Service de gestion des permissions et restrictions d'accès"""
    
    def __init__(self, db: Session):
        self.db = db

    def check_family_permission(
        self, 
        user_id: str, 
        family_id: str, 
        permission: str
    ) -> bool:
        """Vérifier si un utilisateur a une permission spécifique dans une famille"""
        try:
            family_member = self.db.query(FamilyMember).filter(
                FamilyMember.family_id == family_id,
                FamilyMember.user_id == user_id,
                FamilyMember.is_active == True
            ).first()

            if not family_member:
                return False

            # Vérifier la permission spécifique
            if hasattr(family_member, permission):
                return getattr(family_member, permission)
            
            # Permissions basées sur le rôle
            role_permissions = {
                "owner": {
                    "can_manage_envelopes": True,
                    "can_manage_transactions": True,
                    "can_manage_investments": True,
                    "can_invite_members": True,
                    "can_approve_transactions": True,
                    "can_view_reports": True,
                    "can_export_data": True,
                    "can_manage_family_settings": True,
                    "can_delete_transactions": True,
                    "can_modify_budgets": True
                },
                "admin": {
                    "can_manage_envelopes": True,
                    "can_manage_transactions": True,
                    "can_manage_investments": True,
                    "can_invite_members": True,
                    "can_approve_transactions": True,
                    "can_view_reports": True,
                    "can_export_data": True,
                    "can_manage_family_settings": False,
                    "can_delete_transactions": True,
                    "can_modify_budgets": True
                },
                "member": {
                    "can_manage_envelopes": True,
                    "can_manage_transactions": True,
                    "can_manage_investments": False,
                    "can_invite_members": False,
                    "can_approve_transactions": False,
                    "can_view_reports": True,
                    "can_export_data": False,
                    "can_manage_family_settings": False,
                    "can_delete_transactions": False,
                    "can_modify_budgets": True
                },
                "viewer": {
                    "can_manage_envelopes": False,
                    "can_manage_transactions": False,
                    "can_manage_investments": False,
                    "can_invite_members": False,
                    "can_approve_transactions": False,
                    "can_view_reports": True,
                    "can_export_data": False,
                    "can_manage_family_settings": False,
                    "can_delete_transactions": False,
                    "can_modify_budgets": False
                }
            }

            return role_permissions.get(family_member.role.value, {}).get(permission, False)

        except Exception as e:
            logger.error(f"Erreur lors de la vérification des permissions: {e}")
            return False

    def check_transaction_limits(
        self, 
        user_id: str, 
        family_id: str, 
        amount: Decimal, 
        transaction_date: date
    ) -> Dict[str, Any]:
        """Vérifier les limites de transaction pour un utilisateur"""
        try:
            family_member = self.db.query(FamilyMember).filter(
                FamilyMember.family_id == family_id,
                FamilyMember.user_id == user_id,
                FamilyMember.is_active == True
            ).first()

            if not family_member:
                return {"allowed": False, "reason": "Membre non trouvé"}

            restrictions = family_member.access_restrictions or {}
            
            # Vérifier la limite quotidienne
            daily_limit = restrictions.get("daily_limit")
            if daily_limit:
                daily_spent = self._get_daily_spending(user_id, family_id, transaction_date)
                if daily_spent + amount > Decimal(daily_limit):
                    return {
                        "allowed": False, 
                        "reason": f"Limite quotidienne dépassée ({daily_limit} FCFA)",
                        "current_spent": float(daily_spent),
                        "limit": daily_limit
                    }

            # Vérifier la limite mensuelle
            monthly_limit = restrictions.get("monthly_limit")
            if monthly_limit:
                monthly_spent = self._get_monthly_spending(user_id, family_id, transaction_date)
                if monthly_spent + amount > Decimal(monthly_limit):
                    return {
                        "allowed": False, 
                        "reason": f"Limite mensuelle dépassée ({monthly_limit} FCFA)",
                        "current_spent": float(monthly_spent),
                        "limit": monthly_limit
                    }

            # Vérifier la limite par transaction
            transaction_limit = restrictions.get("transaction_limit")
            if transaction_limit and amount > Decimal(transaction_limit):
                return {
                    "allowed": False, 
                    "reason": f"Montant de transaction trop élevé (max: {transaction_limit} FCFA)",
                    "limit": transaction_limit
                }

            return {"allowed": True}

        except Exception as e:
            logger.error(f"Erreur lors de la vérification des limites: {e}")
            return {"allowed": False, "reason": "Erreur système"}

    def _get_daily_spending(self, user_id: str, family_id: str, date: date) -> Decimal:
        """Récupérer les dépenses quotidiennes d'un utilisateur"""
        daily_transactions = self.db.query(Transaction).filter(
            Transaction.user_id == user_id,
            Transaction.family_id == family_id,
            Transaction.type == "expense",
            Transaction.transaction_date == date,
            Transaction.status == "completed"
        ).all()

        return sum(t.amount for t in daily_transactions)

    def _get_monthly_spending(self, user_id: str, family_id: str, date: date) -> Decimal:
        """Récupérer les dépenses mensuelles d'un utilisateur"""
        from calendar import monthrange
        start_date = date.replace(day=1)
        end_date = date.replace(day=monthrange(date.year, date.month)[1])

        monthly_transactions = self.db.query(Transaction).filter(
            Transaction.user_id == user_id,
            Transaction.family_id == family_id,
            Transaction.type == "expense",
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
            Transaction.status == "completed"
        ).all()

        return sum(t.amount for t in monthly_transactions)

    def check_envelope_access(self, user_id: str, envelope_id: str) -> bool:
        """Vérifier si un utilisateur peut accéder à une enveloppe"""
        try:
            envelope = self.db.query(Envelope).filter(
                Envelope.id == envelope_id
            ).first()

            if not envelope:
                return False

            # Si l'enveloppe appartient à l'utilisateur
            if envelope.user_id == user_id:
                return True

            # Si l'enveloppe appartient à une famille
            if envelope.family_id:
                return self.check_family_permission(
                    user_id, 
                    envelope.family_id, 
                    "can_manage_envelopes"
                )

            return False

        except Exception as e:
            logger.error(f"Erreur lors de la vérification d'accès à l'enveloppe: {e}")
            return False

    def check_investment_access(self, user_id: str, investment_id: str) -> bool:
        """Vérifier si un utilisateur peut accéder à un investissement"""
        try:
            investment = self.db.query(Investment).filter(
                Investment.id == investment_id
            ).first()

            if not investment:
                return False

            # Si l'investissement appartient à l'utilisateur
            if investment.owner_user_id == user_id:
                return True

            # Si l'investissement appartient à une famille
            if investment.owner_family_id:
                return self.check_family_permission(
                    user_id, 
                    investment.owner_family_id, 
                    "can_manage_investments"
                )

            return False

        except Exception as e:
            logger.error(f"Erreur lors de la vérification d'accès à l'investissement: {e}")
            return False

    def set_member_restrictions(
        self, 
        family_id: str, 
        user_id: str, 
        restrictions: Dict[str, Any]
    ) -> bool:
        """Définir les restrictions d'accès pour un membre"""
        try:
            family_member = self.db.query(FamilyMember).filter(
                FamilyMember.family_id == family_id,
                FamilyMember.user_id == user_id,
                FamilyMember.is_active == True
            ).first()

            if not family_member:
                return False

            family_member.access_restrictions = restrictions
            self.db.commit()

            logger.info(f"Restrictions mises à jour pour {user_id} dans la famille {family_id}")
            return True

        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour des restrictions: {e}")
            self.db.rollback()
            return False

    def get_member_restrictions(self, family_id: str, user_id: str) -> Dict[str, Any]:
        """Récupérer les restrictions d'accès d'un membre"""
        try:
            family_member = self.db.query(FamilyMember).filter(
                FamilyMember.family_id == family_id,
                FamilyMember.user_id == user_id,
                FamilyMember.is_active == True
            ).first()

            if not family_member:
                return {}

            return family_member.access_restrictions or {}

        except Exception as e:
            logger.error(f"Erreur lors de la récupération des restrictions: {e}")
            return {}

    def check_approval_required(
        self, 
        family_id: str, 
        amount: Decimal
    ) -> bool:
        """Vérifier si une transaction nécessite une approbation"""
        try:
            from app.models.family import Family
            
            family = self.db.query(Family).filter(Family.id == family_id).first()
            if not family or not family.approval_required_amount:
                return False

            approval_amount = Decimal(family.approval_required_amount)
            return amount >= approval_amount

        except Exception as e:
            logger.error(f"Erreur lors de la vérification d'approbation: {e}")
            return False
