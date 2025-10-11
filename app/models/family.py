from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class FamilyRole(enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class Family(Base):
    __tablename__ = "families"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Configuration famille
    currency = Column(String(3), default="XOF")
    timezone = Column(String(50), default="Africa/Libreville")
    approval_required_amount = Column(String(20), nullable=True)  # Montant nécessitant approbation
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    
    # Relations
    owner = relationship("User")
    members = relationship("FamilyMember", back_populates="family", cascade="all, delete-orphan")
    invitations = relationship("FamilyInvitation", back_populates="family", cascade="all, delete-orphan")
    envelopes = relationship("Envelope", back_populates="family")
    investments = relationship("Investment", back_populates="family")
    audit_logs = relationship("AuditLog", back_populates="family")
    notifications = relationship("Notification", back_populates="family")


class FamilyMember(Base):
    __tablename__ = "family_members"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role = Column(Enum(FamilyRole), default=FamilyRole.MEMBER)
    
    # Permissions spécifiques
    can_manage_envelopes = Column(Boolean, default=True)
    can_manage_transactions = Column(Boolean, default=True)
    can_manage_investments = Column(Boolean, default=False)
    can_invite_members = Column(Boolean, default=False)
    can_approve_transactions = Column(Boolean, default=False)
    can_view_reports = Column(Boolean, default=True)
    can_export_data = Column(Boolean, default=False)
    can_manage_family_settings = Column(Boolean, default=False)
    can_delete_transactions = Column(Boolean, default=False)
    can_modify_budgets = Column(Boolean, default=True)
    
    # Restrictions d'accès
    access_restrictions = Column(JSONB, nullable=True)  # {"daily_limit": 50000, "monthly_limit": 1000000}
    
    # Métadonnées
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    invited_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Relations
    family = relationship("Family", back_populates="members")
    user = relationship("User", back_populates="families", foreign_keys=[user_id])
    inviter = relationship("User", foreign_keys=[invited_by])


class FamilyInvitation(Base):
    __tablename__ = "family_invitations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=False)
    email = Column(String(255), nullable=False)
    invited_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role = Column(Enum(FamilyRole), default=FamilyRole.MEMBER)
    
    # Token d'invitation
    invite_token = Column(String(255), nullable=False, unique=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Statut
    status = Column(String(20), default="pending")  # pending, accepted, expired, revoked
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    accepted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Relations
    family = relationship("Family", back_populates="invitations")
    inviter = relationship("User", foreign_keys=[invited_by])
    accepter = relationship("User", foreign_keys=[accepted_by])