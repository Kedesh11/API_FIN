from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from app.models.family import FamilyRole


class FamilyCreate(BaseModel):
    """Création d'une famille"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    currency: str = Field(default="XOF", pattern="^[A-Z]{3}$")
    timezone: str = Field(default="Africa/Libreville")
    approval_required_amount: Optional[str] = None


class FamilyUpdate(BaseModel):
    """Mise à jour d'une famille"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    currency: Optional[str] = Field(None, pattern="^[A-Z]{3}$")
    timezone: Optional[str] = None
    approval_required_amount: Optional[str] = None


class FamilyResponse(BaseModel):
    """Réponse famille"""
    id: str
    name: str
    description: Optional[str] = None
    owner_id: str
    currency: str
    timezone: str
    approval_required_amount: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    is_active: bool
    
    class Config:
        from_attributes = True


class FamilyMemberResponse(BaseModel):
    """Réponse membre de famille"""
    id: str
    family_id: str
    user_id: str
    role: FamilyRole
    can_manage_envelopes: bool
    can_manage_transactions: bool
    can_manage_investments: bool
    can_invite_members: bool
    can_approve_transactions: bool
    joined_at: datetime
    invited_by: Optional[str] = None
    is_active: bool
    
    # Informations utilisateur
    user_email: Optional[str] = None
    user_first_name: Optional[str] = None
    user_last_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class FamilyInvitationCreate(BaseModel):
    """Création d'une invitation famille"""
    email: EmailStr
    role: FamilyRole = FamilyRole.MEMBER
    message: Optional[str] = None


class FamilyInvitationResponse(BaseModel):
    """Réponse invitation famille"""
    id: str
    family_id: str
    email: EmailStr
    invited_by: str
    role: FamilyRole
    status: str
    created_at: datetime
    expires_at: datetime
    accepted_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class FamilyInvitationAccept(BaseModel):
    """Acceptation d'une invitation"""
    invite_token: str
