from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from .auth import UserCreate as AuthUserCreate


class UserProfile(BaseModel):
    """Profil utilisateur complet"""
    id: str
    email: EmailStr
    first_name: str
    last_name: str
    phone: Optional[str] = None
    is_active: bool
    is_verified: bool
    currency: str
    language: str
    timezone: str
    notification_preferences: Optional[Dict[str, Any]] = None
    consent_marketing: bool
    consent_data_processing: bool
    consent_location: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None


class UserUpdate(BaseModel):
    """Mise à jour du profil utilisateur"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = None
    currency: Optional[str] = Field(None, pattern="^[A-Z]{3}$")
    language: Optional[str] = Field(None, pattern="^[a-z]{2}$")
    timezone: Optional[str] = None
    notification_preferences: Optional[Dict[str, Any]] = None
    consent_marketing: Optional[bool] = None
    consent_data_processing: Optional[bool] = None
    consent_location: Optional[bool] = None


class UserResponse(BaseModel):
    """Réponse utilisateur simplifiée"""
    id: str
    email: EmailStr
    first_name: str
    last_name: str
    is_active: bool
    is_verified: bool
    created_at: datetime


class UserCreate(AuthUserCreate):
    """Hérite de AuthUserCreate pour la cohérence"""
    pass


class UserLogin(BaseModel):
    """Connexion utilisateur"""
    email: EmailStr
    password: str
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    push_token: Optional[str] = None


class DeviceResponse(BaseModel):
    """Réponse device"""
    id: str
    device_id: str
    device_type: str
    device_name: str
    is_active: bool
    last_seen_at: datetime
    created_at: datetime
