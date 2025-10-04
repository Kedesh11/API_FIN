from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_auth_service, get_current_user
from app.schemas.auth import UserCreate, UserLogin, Token, PasswordResetRequest, PasswordReset, OAuthCallback, DeviceRegistration
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService
from app.models.user import User
from app.core.email import EmailService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/signup", response_model=dict)
async def signup(
    user_data: UserCreate,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Créer un nouveau compte utilisateur"""
    try:
        user = await auth_service.create_user(user_data)
        
        # Envoyer email de bienvenue
        try:
            await EmailService.send_welcome_email(
                to_email=user.email,
                user_name=f"{user.first_name} {user.last_name}"
            )
        except Exception as e:
            logger.warning(f"Impossible d'envoyer l'email de bienvenue: {e}")
        
        logger.info(f"Nouvel utilisateur créé: {user.email}")
        
        return {
            "message": "Compte créé avec succès",
            "user_id": str(user.id),
            "email": user.email
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la création du compte: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création du compte"
        )


@router.post("/login", response_model=dict)
async def login(
    login_data: UserLogin,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Connexion utilisateur"""
    try:
        result = await auth_service.login_user(login_data)
        
        logger.info(f"Connexion réussie: {login_data.email}")
        
        return {
            "access_token": result["access_token"],
            "refresh_token": result["refresh_token"],
            "token_type": result["token_type"],
            "expires_in": result["expires_in"],
            "user": {
                "id": str(result["user"].id),
                "email": result["user"].email,
                "first_name": result["user"].first_name,
                "last_name": result["user"].last_name,
                "is_verified": result["user"].is_verified
            },
            "family_ids": result["family_ids"]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la connexion: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la connexion"
        )


@router.post("/refresh", response_model=dict)
async def refresh_token(
    refresh_token: str,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Rafraîchir le token d'accès"""
    try:
        result = await auth_service.refresh_access_token(refresh_token)
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du rafraîchissement du token: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors du rafraîchissement du token"
        )


@router.post("/logout")
async def logout(
    refresh_token: str,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Déconnexion utilisateur"""
    try:
        success = await auth_service.logout_user(refresh_token)
        if success:
            return {"message": "Déconnexion réussie"}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Erreur lors de la déconnexion"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la déconnexion: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la déconnexion"
        )


@router.post("/password-reset-request")
async def request_password_reset(
    reset_data: PasswordResetRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Demander une réinitialisation de mot de passe"""
    try:
        # TODO: Implémenter la logique de réinitialisation
        # - Vérifier si l'email existe
        # - Générer un token de réinitialisation
        # - Envoyer un email avec le lien
        
        return {"message": "Si l'email existe, un lien de réinitialisation a été envoyé"}
    
    except Exception as e:
        logger.error(f"Erreur lors de la demande de réinitialisation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la demande de réinitialisation"
        )


@router.post("/password-reset")
async def reset_password(
    reset_data: PasswordReset,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Réinitialiser le mot de passe"""
    try:
        # TODO: Implémenter la logique de réinitialisation
        # - Vérifier le token
        # - Mettre à jour le mot de passe
        # - Révoquer tous les refresh tokens
        
        return {"message": "Mot de passe réinitialisé avec succès"}
    
    except Exception as e:
        logger.error(f"Erreur lors de la réinitialisation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la réinitialisation"
        )


@router.post("/oauth/callback")
async def oauth_callback(
    callback_data: OAuthCallback,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Callback OAuth (Google, Apple, Facebook)"""
    try:
        # TODO: Implémenter la logique OAuth
        # - Échanger le code contre un token
        # - Récupérer les informations utilisateur
        # - Créer ou connecter l'utilisateur
        
        return {"message": "OAuth callback non implémenté"}
    
    except Exception as e:
        logger.error(f"Erreur lors du callback OAuth: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors du callback OAuth"
        )


@router.post("/me/device")
async def register_device(
    device_data: DeviceRegistration,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Enregistrer un device pour l'utilisateur"""
    try:
        device = await auth_service.register_device(current_user.id, device_data)
        
        return {
            "message": "Device enregistré avec succès",
            "device_id": device.id
        }
    
    except Exception as e:
        logger.error(f"Erreur lors de l'enregistrement du device: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'enregistrement du device"
        )
