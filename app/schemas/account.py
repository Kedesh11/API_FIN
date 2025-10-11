from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from decimal import Decimal
import uuid
from app.models.account import AccountType, AccountStatus


class AccountCreate(BaseModel):
    """Création d'un compte"""
    name: str = Field(..., min_length=1, max_length=255)
    type: AccountType
    family_id: Optional[str] = None
    balance: Optional[Decimal] = Field(default=0)
    currency: str = Field(default="XOF", pattern="^[A-Z]{3}$")
    credit_limit: Optional[Decimal] = Field(None, ge=0)
    provider: Optional[str] = Field(None, max_length=100)
    external_account_id: Optional[str] = Field(None, max_length=255)
    provider_metadata: Optional[Dict[str, Any]] = None
    
    @field_validator('family_id')
    @classmethod
    def validate_optional_uuid(cls, v):
        """Valider strictement les UUID optionnels"""
        if v is None or v == "":
            return None
        
        if v == "string" or len(v) < 36:
            return None
        
        try:
            uuid.UUID(v)
            return v
        except (ValueError, AttributeError):
            return None


class AccountUpdate(BaseModel):
    """Mise à jour d'un compte"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    status: Optional[AccountStatus] = None
    balance: Optional[Decimal] = None
    credit_limit: Optional[Decimal] = Field(None, ge=0)
    provider_metadata: Optional[Dict[str, Any]] = None


class AccountResponse(BaseModel):
    """Réponse compte"""
    id: str
    user_id: str
    family_id: Optional[str] = None
    name: str
    type: AccountType
    status: AccountStatus
    balance: float
    currency: str
    credit_limit: Optional[float] = None
    provider: Optional[str] = None
    external_account_id: Optional[str] = None
    provider_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_sync_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class AccountSyncResponse(BaseModel):
    """Réponse de synchronisation de compte"""
    id: str
    account_id: str
    status: str
    sync_type: str
    transactions_imported: int
    transactions_updated: int
    transactions_failed: int
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class AccountStats(BaseModel):
    """Statistiques des comptes"""
    total_accounts: int
    total_balance: float
    by_type: Dict[str, Dict[str, Any]]
    by_status: Dict[str, int]
