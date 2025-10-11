from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, date
from decimal import Decimal
from app.models.investment import InvestmentType, InvestmentStatus, RiskTolerance


class InvestmentCreate(BaseModel):
    """Création d'un investissement"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    type: InvestmentType
    amount_principal: Decimal = Field(..., gt=0)
    currency: str = Field(default="XOF", pattern="^[A-Z]{3}$")
    allocation: Optional[Dict[str, float]] = None  # {asset_class: percentage}
    start_date: date
    expected_horizon_months: int = Field(..., ge=1, le=600)  # 1 mois à 50 ans
    risk_tolerance: RiskTolerance
    liquidity_requirements: Optional[Dict[str, Any]] = None
    tax_profile: Optional[Dict[str, Any]] = None
    fees_estimate: Optional[Dict[str, Any]] = None


class InvestmentUpdate(BaseModel):
    """Mise à jour d'un investissement"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    type: Optional[InvestmentType] = None
    amount_principal: Optional[Decimal] = Field(None, gt=0)
    allocation: Optional[Dict[str, float]] = None
    expected_horizon_months: Optional[int] = Field(None, ge=1, le=600)
    risk_tolerance: Optional[RiskTolerance] = None
    liquidity_requirements: Optional[Dict[str, Any]] = None
    tax_profile: Optional[Dict[str, Any]] = None
    fees_estimate: Optional[Dict[str, Any]] = None
    status: Optional[InvestmentStatus] = None


class InvestmentResponse(BaseModel):
    """Réponse investissement"""
    id: str
    owner_user_id: Optional[str] = None
    owner_family_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    type: InvestmentType
    status: InvestmentStatus
    amount_principal: Decimal
    currency: str
    current_value: Optional[Decimal] = None
    allocation: Optional[Dict[str, float]] = None
    start_date: date
    expected_horizon_months: int
    end_date: Optional[date] = None
    risk_tolerance: RiskTolerance
    liquidity_requirements: Optional[Dict[str, Any]] = None
    tax_profile: Optional[Dict[str, Any]] = None
    fees_estimate: Optional[Dict[str, Any]] = None
    ai_recommendation_id: Optional[str] = None
    ai_confidence_score: Optional[float] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Calculs dérivés
    total_return: Optional[Decimal] = None
    total_return_percentage: Optional[float] = None
    days_elapsed: Optional[int] = None
    
    class Config:
        from_attributes = True


class InvestmentTrancheCreate(BaseModel):
    """Création d'une tranche d'investissement"""
    amount: Decimal = Field(..., gt=0)
    execution_date: date
    source_envelope_id: Optional[str] = None


class InvestmentTrancheResponse(BaseModel):
    """Réponse tranche d'investissement"""
    id: str
    investment_id: str
    source_envelope_id: Optional[str] = None
    amount: Decimal
    execution_date: date
    execution_price: Optional[Decimal] = None
    status: str
    created_at: datetime
    executed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class InvestmentHistoryResponse(BaseModel):
    """Historique d'investissement"""
    id: str
    investment_id: str
    date: date
    value: Decimal
    return_amount: Optional[Decimal] = None
    return_percentage: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class InvestmentAnalysisRequest(BaseModel):
    """Demande d'analyse d'investissement IA"""
    investment_id: str
    market_scenarios: Optional[Dict[str, Any]] = None
    risk_tolerance_override: Optional[RiskTolerance] = None


class InvestmentAnalysisResponse(BaseModel):
    """Réponse analyse d'investissement IA"""
    feasibility: str  # ok, risky, not_recommended
    feasibility_score: float
    expected_return_distribution: Dict[str, float]  # mean, std, percentiles
    recommended_allocation: Dict[str, float]
    risk_exposures: Dict[str, Any]
    tax_impact: Dict[str, Any]
    fee_impact: Dict[str, Any]
    suggested_tranches_schedule: list[Dict[str, Any]]
    explainability: Dict[str, Any]
    confidence_metrics: Dict[str, float]
    data_quality_flags: list[str]
