"""Schémas pour les modèles ML et requêtes IA"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal
from app.models.ml import ModelType, RequestStatus


class MLRequestCreate(BaseModel):
    """Création d'une requête ML"""
    request_type: ModelType
    input_data: Dict[str, Any]
    parameters: Optional[Dict[str, Any]] = None


class MLRequestResponse(BaseModel):
    """Réponse requête ML"""
    id: str
    request_type: ModelType
    status: RequestStatus
    input_data: Dict[str, Any]
    result_data: Optional[Dict[str, Any]]
    confidence_score: Optional[Decimal]
    processing_time_ms: Optional[int]
    created_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]
    
    class Config:
        from_attributes = True


class MLResultResponse(BaseModel):
    """Réponse résultat ML"""
    id: str
    prediction: Dict[str, Any]
    confidence: Optional[Decimal]
    explanation: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True

