from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Enum, Index, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class JobType(enum.Enum):
    IMPORT_TRANSACTIONS = "import_transactions"
    GENERATE_REPORT = "generate_report"
    ML_TRAINING = "ml_training"
    AI_INVESTMENT_ANALYSIS = "ai_investment_analysis"
    OPTIMIZE_PORTFOLIO = "optimize_portfolio"
    SYNC_ACCOUNT = "sync_account"
    SEND_NOTIFICATION = "send_notification"
    EXPORT_DATA = "export_data"


class JobStatus(enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    family_id = Column(UUID(as_uuid=True), ForeignKey("families.id"), nullable=True)
    
    # Informations du job
    job_type = Column(Enum(JobType), nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.PENDING)
    priority = Column(String(10), default="normal")  # low, normal, high, urgent
    
    # Données du job
    input_data = Column(JSONB, nullable=True)
    output_data = Column(JSONB, nullable=True)
    progress_percentage = Column(Numeric(5, 2), default=0)
    
    # Métadonnées Celery
    celery_task_id = Column(String(255), nullable=True)
    worker_name = Column(String(255), nullable=True)
    
    # Résultats
    result_message = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    estimated_duration_seconds = Column(Numeric(10, 0), nullable=True)
    
    # Relations
    user = relationship("User")
    family = relationship("Family")
    
    # Indexes
    __table_args__ = (
        Index('idx_jobs_user_status', 'user_id', 'status'),
        Index('idx_jobs_family_status', 'family_id', 'status'),
        Index('idx_jobs_type_status', 'job_type', 'status'),
        Index('idx_jobs_celery_task', 'celery_task_id'),
        Index('idx_jobs_created_at', 'created_at'),
    )
