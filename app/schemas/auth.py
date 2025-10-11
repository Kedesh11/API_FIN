from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


class Token(BaseModel):
    """Token d'authentification"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    """Données du token"""
    user_id: Optional[str] = None
    email: Optional[str] = None
    family_ids: list[str] = []


class UserLogin(BaseModel):
    """Schéma de connexion utilisateur"""
    email: EmailStr
    password: str
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    push_token: Optional[str] = None


class UserCreate(BaseModel):
    """Schéma de création d'utilisateur"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = None
    currency: str = Field(default="XOF", pattern="^[A-Z]{3}$")
    language: str = Field(default="fr", pattern="^[a-z]{2}$")
    timezone: str = Field(default="Africa/Libreville")
    
    # Consentements RGPD
    consent_marketing: bool = False
    consent_data_processing: bool = True
    consent_location: bool = False


class PasswordResetRequest(BaseModel):
    """Demande de réinitialisation de mot de passe"""
    email: EmailStr


class PasswordReset(BaseModel):
    """Réinitialisation de mot de passe"""
    token: str
    new_password: str = Field(..., min_length=8, max_length=100)


class OAuthCallback(BaseModel):
    """Callback OAuth"""
    code: str
    state: Optional[str] = None
    provider: str = Field(..., pattern="^(google|apple|facebook)$")


class DeviceRegistration(BaseModel):
    """Enregistrement d'un device"""
    device_id: str
    device_type: str = Field(..., pattern="^(ios|android|web)$")
    device_name: str
    push_token: Optional[str] = None
    os_version: Optional[str] = None
    app_version: Optional[str] = None
