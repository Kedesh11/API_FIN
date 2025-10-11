from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class ActionType(enum.Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    TRANSFER = "transfer"
    APPROVE = "approve"
    REJECT = "reject"
    INVITE = "invite"
    ACCEPT_INVITE = "accept_invite"
    EXPORT_DATA = "export_data"
    IMPORT_DATA = "import_data"


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Informations sur l'action
    target_type = Column(String(100), nullable=False)  # envelope, transaction, investment, etc.
    target_id = Column(UUID(as_uuid=True), nullable=True)
    action_type = Column(Enum(ActionType), nullable=False)
    
    # Détails de l'action
    description = Column(Text, nullable=True)
    diff = Column(JSONB, nullable=True)  # Différences avant/après
    audit_metadata = Column(JSONB, nullable=True)  # Métadonnées supplémentaires
    
    # Informations réseau
    ip_address = Column(String(45), nullable=True)  # Support IPv6
    user_agent = Column(Text, nullable=True)
    request_id = Column(String(255), nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relations
    family = relationship("Family", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")
    
    # Indexes
    __table_args__ = (
        Index('idx_audit_logs_family_created', 'family_id', 'created_at'),
        Index('idx_audit_logs_user_created', 'user_id', 'created_at'),
        Index('idx_audit_logs_target', 'target_type', 'target_id'),
        Index('idx_audit_logs_action_type', 'action_type'),
        Index('idx_audit_logs_created_at', 'created_at'),
    )
