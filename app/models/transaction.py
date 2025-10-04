from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Numeric, Date, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class TransactionType(enum.Enum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class TransactionStatus(enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    envelope_id = Column(UUID(as_uuid=True), ForeignKey("envelopes.id"), nullable=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    
    # Informations de base
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), default="XOF")
    type = Column(Enum(TransactionType), nullable=False)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.COMPLETED)
    
    # Détails transaction
    description = Column(String(500), nullable=False)
    merchant = Column(String(255), nullable=True)
    category = Column(String(100), nullable=True)
    subcategory = Column(String(100), nullable=True)
    
    # Dates
    transaction_date = Column(Date, nullable=False)
    value_date = Column(Date, nullable=True)
    
    # Métadonnées ML
    ml_category_confidence = Column(Numeric(3, 2), nullable=True)  # 0.00 à 1.00
    ml_category_model_version = Column(String(50), nullable=True)
    is_ml_categorized = Column(Boolean, default=False)
    
    # Données supplémentaires
    tags = Column(JSONB, nullable=True)  # Tags personnalisés
    notes = Column(Text, nullable=True)
    reference = Column(String(255), nullable=True)  # Référence externe
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Relations
    user = relationship("User", back_populates="transactions", foreign_keys=[user_id])
    family = relationship("Family")
    envelope = relationship("Envelope", back_populates="transactions")
    account = relationship("Account")
    creator = relationship("User", foreign_keys=[created_by])
    receipts = relationship("TransactionReceipt", back_populates="transaction")
    
    # Indexes
    __table_args__ = (
        Index('idx_transactions_user_date', 'user_id', 'transaction_date'),
        Index('idx_transactions_family_date', 'family_id', 'transaction_date'),
        Index('idx_transactions_envelope', 'envelope_id'),
        Index('idx_transactions_account', 'account_id'),
        Index('idx_transactions_category', 'category'),
        Index('idx_transactions_merchant', 'merchant'),
    )


class TransactionImport(Base):
    __tablename__ = "transaction_imports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    
    # Informations import
    filename = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)  # csv, ofx, qif
    file_size = Column(Numeric(10, 0), nullable=False)
    
    # Statut
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    progress_percentage = Column(Numeric(5, 2), default=0)
    
    # Résultats
    total_records = Column(Numeric(10, 0), default=0)
    imported_records = Column(Numeric(10, 0), default=0)
    failed_records = Column(Numeric(10, 0), default=0)
    error_details = Column(JSONB, nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relations
    user = relationship("User")
    family = relationship("Family")
    account = relationship("Account")


class TransactionReceipt(Base):
    __tablename__ = "transaction_receipts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_id = Column(UUID(as_uuid=True), ForeignKey("transactions.id"), nullable=False)
    
    # Fichier
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)  # Chemin S3
    file_size = Column(Numeric(10, 0), nullable=False)
    mime_type = Column(String(100), nullable=False)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Relations
    transaction = relationship("Transaction", back_populates="receipts")
    creator = relationship("User")
