from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.envelope import (
    EnvelopeCreate, EnvelopeUpdate, EnvelopeResponse, EnvelopeAllocation
)
from app.models.user import User
from app.models.envelope import Envelope
from app.services.envelope_service import EnvelopeService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/envelopes", tags=["envelopes"])


@router.post("/", response_model=EnvelopeResponse, status_code=status.HTTP_201_CREATED)
async def create_envelope(
    envelope_data: EnvelopeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Créer une nouvelle enveloppe budgétaire"""
    try:
        envelope_service = EnvelopeService(db)
        
        envelope = envelope_service.create_envelope(
            user_id=str(current_user.id),
            envelope_data=envelope_data,
            family_id=envelope_data.family_id
        )
        
        return EnvelopeResponse(
            id=str(envelope.id),
            user_id=str(envelope.user_id) if envelope.user_id else None,
            family_id=str(envelope.family_id) if envelope.family_id else None,
            parent_envelope_id=str(envelope.parent_envelope_id) if envelope.parent_envelope_id else None,
            name=envelope.name,
            description=envelope.description,
            type=envelope.type,
            balance=float(envelope.balance),
            goal_amount=float(envelope.goal_amount) if envelope.goal_amount else None,
            auto_aggregate_balance=envelope.auto_aggregate_balance,
            color=envelope.color,
            icon=envelope.icon,
            is_hidden=envelope.is_hidden,
            created_at=envelope.created_at,
            updated_at=envelope.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la création de l'enveloppe: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création de l'enveloppe"
        )


@router.get("/", response_model=List[EnvelopeResponse])
async def get_envelopes(
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    include_hidden: bool = Query(False, description="Inclure les enveloppes cachées"),
    parent_id: Optional[str] = Query(None, description="ID de l'enveloppe parent"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer toutes les enveloppes de l'utilisateur ou d'une famille"""
    try:
        envelope_service = EnvelopeService(db)
        
        envelopes = envelope_service.get_user_envelopes(
            user_id=str(current_user.id),
            family_id=family_id,
            include_hidden=include_hidden,
            parent_id=parent_id
        )
        
        return [
            EnvelopeResponse(
                id=str(envelope.id),
                user_id=str(envelope.user_id) if envelope.user_id else None,
                family_id=str(envelope.family_id) if envelope.family_id else None,
                parent_envelope_id=str(envelope.parent_envelope_id) if envelope.parent_envelope_id else None,
                name=envelope.name,
                description=envelope.description,
                type=envelope.type,
                balance=float(envelope.balance),
                goal_amount=float(envelope.goal_amount) if envelope.goal_amount else None,
                auto_aggregate_balance=envelope.auto_aggregate_balance,
                color=envelope.color,
                icon=envelope.icon,
                is_hidden=envelope.is_hidden,
                created_at=envelope.created_at,
                updated_at=envelope.updated_at
            )
            for envelope in envelopes
        ]
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des enveloppes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des enveloppes"
        )


@router.get("/{envelope_id}", response_model=EnvelopeResponse)
async def get_envelope(
    envelope_id: str,
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer une enveloppe par ID"""
    try:
        envelope_service = EnvelopeService(db)
        
        envelope = envelope_service.get_envelope(
            envelope_id=envelope_id,
            user_id=str(current_user.id),
            family_id=family_id
        )
        
        if not envelope:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Enveloppe non trouvée"
            )
        
        return EnvelopeResponse(
            id=str(envelope.id),
            user_id=str(envelope.user_id) if envelope.user_id else None,
            family_id=str(envelope.family_id) if envelope.family_id else None,
            parent_envelope_id=str(envelope.parent_envelope_id) if envelope.parent_envelope_id else None,
            name=envelope.name,
            description=envelope.description,
            type=envelope.type,
            balance=float(envelope.balance),
            goal_amount=float(envelope.goal_amount) if envelope.goal_amount else None,
            auto_aggregate_balance=envelope.auto_aggregate_balance,
            color=envelope.color,
            icon=envelope.icon,
            is_hidden=envelope.is_hidden,
            created_at=envelope.created_at,
            updated_at=envelope.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de l'enveloppe: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération de l'enveloppe"
        )


@router.patch("/{envelope_id}", response_model=EnvelopeResponse)
async def update_envelope(
    envelope_id: str,
    envelope_update: EnvelopeUpdate,
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mettre à jour une enveloppe"""
    try:
        envelope_service = EnvelopeService(db)
        
        envelope = envelope_service.update_envelope(
            envelope_id=envelope_id,
            user_id=str(current_user.id),
            envelope_update=envelope_update,
            family_id=family_id
        )
        
        return EnvelopeResponse(
            id=str(envelope.id),
            user_id=str(envelope.user_id) if envelope.user_id else None,
            family_id=str(envelope.family_id) if envelope.family_id else None,
            parent_envelope_id=str(envelope.parent_envelope_id) if envelope.parent_envelope_id else None,
            name=envelope.name,
            description=envelope.description,
            type=envelope.type,
            balance=float(envelope.balance),
            goal_amount=float(envelope.goal_amount) if envelope.goal_amount else None,
            auto_aggregate_balance=envelope.auto_aggregate_balance,
            color=envelope.color,
            icon=envelope.icon,
            is_hidden=envelope.is_hidden,
            created_at=envelope.created_at,
            updated_at=envelope.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour de l'enveloppe: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour de l'enveloppe"
        )


@router.delete("/{envelope_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_envelope(
    envelope_id: str,
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Supprimer une enveloppe"""
    try:
        envelope_service = EnvelopeService(db)
        
        envelope_service.delete_envelope(
            envelope_id=envelope_id,
            user_id=str(current_user.id),
            family_id=family_id
        )
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la suppression de l'enveloppe: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la suppression de l'enveloppe"
        )


@router.get("/{envelope_id}/hierarchy")
async def get_envelope_hierarchy(
    envelope_id: str,
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer la hiérarchie complète d'une enveloppe"""
    try:
        envelope_service = EnvelopeService(db)
        
        hierarchy = envelope_service.get_envelope_hierarchy(
            envelope_id=envelope_id,
            user_id=str(current_user.id),
            family_id=family_id
        )
        
        return {
            "envelope": EnvelopeResponse(
                id=str(hierarchy["envelope"].id),
                user_id=str(hierarchy["envelope"].user_id) if hierarchy["envelope"].user_id else None,
                family_id=str(hierarchy["envelope"].family_id) if hierarchy["envelope"].family_id else None,
                parent_envelope_id=str(hierarchy["envelope"].parent_envelope_id) if hierarchy["envelope"].parent_envelope_id else None,
                name=hierarchy["envelope"].name,
                description=hierarchy["envelope"].description,
                type=hierarchy["envelope"].type,
                balance=float(hierarchy["envelope"].balance),
                goal_amount=float(hierarchy["envelope"].goal_amount) if hierarchy["envelope"].goal_amount else None,
                auto_aggregate_balance=hierarchy["envelope"].auto_aggregate_balance,
                color=hierarchy["envelope"].color,
                icon=hierarchy["envelope"].icon,
                is_hidden=hierarchy["envelope"].is_hidden,
                created_at=hierarchy["envelope"].created_at,
                updated_at=hierarchy["envelope"].updated_at
            ),
            "sub_envelopes": [
                EnvelopeResponse(
                    id=str(sub.id),
                    user_id=str(sub.user_id) if sub.user_id else None,
                    family_id=str(sub.family_id) if sub.family_id else None,
                    parent_envelope_id=str(sub.parent_envelope_id) if sub.parent_envelope_id else None,
                    name=sub.name,
                    description=sub.description,
                    type=sub.type,
                    balance=float(sub.balance),
                    goal_amount=float(sub.goal_amount) if sub.goal_amount else None,
                    auto_aggregate_balance=sub.auto_aggregate_balance,
                    color=sub.color,
                    icon=sub.icon,
                    is_hidden=sub.is_hidden,
                    created_at=sub.created_at,
                    updated_at=sub.updated_at
                )
                for sub in hierarchy["sub_envelopes"]
            ],
            "total_balance": hierarchy["total_balance"],
            "has_children": hierarchy["has_children"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de la hiérarchie: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération de la hiérarchie"
        )


@router.get("/stats/summary")
async def get_envelope_stats(
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les statistiques des enveloppes"""
    try:
        envelope_service = EnvelopeService(db)
        
        stats = envelope_service.get_envelope_stats(
            user_id=str(current_user.id),
            family_id=family_id
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des statistiques: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des statistiques"
        )


@router.post("/{envelope_id}/allocate", response_model=EnvelopeResponse)
async def allocate_to_envelope(
    envelope_id: str,
    allocation: EnvelopeAllocation,
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Allouer ou retirer des fonds d'une enveloppe"""
    try:
        envelope_service = EnvelopeService(db)
        
        # Vérifier les permissions
        envelope = envelope_service.get_envelope(
            envelope_id=envelope_id,
            user_id=str(current_user.id),
            family_id=family_id
        )
        
        if not envelope:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Enveloppe non trouvée"
            )
        
        # Mettre à jour le solde
        operation = "add" if allocation.amount > 0 else "subtract"
        envelope = envelope_service.update_envelope_balance(
            envelope_id=envelope_id,
            amount=abs(allocation.amount),
            operation=operation
        )
        
        return EnvelopeResponse(
            id=str(envelope.id),
            user_id=str(envelope.user_id) if envelope.user_id else None,
            family_id=str(envelope.family_id) if envelope.family_id else None,
            parent_envelope_id=str(envelope.parent_envelope_id) if envelope.parent_envelope_id else None,
            name=envelope.name,
            description=envelope.description,
            type=envelope.type,
            balance=float(envelope.balance),
            goal_amount=float(envelope.goal_amount) if envelope.goal_amount else None,
            auto_aggregate_balance=envelope.auto_aggregate_balance,
            color=envelope.color,
            icon=envelope.icon,
            is_hidden=envelope.is_hidden,
            created_at=envelope.created_at,
            updated_at=envelope.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de l'allocation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'allocation"
        )

