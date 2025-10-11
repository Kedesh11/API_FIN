from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Numeric, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class AccountType(enum.Enum):
    CHECKING = "checking"
    SAVINGS = "savings"
    CREDIT_CARD = "credit_card"
    INVESTMENT = "investment"
    LOAN = "loan"
    MORTGAGE = "mortgage"


class AccountStatus(enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    CLOSED = "closed"
    PENDING = "pending"


class Account(Base):
    __tablename__ = "accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    
    # Informations de base
    name = Column(String(255), nullable=False)
    type = Column(Enum(AccountType), nullable=False)
    status = Column(Enum(AccountStatus), default=AccountStatus.ACTIVE)
    
    # Informations financières
    balance = Column(Numeric(15, 2), default=0)
    currency = Column(String(3), default="XOF")
    credit_limit = Column(Numeric(15, 2), nullable=True)
    
    # Intégration externe
    provider = Column(String(100), nullable=True)  # plaid, saltedge, manual
    external_account_id = Column(String(255), nullable=True)
    provider_metadata = Column(JSONB, nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relations
    user = relationship("User")
    family = relationship("Family")
    transactions = relationship("Transaction", back_populates="account")
    syncs = relationship("AccountSync", back_populates="account")
    
    # Indexes
    __table_args__ = (
        Index('idx_accounts_user', 'user_id'),
        Index('idx_accounts_family', 'family_id'),
        Index('idx_accounts_provider', 'provider'),
        Index('idx_accounts_external_id', 'external_account_id'),
    )


class AccountSync(Base):
    __tablename__ = "account_syncs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    
    # Statut synchronisation
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    sync_type = Column(String(20), nullable=False)  # manual, automatic, webhook
    
    # Résultats
    transactions_imported = Column(Numeric(10, 0), default=0)
    transactions_updated = Column(Numeric(10, 0), default=0)
    transactions_failed = Column(Numeric(10, 0), default=0)
    
    # Détails erreur
    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Métadonnées
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relations
    account = relationship("Account", back_populates="syncs")
