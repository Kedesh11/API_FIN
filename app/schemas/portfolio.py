"""Schémas pour les portefeuilles"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class PortfolioCreate(BaseModel):
    """Création d'un portefeuille"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    currency: str = Field(default="XOF", pattern="^[A-Z]{3}$")
    benchmark: Optional[str] = None
    rebalancing_frequency: Optional[str] = None
    family_id: Optional[str] = None


class PortfolioUpdate(BaseModel):
    """Mise à jour d'un portefeuille"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    benchmark: Optional[str] = None
    rebalancing_frequency: Optional[str] = None


class PortfolioResponse(BaseModel):
    """Réponse portefeuille"""
    id: str
    name: str
    description: Optional[str]
    total_value: Decimal
    total_cost: Decimal
    total_return: Decimal
    total_return_percentage: Decimal
    currency: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class HoldingCreate(BaseModel):
    """Création d'un holding"""
    portfolio_id: str
    symbol: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=255)
    asset_type: str
    quantity: Decimal = Field(..., gt=0)
    average_cost: Decimal = Field(..., gt=0)


class HoldingResponse(BaseModel):
    """Réponse holding"""
    id: str
    symbol: str
    name: str
    asset_type: str
    quantity: Decimal
    average_cost: Decimal
    current_price: Optional[Decimal]
    current_value: Optional[Decimal]
    unrealized_gain_loss: Optional[Decimal]
    unrealized_gain_loss_percentage: Optional[Decimal]
    created_at: datetime
    
    class Config:
        from_attributes = True

