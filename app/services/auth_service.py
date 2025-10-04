from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User, Device, RefreshToken
from app.models.family import FamilyMember
from app.schemas.auth import UserCreate, UserLogin, Token, DeviceRegistration
from app.core.security import (
    verify_password, get_password_hash, create_access_token, 
    create_refresh_token, verify_token, hash_refresh_token
)
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    async def create_user(self, user_data: UserCreate) -> User:
        """Créer un nouvel utilisateur"""
        # Vérifier si l'email existe déjà
        existing_user = self.db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un utilisateur avec cet email existe déjà"
            )

        # Créer l'utilisateur
        hashed_password = get_password_hash(user_data.password)
        user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            currency=user_data.currency,
            language=user_data.language,
            timezone=user_data.timezone,
            consent_marketing=user_data.consent_marketing,
            consent_data_processing=user_data.consent_data_processing,
            consent_location=user_data.consent_location
        )

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        logger.info(f"Utilisateur créé: {user.email}")
        return user

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authentifier un utilisateur"""
        user = self.db.query(User).filter(User.email == email).first()
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    async def login_user(self, login_data: UserLogin) -> Dict[str, Any]:
        """Connexion utilisateur"""
        user = await self.authenticate_user(login_data.email, login_data.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou mot de passe incorrect"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Compte utilisateur désactivé"
            )

        # Mettre à jour la dernière connexion
        user.last_login_at = datetime.utcnow()
        self.db.commit()

        # Créer les tokens
        access_token = create_access_token({"sub": str(user.id), "email": user.email})
        refresh_token = create_refresh_token({"sub": str(user.id)})

        # Enregistrer le refresh token
        refresh_token_hash = hash_refresh_token(refresh_token)
        expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
        db_refresh_token = RefreshToken(
            user_id=user.id,
            token_hash=refresh_token_hash,
            device_id=login_data.device_id,
            expires_at=expires_at
        )
        self.db.add(db_refresh_token)

        # Enregistrer le device si fourni
        if login_data.device_id:
            await self.register_device(user.id, DeviceRegistration(
                device_id=login_data.device_id,
                device_type="unknown",  # À déterminer côté client
                device_name=login_data.device_name or "Unknown Device",
                push_token=login_data.push_token
            ))

        self.db.commit()

        # Récupérer les familles de l'utilisateur
        family_ids = self.db.query(FamilyMember.family_id).filter(
            FamilyMember.user_id == user.id,
            FamilyMember.is_active == True
        ).all()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": user,
            "family_ids": [str(family_id[0]) for family_id in family_ids]
        }

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Rafraîchir le token d'accès"""
        try:
            payload = verify_token(refresh_token, "refresh")
            user_id = payload.get("sub")
            
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token de rafraîchissement invalide"
                )

            # Vérifier le token en base
            token_hash = hash_refresh_token(refresh_token)
            db_token = self.db.query(RefreshToken).filter(
                RefreshToken.token_hash == token_hash,
                RefreshToken.is_revoked == False,
                RefreshToken.expires_at > datetime.utcnow()
            ).first()

            if not db_token:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token de rafraîchissement invalide ou expiré"
                )

            # Récupérer l'utilisateur
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Utilisateur non trouvé ou inactif"
                )

            # Créer un nouveau token d'accès
            access_token = create_access_token({"sub": str(user.id), "email": user.email})

            return {
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            }

        except Exception as e:
            logger.error(f"Erreur lors du rafraîchissement du token: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token de rafraîchissement invalide"
            )

    async def logout_user(self, refresh_token: str) -> bool:
        """Déconnexion utilisateur"""
        try:
            token_hash = hash_refresh_token(refresh_token)
            db_token = self.db.query(RefreshToken).filter(
                RefreshToken.token_hash == token_hash
            ).first()

            if db_token:
                db_token.is_revoked = True
                self.db.commit()
                return True
            return False

        except Exception as e:
            logger.error(f"Erreur lors de la déconnexion: {e}")
            return False

    async def register_device(self, user_id: str, device_data: DeviceRegistration) -> Device:
        """Enregistrer un device"""
        # Vérifier si le device existe déjà
        existing_device = self.db.query(Device).filter(
            Device.user_id == user_id,
            Device.device_id == device_data.device_id
        ).first()

        if existing_device:
            # Mettre à jour le device existant
            existing_device.push_token = device_data.push_token
            existing_device.device_name = device_data.device_name
            existing_device.os_version = device_data.os_version
            existing_device.app_version = device_data.app_version
            existing_device.last_seen_at = datetime.utcnow()
            existing_device.is_active = True
            self.db.commit()
            return existing_device

        # Créer un nouveau device
        device = Device(
            user_id=user_id,
            device_id=device_data.device_id,
            device_type=device_data.device_type,
            device_name=device_data.device_name,
            push_token=device_data.push_token,
            os_version=device_data.os_version,
            app_version=device_data.app_version
        )

        self.db.add(device)
        self.db.commit()
        self.db.refresh(device)

        logger.info(f"Device enregistré: {device.device_id} pour utilisateur {user_id}")
        return device

    async def revoke_all_refresh_tokens(self, user_id: str) -> bool:
        """Révoquer tous les refresh tokens d'un utilisateur"""
        try:
            self.db.query(RefreshToken).filter(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked == False
            ).update({"is_revoked": True})
            
            self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la révocation des tokens: {e}")
            return False

    async def get_user_from_token(self, token: str) -> Optional[User]:
        """Récupérer l'utilisateur à partir du token"""
        try:
            payload = verify_token(token, "access")
            user_id = payload.get("sub")
            
            if not user_id:
                return None

            user = self.db.query(User).filter(User.id == user_id).first()
            return user if user and user.is_active else None

        except Exception as e:
            logger.error(f"Erreur lors de la récupération de l'utilisateur: {e}")
            return None
