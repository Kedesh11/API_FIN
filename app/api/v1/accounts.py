from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.account import (
    AccountCreate, AccountUpdate, AccountResponse, AccountStats
)
from app.models.user import User
from app.services.account_service import AccountService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.post("/", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    account_data: AccountCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Créer un nouveau compte bancaire"""
    try:
        account_service = AccountService(db)
        
        account = account_service.create_account(
            user_id=str(current_user.id),
            account_data=account_data
        )
        
        return AccountResponse(
            id=str(account.id),
            user_id=str(account.user_id),
            family_id=str(account.family_id) if account.family_id else None,
            name=account.name,
            type=account.type,
            status=account.status,
            balance=float(account.balance),
            currency=account.currency,
            credit_limit=float(account.credit_limit) if account.credit_limit else None,
            provider=account.provider,
            external_account_id=account.external_account_id,
            provider_metadata=account.provider_metadata,
            created_at=account.created_at,
            updated_at=account.updated_at,
            last_sync_at=account.last_sync_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la création du compte: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création du compte"
        )


@router.get("/", response_model=List[AccountResponse])
async def get_accounts(
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    include_inactive: bool = Query(False, description="Inclure les comptes inactifs"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer tous les comptes de l'utilisateur ou d'une famille"""
    try:
        account_service = AccountService(db)
        
        accounts = account_service.get_user_accounts(
            user_id=str(current_user.id),
            family_id=family_id,
            include_inactive=include_inactive
        )
        
        return [
            AccountResponse(
                id=str(account.id),
                user_id=str(account.user_id),
                family_id=str(account.family_id) if account.family_id else None,
                name=account.name,
                type=account.type,
                status=account.status,
                balance=float(account.balance),
                currency=account.currency,
                credit_limit=float(account.credit_limit) if account.credit_limit else None,
                provider=account.provider,
                external_account_id=account.external_account_id,
                provider_metadata=account.provider_metadata,
                created_at=account.created_at,
                updated_at=account.updated_at,
                last_sync_at=account.last_sync_at
            )
            for account in accounts
        ]
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des comptes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des comptes"
        )


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer un compte par ID"""
    try:
        account_service = AccountService(db)
        
        account = account_service.get_account(
            account_id=account_id,
            user_id=str(current_user.id)
        )
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Compte non trouvé"
            )
        
        return AccountResponse(
            id=str(account.id),
            user_id=str(account.user_id),
            family_id=str(account.family_id) if account.family_id else None,
            name=account.name,
            type=account.type,
            status=account.status,
            balance=float(account.balance),
            currency=account.currency,
            credit_limit=float(account.credit_limit) if account.credit_limit else None,
            provider=account.provider,
            external_account_id=account.external_account_id,
            provider_metadata=account.provider_metadata,
            created_at=account.created_at,
            updated_at=account.updated_at,
            last_sync_at=account.last_sync_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération du compte: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération du compte"
        )


@router.patch("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: str,
    account_update: AccountUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mettre à jour un compte"""
    try:
        account_service = AccountService(db)
        
        account = account_service.update_account(
            account_id=account_id,
            user_id=str(current_user.id),
            account_update=account_update
        )
        
        return AccountResponse(
            id=str(account.id),
            user_id=str(account.user_id),
            family_id=str(account.family_id) if account.family_id else None,
            name=account.name,
            type=account.type,
            status=account.status,
            balance=float(account.balance),
            currency=account.currency,
            credit_limit=float(account.credit_limit) if account.credit_limit else None,
            provider=account.provider,
            external_account_id=account.external_account_id,
            provider_metadata=account.provider_metadata,
            created_at=account.created_at,
            updated_at=account.updated_at,
            last_sync_at=account.last_sync_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour du compte: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour du compte"
        )


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Supprimer un compte"""
    try:
        account_service = AccountService(db)
        
        account_service.delete_account(
            account_id=account_id,
            user_id=str(current_user.id)
        )
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la suppression du compte: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la suppression du compte"
        )


@router.post("/{account_id}/sync")
async def sync_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Synchroniser un compte externe"""
    try:
        account_service = AccountService(db)
        
        result = account_service.sync_account(
            account_id=account_id,
            user_id=str(current_user.id)
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la synchronisation du compte: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la synchronisation du compte"
        )


@router.get("/stats/summary", response_model=AccountStats)
async def get_account_stats(
    family_id: Optional[str] = Query(None, description="ID de la famille"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les statistiques des comptes"""
    try:
        account_service = AccountService(db)
        
        stats = account_service.get_account_stats(
            user_id=str(current_user.id),
            family_id=family_id
        )
        
        return AccountStats(
            total_accounts=stats["total_accounts"],
            total_balance=stats["total_balance"],
            by_type=stats["by_type"],
            by_status=stats["by_status"]
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des statistiques: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des statistiques"
        )

