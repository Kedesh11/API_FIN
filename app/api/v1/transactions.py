from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.transaction import (
    TransactionCreate, TransactionUpdate, TransactionResponse,
    TransactionFilters, TransactionStats
)
from app.models.user import User
from app.services.transaction_service import TransactionService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    transaction_data: TransactionCreate,
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Créer une nouvelle transaction"""
    try:
        transaction_service = TransactionService(db)
        
        transaction = transaction_service.create_transaction(
            user_id=str(current_user.id),
            transaction_data=transaction_data,
            family_id=family_id
        )
        
        return TransactionResponse(
            id=str(transaction.id),
            user_id=str(transaction.user_id),
            family_id=str(transaction.family_id) if transaction.family_id else None,
            envelope_id=str(transaction.envelope_id) if transaction.envelope_id else None,
            account_id=str(transaction.account_id) if transaction.account_id else None,
            amount=float(transaction.amount),
            currency=transaction.currency,
            type=transaction.type,
            status=transaction.status,
            description=transaction.description,
            merchant=transaction.merchant,
            category=transaction.category,
            subcategory=transaction.subcategory,
            transaction_date=transaction.transaction_date,
            value_date=transaction.value_date,
            ml_category_confidence=float(transaction.ml_category_confidence) if transaction.ml_category_confidence else None,
            ml_category_model_version=transaction.ml_category_model_version,
            is_ml_categorized=transaction.is_ml_categorized,
            tags=transaction.tags,
            notes=transaction.notes,
            reference=transaction.reference,
            created_at=transaction.created_at,
            updated_at=transaction.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la création de la transaction: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création de la transaction"
        )


@router.get("/", response_model=List[TransactionResponse])
async def get_transactions(
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    envelope_id: Optional[str] = Query(None, description="ID de l'enveloppe"),
    account_id: Optional[str] = Query(None, description="ID du compte"),
    category: Optional[str] = Query(None, description="Catégorie"),
    merchant: Optional[str] = Query(None, description="Commerçant"),
    type: Optional[str] = Query(None, description="Type de transaction"),
    date_from: Optional[date] = Query(None, description="Date de début"),
    date_to: Optional[date] = Query(None, description="Date de fin"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer toutes les transactions avec filtres"""
    try:
        transaction_service = TransactionService(db)
        
        # Construire les filtres
        filters = TransactionFilters(
            envelope_id=envelope_id,
            account_id=account_id,
            category=category,
            merchant=merchant,
            type=type,
            date_from=date_from,
            date_to=date_to
        )
        
        transactions = transaction_service.get_transactions(
            user_id=str(current_user.id),
            filters=filters,
            family_id=family_id,
            skip=skip,
            limit=limit
        )
        
        return [
            TransactionResponse(
                id=str(t.id),
                user_id=str(t.user_id),
                family_id=str(t.family_id) if t.family_id else None,
                envelope_id=str(t.envelope_id) if t.envelope_id else None,
                account_id=str(t.account_id) if t.account_id else None,
                amount=float(t.amount),
                currency=t.currency,
                type=t.type,
                status=t.status,
                description=t.description,
                merchant=t.merchant,
                category=t.category,
                subcategory=t.subcategory,
                transaction_date=t.transaction_date,
                value_date=t.value_date,
                ml_category_confidence=float(t.ml_category_confidence) if t.ml_category_confidence else None,
                ml_category_model_version=t.ml_category_model_version,
                is_ml_categorized=t.is_ml_categorized,
                tags=t.tags,
                notes=t.notes,
                reference=t.reference,
                created_at=t.created_at,
                updated_at=t.updated_at
            )
            for t in transactions
        ]
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des transactions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des transactions"
        )


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer une transaction par ID"""
    try:
        transaction_service = TransactionService(db)
        
        transaction = transaction_service.get_transaction(
            transaction_id=transaction_id,
            user_id=str(current_user.id)
        )
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction non trouvée"
            )
        
        return TransactionResponse(
            id=str(transaction.id),
            user_id=str(transaction.user_id),
            family_id=str(transaction.family_id) if transaction.family_id else None,
            envelope_id=str(transaction.envelope_id) if transaction.envelope_id else None,
            account_id=str(transaction.account_id) if transaction.account_id else None,
            amount=float(transaction.amount),
            currency=transaction.currency,
            type=transaction.type,
            status=transaction.status,
            description=transaction.description,
            merchant=transaction.merchant,
            category=transaction.category,
            subcategory=transaction.subcategory,
            transaction_date=transaction.transaction_date,
            value_date=transaction.value_date,
            ml_category_confidence=float(transaction.ml_category_confidence) if transaction.ml_category_confidence else None,
            ml_category_model_version=transaction.ml_category_model_version,
            is_ml_categorized=transaction.is_ml_categorized,
            tags=transaction.tags,
            notes=transaction.notes,
            reference=transaction.reference,
            created_at=transaction.created_at,
            updated_at=transaction.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de la transaction: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération de la transaction"
        )


@router.patch("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: str,
    transaction_update: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mettre à jour une transaction"""
    try:
        transaction_service = TransactionService(db)
        
        transaction = transaction_service.update_transaction(
            transaction_id=transaction_id,
            user_id=str(current_user.id),
            transaction_update=transaction_update
        )
        
        return TransactionResponse(
            id=str(transaction.id),
            user_id=str(transaction.user_id),
            family_id=str(transaction.family_id) if transaction.family_id else None,
            envelope_id=str(transaction.envelope_id) if transaction.envelope_id else None,
            account_id=str(transaction.account_id) if transaction.account_id else None,
            amount=float(transaction.amount),
            currency=transaction.currency,
            type=transaction.type,
            status=transaction.status,
            description=transaction.description,
            merchant=transaction.merchant,
            category=transaction.category,
            subcategory=transaction.subcategory,
            transaction_date=transaction.transaction_date,
            value_date=transaction.value_date,
            ml_category_confidence=float(transaction.ml_category_confidence) if transaction.ml_category_confidence else None,
            ml_category_model_version=transaction.ml_category_model_version,
            is_ml_categorized=transaction.is_ml_categorized,
            tags=transaction.tags,
            notes=transaction.notes,
            reference=transaction.reference,
            created_at=transaction.created_at,
            updated_at=transaction.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour de la transaction: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour de la transaction"
        )


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Supprimer une transaction"""
    try:
        transaction_service = TransactionService(db)
        
        transaction_service.delete_transaction(
            transaction_id=transaction_id,
            user_id=str(current_user.id)
        )
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la suppression de la transaction: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la suppression de la transaction"
        )


@router.get("/stats/summary", response_model=TransactionStats)
async def get_transaction_stats(
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    date_from: Optional[date] = Query(None, description="Date de début"),
    date_to: Optional[date] = Query(None, description="Date de fin"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les statistiques des transactions"""
    try:
        transaction_service = TransactionService(db)
        
        stats = transaction_service.get_transaction_stats(
            user_id=str(current_user.id),
            family_id=family_id,
            date_from=date_from,
            date_to=date_to
        )
        
        return TransactionStats(
            total_amount=stats["total_amount"],
            transaction_count=stats["transaction_count"],
            average_amount=stats["average_amount"],
            categories=stats["categories"],
            merchants=stats["merchants"],
            monthly_trend=stats["monthly_trend"]
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des statistiques: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des statistiques"
        )


@router.post("/{transaction_id}/categorize", response_model=TransactionResponse)
async def categorize_transaction(
    transaction_id: str,
    category: str = Query(..., description="Catégorie"),
    subcategory: Optional[str] = Query(None, description="Sous-catégorie"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Catégoriser manuellement une transaction"""
    try:
        transaction_service = TransactionService(db)
        
        # Vérifier l'accès
        transaction = transaction_service.get_transaction(
            transaction_id=transaction_id,
            user_id=str(current_user.id)
        )
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction non trouvée"
            )
        
        transaction = transaction_service.categorize_transaction(
            transaction_id=transaction_id,
            category=category,
            subcategory=subcategory
        )
        
        return TransactionResponse(
            id=str(transaction.id),
            user_id=str(transaction.user_id),
            family_id=str(transaction.family_id) if transaction.family_id else None,
            envelope_id=str(transaction.envelope_id) if transaction.envelope_id else None,
            account_id=str(transaction.account_id) if transaction.account_id else None,
            amount=float(transaction.amount),
            currency=transaction.currency,
            type=transaction.type,
            status=transaction.status,
            description=transaction.description,
            merchant=transaction.merchant,
            category=transaction.category,
            subcategory=transaction.subcategory,
            transaction_date=transaction.transaction_date,
            value_date=transaction.value_date,
            ml_category_confidence=float(transaction.ml_category_confidence) if transaction.ml_category_confidence else None,
            ml_category_model_version=transaction.ml_category_model_version,
            is_ml_categorized=transaction.is_ml_categorized,
            tags=transaction.tags,
            notes=transaction.notes,
            reference=transaction.reference,
            created_at=transaction.created_at,
            updated_at=transaction.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la catégorisation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la catégorisation"
        )

