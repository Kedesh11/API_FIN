from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from decimal import Decimal


class EnvelopeCreate(BaseModel):
    """Création d'une enveloppe"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    type: str = Field(..., min_length=1, max_length=50)
    parent_envelope_id: Optional[str] = None
    goal_amount: Optional[Decimal] = Field(None, ge=0)
    auto_aggregate_balance: bool = False
    color: Optional[str] = Field(None, regex="^#[0-9A-Fa-f]{6}$")
    icon: Optional[str] = None


class EnvelopeUpdate(BaseModel):
    """Mise à jour d'une enveloppe"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    type: Optional[str] = Field(None, min_length=1, max_length=50)
    goal_amount: Optional[Decimal] = Field(None, ge=0)
    auto_aggregate_balance: Optional[bool] = None
    color: Optional[str] = Field(None, regex="^#[0-9A-Fa-f]{6}$")
    icon: Optional[str] = None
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
    balance: Decimal
    goal_amount: Optional[Decimal] = None
    auto_aggregate_balance: bool
    color: Optional[str] = None
    icon: Optional[str] = None
    is_hidden: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Enveloppes enfants (optionnel)
    sub_envelopes: Optional[list['EnvelopeResponse']] = None
    
    class Config:
        from_attributes = True


class EnvelopeAllocation(BaseModel):
    """Allocation entre enveloppes"""
    from_envelope_id: str
    to_envelope_id: str
    amount: Decimal = Field(..., gt=0)
    description: Optional[str] = None


class EnvelopeTransfer(BaseModel):
    """Transfert d'argent"""
    amount: Decimal = Field(..., gt=0)
    description: Optional[str] = None
    transaction_date: Optional[datetime] = None


class EnvelopeSummary(BaseModel):
    """Résumé d'enveloppe pour dashboard"""
    id: str
    name: str
    type: str
    balance: Decimal
    goal_amount: Optional[Decimal] = None
    percentage_of_goal: Optional[float] = None
    monthly_change: Decimal
    color: Optional[str] = None
    icon: Optional[str] = None
