"""Schémas pour les jobs/tâches"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal
from app.models.job import JobType, JobStatus


class JobCreate(BaseModel):
    """Création d'un job"""
    job_type: JobType
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    input_data: Optional[Dict[str, Any]] = None
    family_id: Optional[str] = None


class JobResponse(BaseModel):
    """Réponse job"""
    id: str
    job_type: JobType
    status: JobStatus
    priority: str
    progress_percentage: Decimal
    result_message: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

