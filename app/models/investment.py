from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Numeric, Date, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class InvestmentType(enum.Enum):
    ETF = "etf"
    STOCK = "stock"
    BOND = "bond"
    CRYPTO = "crypto"
    REAL_ESTATE = "real_estate"
    COMMODITY = "commodity"
    FUND = "fund"


class InvestmentStatus(enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class RiskTolerance(enum.Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"
    VERY_AGGRESSIVE = "very_aggressive"


class Investment(Base):
    __tablename__ = "investments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    owner_family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    
    # Informations de base
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(Enum(InvestmentType), nullable=False)
    status = Column(Enum(InvestmentStatus), default=InvestmentStatus.DRAFT)
    
    # Montants
    amount_principal = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), default="XOF")
    current_value = Column(Numeric(15, 2), nullable=True)
    
    # Allocation
    allocation = Column(JSONB, nullable=True)  # {asset_class: percentage}
    
    # Paramètres temporels
    start_date = Column(Date, nullable=False)
    expected_horizon_months = Column(Numeric(6, 0), nullable=False)
    end_date = Column(Date, nullable=True)
    
    # Profil de risque
    risk_tolerance = Column(Enum(RiskTolerance), nullable=False)
    liquidity_requirements = Column(JSONB, nullable=True)
    tax_profile = Column(JSONB, nullable=True)
    fees_estimate = Column(JSONB, nullable=True)
    
    # Métadonnées IA
    ai_recommendation_id = Column(UUID(as_uuid=True), ForeignKey("ml_results.id"), nullable=True)
    ai_confidence_score = Column(Numeric(3, 2), nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Relations
    user = relationship("User", back_populates="investments", foreign_keys=[owner_user_id])
    family = relationship("Family", back_populates="investments")
    ai_recommendation = relationship("MLResult")
    creator = relationship("User", foreign_keys=[created_by])
    tranches = relationship("InvestmentTranche", back_populates="investment")
    history = relationship("InvestmentHistory", back_populates="investment")
    
    # Indexes
    __table_args__ = (
        Index('idx_investments_user', 'owner_user_id'),
        Index('idx_investments_family', 'owner_family_id'),
        Index('idx_investments_status', 'status'),
        Index('idx_investments_type', 'type'),
    )


class InvestmentTranche(Base):
    __tablename__ = "investment_tranches"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investment_id = Column(UUID(as_uuid=True), ForeignKey("investments.id"), nullable=False)
    source_envelope_id = Column(UUID(as_uuid=True), ForeignKey("envelopes.id"), nullable=True)
    
    # Informations tranche
    amount = Column(Numeric(15, 2), nullable=False)
    execution_date = Column(Date, nullable=False)
    execution_price = Column(Numeric(15, 6), nullable=True)
    
    # Statut
    status = Column(String(20), default="pending")  # pending, executed, failed, cancelled
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    executed_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Relations
    investment = relationship("Investment", back_populates="tranches")
    source_envelope = relationship("Envelope")
    creator = relationship("User")
    
    # Indexes
    __table_args__ = (
        Index('idx_investment_tranches_investment', 'investment_id'),
        Index('idx_investment_tranches_envelope', 'source_envelope_id'),
        Index('idx_investment_tranches_date', 'execution_date'),
    )


class InvestmentHistory(Base):
    __tablename__ = "investment_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investment_id = Column(UUID(as_uuid=True), ForeignKey("investments.id"), nullable=False)
    
    # Valeurs historiques
    date = Column(Date, nullable=False)
    value = Column(Numeric(15, 2), nullable=False)
    return_amount = Column(Numeric(15, 2), nullable=True)
    return_percentage = Column(Numeric(8, 4), nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relations
    investment = relationship("Investment", back_populates="history")
    
    # Indexes
    __table_args__ = (
        Index('idx_investment_history_investment_date', 'investment_id', 'date'),
    )
