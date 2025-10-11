from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Numeric, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class Portfolio(Base):
    __tablename__ = "portfolios"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    
    # Informations de base
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Métriques du portefeuille
    total_value = Column(Numeric(15, 2), default=0)
    total_cost = Column(Numeric(15, 2), default=0)
    total_return = Column(Numeric(15, 2), default=0)
    total_return_percentage = Column(Numeric(8, 4), default=0)
    
    # Configuration
    currency = Column(String(3), default="XOF")
    benchmark = Column(String(100), nullable=True)  # Indice de référence
    rebalancing_frequency = Column(String(20), nullable=True)  # monthly, quarterly, annually
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    user = relationship("User")
    family = relationship("Family")
    holdings = relationship("Holding", back_populates="portfolio")
    
    # Indexes
    __table_args__ = (
        Index('idx_portfolios_user', 'user_id'),
        Index('idx_portfolios_family', 'family_id'),
    )


class Holding(Base):
    __tablename__ = "holdings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id = Column(UUID(as_uuid=True), ForeignKey("portfolios.id"), nullable=False)
    
    # Informations asset
    symbol = Column(String(20), nullable=False)  # Ticker symbol
    name = Column(String(255), nullable=False)
    asset_type = Column(String(50), nullable=False)  # stock, etf, bond, crypto, etc.
    
    # Quantités et prix
    quantity = Column(Numeric(15, 6), nullable=False)
    average_cost = Column(Numeric(15, 6), nullable=False)
    current_price = Column(Numeric(15, 6), nullable=True)
    current_value = Column(Numeric(15, 2), nullable=True)
    
    # Performance
    unrealized_gain_loss = Column(Numeric(15, 2), nullable=True)
    unrealized_gain_loss_percentage = Column(Numeric(8, 4), nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_price_update = Column(DateTime(timezone=True), nullable=True)
    
    # Relations
    portfolio = relationship("Portfolio", back_populates="holdings")
    
    # Indexes
    __table_args__ = (
        Index('idx_holdings_portfolio', 'portfolio_id'),
        Index('idx_holdings_symbol', 'symbol'),
    )
