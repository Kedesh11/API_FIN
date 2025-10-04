from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey, Numeric, JSONB, Enum, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum


class ModelType(enum.Enum):
    TRANSACTION_CATEGORIZATION = "transaction_categorization"
    SPENDING_FORECAST = "spending_forecast"
    ANOMALY_DETECTION = "anomaly_detection"
    INVESTMENT_RECOMMENDATION = "investment_recommendation"
    PORTFOLIO_OPTIMIZATION = "portfolio_optimization"
    MARKET_PREDICTION = "market_prediction"


class ModelStatus(enum.Enum):
    TRAINING = "training"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    FAILED = "failed"


class RequestStatus(enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class MLModel(Base):
    __tablename__ = "ml_models"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Informations du modèle
    name = Column(String(255), nullable=False)
    type = Column(Enum(ModelType), nullable=False)
    version = Column(String(50), nullable=False)
    status = Column(Enum(ModelStatus), default=ModelStatus.TRAINING)
    
    # Métadonnées MLflow
    mlflow_run_id = Column(String(255), nullable=True)
    mlflow_model_uri = Column(String(500), nullable=True)
    
    # Performance
    accuracy = Column(Numeric(5, 4), nullable=True)
    precision = Column(Numeric(5, 4), nullable=True)
    recall = Column(Numeric(5, 4), nullable=True)
    f1_score = Column(Numeric(5, 4), nullable=True)
    
    # Configuration
    hyperparameters = Column(JSONB, nullable=True)
    feature_importance = Column(JSONB, nullable=True)
    training_data_hash = Column(String(255), nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deployed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relations
    requests = relationship("MLRequest", back_populates="model")
    results = relationship("MLResult", back_populates="model")
    
    # Indexes
    __table_args__ = (
        Index('idx_ml_models_type_status', 'type', 'status'),
        Index('idx_ml_models_version', 'version'),
    )


class MLRequest(Base):
    __tablename__ = "ml_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    model_id = Column(UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=True)
    
    # Informations de la requête
    request_type = Column(Enum(ModelType), nullable=False)
    status = Column(Enum(RequestStatus), default=RequestStatus.PENDING)
    
    # Données d'entrée
    input_data = Column(JSONB, nullable=False)
    parameters = Column(JSONB, nullable=True)
    
    # Résultats
    result_data = Column(JSONB, nullable=True)
    confidence_score = Column(Numeric(3, 2), nullable=True)
    processing_time_ms = Column(Numeric(10, 0), nullable=True)
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Relations
    user = relationship("User", back_populates="ml_requests")
    model = relationship("MLModel", back_populates="requests")
    results = relationship("MLResult", back_populates="request")
    
    # Indexes
    __table_args__ = (
        Index('idx_ml_requests_user_status', 'user_id', 'status'),
        Index('idx_ml_requests_type', 'request_type'),
        Index('idx_ml_requests_created_at', 'created_at'),
    )


class MLResult(Base):
    __tablename__ = "ml_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(UUID(as_uuid=True), ForeignKey("ml_requests.id"), nullable=False)
    model_id = Column(UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=False)
    
    # Résultats
    prediction = Column(JSONB, nullable=False)
    confidence = Column(Numeric(3, 2), nullable=True)
    explanation = Column(JSONB, nullable=True)  # SHAP, LIME, etc.
    
    # Métadonnées
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relations
    request = relationship("MLRequest", back_populates="results")
    model = relationship("MLModel", back_populates="results")
    investment_recommendations = relationship("Investment", back_populates="ai_recommendation")
    
    # Indexes
    __table_args__ = (
        Index('idx_ml_results_request', 'request_id'),
        Index('idx_ml_results_model', 'model_id'),
    )
