from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.user import UserProfile, UserUpdate, DeviceRegistration
from app.schemas.auth import DeviceRegistration as AuthDeviceRegistration
from app.models.user import User, Device
from app.services.auth_service import AuthService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserProfile)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """Récupérer le profil de l'utilisateur actuel"""
    return UserProfile(
        id=str(current_user.id),
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        phone=current_user.phone,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        currency=current_user.currency,
        language=current_user.language,
        timezone=current_user.timezone,
        notification_preferences=current_user.notification_preferences,
        consent_marketing=current_user.consent_marketing,
        consent_data_processing=current_user.consent_data_processing,
        consent_location=current_user.consent_location,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
        last_login_at=current_user.last_login_at
    )


@router.patch("/me", response_model=UserProfile)
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mettre à jour le profil de l'utilisateur actuel"""
    try:
        # Mettre à jour les champs fournis
        update_data = user_update.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(current_user, field):
                setattr(current_user, field, value)
        
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"Profil utilisateur mis à jour: {current_user.email}")
        
        return UserProfile(
            id=str(current_user.id),
            email=current_user.email,
            first_name=current_user.first_name,
            last_name=current_user.last_name,
            phone=current_user.phone,
            is_active=current_user.is_active,
            is_verified=current_user.is_verified,
            currency=current_user.currency,
            language=current_user.language,
            timezone=current_user.timezone,
            notification_preferences=current_user.notification_preferences,
            consent_marketing=current_user.consent_marketing,
            consent_data_processing=current_user.consent_data_processing,
            consent_location=current_user.consent_location,
            created_at=current_user.created_at,
            updated_at=current_user.updated_at,
            last_login_at=current_user.last_login_at
        )
    
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour du profil: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour du profil"
        )


@router.post("/me/device")
async def register_user_device(
    device_data: DeviceRegistration,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Enregistrer un device pour l'utilisateur actuel"""
    try:
        auth_service = AuthService(db)
        
        # Convertir DeviceRegistration en AuthDeviceRegistration
        auth_device_data = AuthDeviceRegistration(
            device_id=device_data.device_id,
            device_type=device_data.device_type,
            device_name=device_data.device_name,
            push_token=device_data.push_token,
            os_version=device_data.os_version,
            app_version=device_data.app_version
        )
        
        device = await auth_service.register_device(current_user.id, auth_device_data)
        
        return {
            "message": "Device enregistré avec succès",
            "device": {
                "id": str(device.id),
                "device_id": device.device_id,
                "device_type": device.device_type,
                "device_name": device.device_name,
                "is_active": device.is_active,
                "last_seen_at": device.last_seen_at,
                "created_at": device.created_at
            }
        }
    
    except Exception as e:
        logger.error(f"Erreur lors de l'enregistrement du device: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'enregistrement du device"
        )


@router.get("/me/devices")
async def get_user_devices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les devices de l'utilisateur actuel"""
    try:
        devices = db.query(Device).filter(
            Device.user_id == current_user.id,
            Device.is_active == True
        ).all()
        
        return {
            "devices": [
                {
                    "id": str(device.id),
                    "device_id": device.device_id,
                    "device_type": device.device_type,
                    "device_name": device.device_name,
                    "is_active": device.is_active,
                    "last_seen_at": device.last_seen_at,
                    "created_at": device.created_at
                }
                for device in devices
            ]
        }
    
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des devices: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des devices"
        )


@router.delete("/me/devices/{device_id}")
async def delete_user_device(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Supprimer un device de l'utilisateur actuel"""
    try:
        device = db.query(Device).filter(
            Device.id == device_id,
            Device.user_id == current_user.id
        ).first()
        
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Device non trouvé"
            )
        
        device.is_active = False
        db.commit()
        
        logger.info(f"Device supprimé: {device.device_id}")
        
        return {"message": "Device supprimé avec succès"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la suppression du device: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la suppression du device"
        )
