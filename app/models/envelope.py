from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Numeric, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class Envelope(Base):
    __tablename__ = "envelopes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    parent_envelope_id = Column(UUID(as_uuid=True), ForeignKey("envelopes.id"), nullable=True)
    
    # Informations de base
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(String(50), nullable=False)  # epargne, factures, reves, depenses_perso, etc.
    
    # Gestion financière
    balance = Column(Numeric(15, 2), default=0)
    goal_amount = Column(Numeric(15, 2), nullable=True)
    auto_aggregate_balance = Column(Boolean, default=False)
    
    # Configuration
    color = Column(String(7), nullable=True)  # Code couleur hex
    icon = Column(String(50), nullable=True)  # Nom de l'icône
    is_hidden = Column(Boolean, default=False)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relations
    user = relationship("User", back_populates="envelopes")
    family = relationship("Family", back_populates="envelopes")
    parent = relationship("Envelope", remote_side=[id], backref="sub_envelopes")
    transactions = relationship("Transaction", back_populates="envelope")
    
    # Indexes
    __table_args__ = (
        Index('idx_envelopes_user_family', 'user_id', 'family_id'),
        Index('idx_envelopes_parent', 'parent_envelope_id'),
        Index('idx_envelopes_deleted', 'deleted_at'),
    )
