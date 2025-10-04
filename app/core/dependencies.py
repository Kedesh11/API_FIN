from typing import Optional, Generator
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_token
from app.models.user import User
from app.models.family import FamilyMember
from app.services.auth_service import AuthService
import logging

logger = logging.getLogger(__name__)

# Schéma de sécurité
security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Dépendance pour récupérer l'utilisateur actuel"""
    token = credentials.credentials
    try:
        payload = verify_token(token, "access")
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token invalide"
            )

        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Utilisateur non trouvé"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Compte utilisateur désactivé"
            )

        return user

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la vérification du token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide"
        )


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Dépendance pour récupérer l'utilisateur actif"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Compte utilisateur inactif"
        )
    return current_user


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """Dépendance pour récupérer le service d'authentification"""
    return AuthService(db)


def get_optional_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Dépendance optionnelle pour récupérer l'utilisateur actuel"""
    if not authorization:
        return None
    
    try:
        # Extraire le token du header Authorization
        if authorization.startswith("Bearer "):
            token = authorization[7:]
        else:
            return None

        payload = verify_token(token, "access")
        user_id = payload.get("sub")
        
        if not user_id:
            return None

        user = db.query(User).filter(User.id == user_id).first()
        return user if user and user.is_active else None

    except Exception:
        return None


def get_family_member(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> FamilyMember:
    """Dépendance pour récupérer un membre de famille"""
    family_member = db.query(FamilyMember).filter(
        FamilyMember.family_id == family_id,
        FamilyMember.user_id == current_user.id,
        FamilyMember.is_active == True
    ).first()

    if not family_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès non autorisé à cette famille"
        )

    return family_member


def get_family_admin(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> FamilyMember:
    """Dépendance pour récupérer un administrateur de famille"""
    family_member = db.query(FamilyMember).filter(
        FamilyMember.family_id == family_id,
        FamilyMember.user_id == current_user.id,
        FamilyMember.is_active == True,
        FamilyMember.role.in_(["owner", "admin"])
    ).first()

    if not family_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès administrateur requis"
        )

    return family_member


def get_request_id(x_request_id: Optional[str] = Header(None)) -> Optional[str]:
    """Récupérer l'ID de requête pour le tracing"""
    return x_request_id


def get_client_version(x_client_version: Optional[str] = Header(None)) -> Optional[str]:
    """Récupérer la version du client"""
    return x_client_version
