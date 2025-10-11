from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from fastapi import HTTPException, status
from app.models.envelope import Envelope
from app.models.family import FamilyMember
from app.schemas.envelope import EnvelopeCreate, EnvelopeUpdate
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class EnvelopeService:
    """Service pour la gestion des enveloppes budgétaires"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_envelope(
        self,
        user_id: str,
        envelope_data: EnvelopeCreate,
        family_id: Optional[str] = None
    ) -> Envelope:
        """Créer une nouvelle enveloppe"""
        try:
            # Vérifier que l'enveloppe parent existe si spécifiée
            if envelope_data.parent_envelope_id:
                parent = self.db.query(Envelope).filter(
                    Envelope.id == envelope_data.parent_envelope_id,
                    Envelope.deleted_at.is_(None)
                ).first()
                
                if not parent:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Enveloppe parent non trouvée"
                    )
                
                # Vérifier que l'utilisateur a accès à l'enveloppe parent
                if parent.family_id:
                    if parent.family_id != family_id:
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="Accès non autorisé à l'enveloppe parent"
                        )
                elif parent.user_id != user_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Accès non autorisé à l'enveloppe parent"
                    )
            
            # Créer l'enveloppe
            envelope = Envelope(
                user_id=user_id if not family_id else None,
                family_id=family_id,
                parent_envelope_id=envelope_data.parent_envelope_id,
                name=envelope_data.name,
                description=envelope_data.description,
                type=envelope_data.type,
                balance=envelope_data.balance or 0,
                goal_amount=envelope_data.goal_amount,
                auto_aggregate_balance=envelope_data.auto_aggregate_balance,
                color=envelope_data.color,
                icon=envelope_data.icon,
                is_hidden=envelope_data.is_hidden
            )
            
            self.db.add(envelope)
            self.db.commit()
            self.db.refresh(envelope)
            
            logger.info(f"Enveloppe créée: {envelope.name} par utilisateur {user_id}")
            
            return envelope
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la création de l'enveloppe: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la création de l'enveloppe"
            )
    
    def get_envelope(
        self,
        envelope_id: str,
        user_id: str,
        family_id: Optional[str] = None
    ) -> Optional[Envelope]:
        """Récupérer une enveloppe par ID"""
        envelope = self.db.query(Envelope).filter(
            Envelope.id == envelope_id,
            Envelope.deleted_at.is_(None)
        ).first()
        
        if not envelope:
            return None
        
        # Vérifier les permissions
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
        
        return envelope
    
    def get_user_envelopes(
        self,
        user_id: str,
        family_id: Optional[str] = None,
        include_hidden: bool = False,
        parent_id: Optional[str] = None
    ) -> List[Envelope]:
        """Récupérer toutes les enveloppes d'un utilisateur ou famille"""
        query = self.db.query(Envelope).filter(
            Envelope.deleted_at.is_(None)
        )
        
        # Filtrer par utilisateur ou famille
        if family_id:
            query = query.filter(Envelope.family_id == family_id)
        else:
            query = query.filter(Envelope.user_id == user_id)
        
        # Filtrer par parent
        if parent_id:
            query = query.filter(Envelope.parent_envelope_id == parent_id)
        elif parent_id is not None:
            # Si parent_id est None explicitement, ne récupérer que les enveloppes racines
            query = query.filter(Envelope.parent_envelope_id.is_(None))
        
        # Filtrer les enveloppes cachées
        if not include_hidden:
            query = query.filter(Envelope.is_hidden == False)
        
        return query.order_by(Envelope.created_at).all()
    
    def update_envelope(
        self,
        envelope_id: str,
        user_id: str,
        envelope_update: EnvelopeUpdate,
        family_id: Optional[str] = None
    ) -> Envelope:
        """Mettre à jour une enveloppe"""
        try:
            envelope = self.get_envelope(envelope_id, user_id, family_id)
            
            if not envelope:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Enveloppe non trouvée"
                )
            
            # Mettre à jour les champs fournis
            update_data = envelope_update.dict(exclude_unset=True)
            
            # Vérifier le changement de parent
            if "parent_envelope_id" in update_data and update_data["parent_envelope_id"]:
                parent_id = update_data["parent_envelope_id"]
                
                # Éviter les références circulaires
                if parent_id == str(envelope.id):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Une enveloppe ne peut pas être son propre parent"
                    )
                
                # Vérifier que le parent existe
                parent = self.db.query(Envelope).filter(
                    Envelope.id == parent_id,
                    Envelope.deleted_at.is_(None)
                ).first()
                
                if not parent:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Enveloppe parent non trouvée"
                    )
            
            # Appliquer les modifications
            for field, value in update_data.items():
                if hasattr(envelope, field):
                    setattr(envelope, field, value)
            
            envelope.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(envelope)
            
            logger.info(f"Enveloppe mise à jour: {envelope.name}")
            
            return envelope
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour de l'enveloppe: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la mise à jour de l'enveloppe"
            )
    
    def delete_envelope(
        self,
        envelope_id: str,
        user_id: str,
        family_id: Optional[str] = None
    ) -> bool:
        """Supprimer une enveloppe (soft delete)"""
        try:
            envelope = self.get_envelope(envelope_id, user_id, family_id)
            
            if not envelope:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Enveloppe non trouvée"
                )
            
            # Vérifier s'il y a des sous-enveloppes
            sub_envelopes = self.db.query(Envelope).filter(
                Envelope.parent_envelope_id == envelope_id,
                Envelope.deleted_at.is_(None)
            ).count()
            
            if sub_envelopes > 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Impossible de supprimer une enveloppe contenant des sous-enveloppes"
                )
            
            # Soft delete
            envelope.deleted_at = datetime.utcnow()
            
            self.db.commit()
            
            logger.info(f"Enveloppe supprimée: {envelope.name}")
            
            return True
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la suppression de l'enveloppe: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la suppression de l'enveloppe"
            )
    
    def update_envelope_balance(
        self,
        envelope_id: str,
        amount: float,
        operation: str = "add"
    ) -> Envelope:
        """Mettre à jour le solde d'une enveloppe"""
        try:
            envelope = self.db.query(Envelope).filter(
                Envelope.id == envelope_id,
                Envelope.deleted_at.is_(None)
            ).first()
            
            if not envelope:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Enveloppe non trouvée"
                )
            
            if operation == "add":
                envelope.balance = float(envelope.balance) + amount
            elif operation == "subtract":
                envelope.balance = float(envelope.balance) - amount
            elif operation == "set":
                envelope.balance = amount
            else:
                raise ValueError(f"Opération invalide: {operation}")
            
            envelope.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(envelope)
            
            return envelope
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour du solde: {e}")
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de la mise à jour du solde"
            )
    
    def get_envelope_hierarchy(
        self,
        envelope_id: str,
        user_id: str,
        family_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Récupérer la hiérarchie complète d'une enveloppe"""
        envelope = self.get_envelope(envelope_id, user_id, family_id)
        
        if not envelope:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Enveloppe non trouvée"
            )
        
        # Récupérer les sous-enveloppes
        sub_envelopes = self.db.query(Envelope).filter(
            Envelope.parent_envelope_id == envelope_id,
            Envelope.deleted_at.is_(None)
        ).all()
        
        # Calculer le solde total si auto-agrégation
        total_balance = float(envelope.balance)
        if envelope.auto_aggregate_balance:
            for sub in sub_envelopes:
                total_balance += float(sub.balance)
        
        return {
            "envelope": envelope,
            "sub_envelopes": sub_envelopes,
            "total_balance": total_balance,
            "has_children": len(sub_envelopes) > 0
        }
    
    def get_envelope_stats(
        self,
        user_id: str,
        family_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Récupérer les statistiques des enveloppes"""
        envelopes = self.get_user_envelopes(user_id, family_id)
        
        total_balance = sum(float(e.balance) for e in envelopes)
        total_goals = sum(float(e.goal_amount) for e in envelopes if e.goal_amount)
        
        envelopes_by_type = {}
        for envelope in envelopes:
            if envelope.type not in envelopes_by_type:
                envelopes_by_type[envelope.type] = {
                    "count": 0,
                    "total_balance": 0,
                    "total_goal": 0
                }
            
            envelopes_by_type[envelope.type]["count"] += 1
            envelopes_by_type[envelope.type]["total_balance"] += float(envelope.balance)
            if envelope.goal_amount:
                envelopes_by_type[envelope.type]["total_goal"] += float(envelope.goal_amount)
        
        return {
            "total_envelopes": len(envelopes),
            "total_balance": total_balance,
            "total_goals": total_goals,
            "goal_progress": (total_balance / total_goals * 100) if total_goals > 0 else 0,
            "by_type": envelopes_by_type
        }

