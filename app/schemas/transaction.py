from typing import Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, date
from decimal import Decimal
import uuid
from app.models.transaction import TransactionType, TransactionStatus


class TransactionCreate(BaseModel):
    """Création d'une transaction"""
    amount: Decimal = Field(..., gt=0)
    currency: str = Field(default="XOF", pattern="^[A-Z]{3}$")
    type: TransactionType
    description: str = Field(..., min_length=1, max_length=500)
    merchant: Optional[str] = Field(None, max_length=255)
    category: Optional[str] = Field(None, max_length=100)
    subcategory: Optional[str] = Field(None, max_length=100)
    envelope_id: Optional[str] = None
    account_id: Optional[str] = None
    transaction_date: date
    value_date: Optional[date] = None
    tags: Optional[list[str]] = None
    notes: Optional[str] = None
    
    @field_validator('envelope_id', 'account_id')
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


class TransactionUpdate(BaseModel):
    """Mise à jour d'une transaction"""
    amount: Optional[Decimal] = Field(None, gt=0)
    description: Optional[str] = Field(None, min_length=1, max_length=500)
    merchant: Optional[str] = Field(None, max_length=255)
    category: Optional[str] = Field(None, max_length=100)
    subcategory: Optional[str] = Field(None, max_length=100)
    envelope_id: Optional[str] = None
    transaction_date: Optional[date] = None
    value_date: Optional[date] = None
    tags: Optional[list[str]] = None
    notes: Optional[str] = None


class TransactionResponse(BaseModel):
    """Réponse transaction"""
    id: str
    user_id: str
    family_id: Optional[str] = None
    envelope_id: Optional[str] = None
    account_id: Optional[str] = None
    amount: Decimal
    currency: str
    type: TransactionType
    status: TransactionStatus
    description: str
    merchant: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    transaction_date: date
    value_date: Optional[date] = None
    ml_category_confidence: Optional[float] = None
    ml_category_model_version: Optional[str] = None
    is_ml_categorized: bool
    tags: Optional[list[str]] = None
    notes: Optional[str] = None
    reference: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Informations enveloppe (optionnel)
    envelope_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class TransactionImportResponse(BaseModel):
    """Réponse import de transactions"""
    id: str
    user_id: str
    family_id: Optional[str] = None
    account_id: Optional[str] = None
    filename: str
    file_type: str
    file_size: int
    status: str
    progress_percentage: float
    total_records: int
    imported_records: int
    failed_records: int
    error_details: Optional[dict] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TransactionFilters(BaseModel):
    """Filtres pour les transactions"""
    envelope_id: Optional[str] = None
    account_id: Optional[str] = None
    category: Optional[str] = None
    merchant: Optional[str] = None
    type: Optional[TransactionType] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    amount_min: Optional[Decimal] = None
    amount_max: Optional[Decimal] = None
    tags: Optional[list[str]] = None


class TransactionCategorySuggestion(BaseModel):
    """Suggestion de catégorie ML"""
    category: str
    confidence: float
    model_version: str
    explanation: Optional[str] = None


class TransactionStats(BaseModel):
    """Statistiques des transactions"""
    total_amount: Decimal
    transaction_count: int
    average_amount: Decimal
    categories: dict[str, Decimal]  # category -> total_amount
    merchants: dict[str, Decimal]  # merchant -> total_amount
    monthly_trend: list[dict]  # [{month, amount, count}]
