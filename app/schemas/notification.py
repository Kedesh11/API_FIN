"""Schémas pour les notifications"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from app.models.notification import NotificationType, NotificationChannel, NotificationStatus


class NotificationCreate(BaseModel):
    """Création d'une notification"""
    title: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)
    type: NotificationType
    channel: NotificationChannel
    user_id: Optional[str] = None
    family_id: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    action_url: Optional[str] = None


class NotificationResponse(BaseModel):
    """Réponse notification"""
    id: str
    title: str
    message: str
    type: NotificationType
    channel: NotificationChannel
    status: NotificationStatus
    data: Optional[Dict[str, Any]]
    action_url: Optional[str]
    created_at: datetime
    sent_at: Optional[datetime]
    read_at: Optional[datetime]
    
    class Config:
        from_attributes = True

