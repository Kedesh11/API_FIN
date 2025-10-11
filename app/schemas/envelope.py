from typing import Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from decimal import Decimal
import uuid


class EnvelopeCreate(BaseModel):
    """Création d'une enveloppe"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    type: str = Field(..., min_length=1, max_length=50)
    family_id: Optional[str] = None
    parent_envelope_id: Optional[str] = None
    balance: Optional[Decimal] = Field(default=0, ge=0)
    goal_amount: Optional[Decimal] = Field(None, ge=0)
    auto_aggregate_balance: bool = Field(default=False)
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")
    icon: Optional[str] = Field(None, max_length=50)
    is_hidden: bool = Field(default=False)
    
    @field_validator('family_id', 'parent_envelope_id')
    @classmethod
    def validate_optional_uuid(cls, v):
        """Valider strictement les UUID optionnels"""
        if v is None or v == "":
            return None
        
        # Rejeter les valeurs invalides comme "string"
        if v == "string" or len(v) < 36:
            return None
        
        # Valider que c'est un UUID valide
        try:
            uuid.UUID(v)
            return v
        except (ValueError, AttributeError):
            return None


class EnvelopeUpdate(BaseModel):
    """Mise à jour d'une enveloppe"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    type: Optional[str] = Field(None, min_length=1, max_length=50)
    parent_envelope_id: Optional[str] = None
    goal_amount: Optional[Decimal] = Field(None, ge=0)
    auto_aggregate_balance: Optional[bool] = None
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")
    icon: Optional[str] = Field(None, max_length=50)
    is_hidden: Optional[bool] = None


class EnvelopeResponse(BaseModel):
    """Réponse enveloppe"""
    id: str
    user_id: Optional[str] = None
    family_id: Optional[str] = None
    parent_envelope_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    type: str
    balance: float
    goal_amount: Optional[float] = None
    auto_aggregate_balance: bool
    color: Optional[str] = None
    icon: Optional[str] = None
    is_hidden: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class EnvelopeAllocation(BaseModel):
    """Allocation de fonds à une enveloppe"""
    amount: Decimal = Field(..., description="Montant à allouer (positif) ou retirer (négatif)")
    notes: Optional[str] = Field(None, max_length=500)


class EnvelopeStats(BaseModel):
    """Statistiques des enveloppes"""
    total_envelopes: int
    total_balance: float
    total_goals: float
    goal_progress: float
    by_type: dict
