from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.dependencies import get_current_user, get_family_member, get_family_admin
from app.schemas.family import (
    FamilyCreate, FamilyUpdate, FamilyResponse, 
    FamilyInvitationCreate, FamilyInvitationResponse, FamilyInvitationAccept,
    FamilyMemberResponse
)
from app.models.family import Family, FamilyMember, FamilyInvitation, FamilyRole
from app.models.user import User
from app.core.security import generate_invite_token, verify_invite_token
from app.core.email import EmailService
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/families", tags=["families"])


@router.post("/", response_model=FamilyResponse)
async def create_family(
    family_data: FamilyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Créer une nouvelle famille/compte partagé"""
    try:
        # Créer la famille
        family = Family(
            name=family_data.name,
            description=family_data.description,
            owner_id=current_user.id,
            currency=family_data.currency,
            timezone=family_data.timezone,
            approval_required_amount=family_data.approval_required_amount
        )
        
        db.add(family)
        db.commit()
        db.refresh(family)
        
        # Ajouter le créateur comme membre avec le rôle owner
        family_member = FamilyMember(
            family_id=family.id,
            user_id=current_user.id,
            role=FamilyRole.OWNER,
            can_manage_envelopes=True,
            can_manage_transactions=True,
            can_manage_investments=True,
            can_invite_members=True,
            can_approve_transactions=True
        )
        
        db.add(family_member)
        db.commit()
        
        logger.info(f"Famille créée: {family.name} par {current_user.email}")
        
        return FamilyResponse(
            id=str(family.id),
            name=family.name,
            description=family.description,
            owner_id=str(family.owner_id),
            currency=family.currency,
            timezone=family.timezone,
            approval_required_amount=family.approval_required_amount,
            created_at=family.created_at,
            updated_at=family.updated_at,
            is_active=family.is_active
        )
    
    except Exception as e:
        logger.error(f"Erreur lors de la création de la famille: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la création de la famille"
        )


@router.get("/{family_id}", response_model=FamilyResponse)
async def get_family(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer une famille"""
    # Vérifier que l'utilisateur est membre de la famille
    family_member = get_family_member(family_id, current_user, db)
    
    family = db.query(Family).filter(Family.id == family_id).first()
    if not family:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Famille non trouvée"
        )
    
    return FamilyResponse(
        id=str(family.id),
        name=family.name,
        description=family.description,
        owner_id=str(family.owner_id),
        currency=family.currency,
        timezone=family.timezone,
        approval_required_amount=family.approval_required_amount,
        created_at=family.created_at,
        updated_at=family.updated_at,
        is_active=family.is_active
    )


@router.patch("/{family_id}", response_model=FamilyResponse)
async def update_family(
    family_id: str,
    family_update: FamilyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mettre à jour une famille"""
    # Vérifier que l'utilisateur est admin de la famille
    get_family_admin(family_id, current_user, db)
    
    family = db.query(Family).filter(Family.id == family_id).first()
    if not family:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Famille non trouvée"
        )
    
    try:
        # Mettre à jour les champs fournis
        update_data = family_update.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(family, field):
                setattr(family, field, value)
        
        db.commit()
        db.refresh(family)
        
        logger.info(f"Famille mise à jour: {family.name}")
        
        return FamilyResponse(
            id=str(family.id),
            name=family.name,
            description=family.description,
            owner_id=str(family.owner_id),
            currency=family.currency,
            timezone=family.timezone,
            approval_required_amount=family.approval_required_amount,
            created_at=family.created_at,
            updated_at=family.updated_at,
            is_active=family.is_active
        )
    
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour de la famille: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour de la famille"
        )


@router.delete("/{family_id}")
async def delete_family(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Supprimer une famille"""
    # Vérifier que l'utilisateur est le propriétaire
    family = db.query(Family).filter(Family.id == family_id).first()
    if not family:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Famille non trouvée"
        )
    
    if family.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seul le propriétaire peut supprimer la famille"
        )
    
    try:
        family.is_active = False
        db.commit()
        
        logger.info(f"Famille supprimée: {family.name}")
        
        return {"message": "Famille supprimée avec succès"}
    
    except Exception as e:
        logger.error(f"Erreur lors de la suppression de la famille: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la suppression de la famille"
        )


@router.post("/{family_id}/invite")
async def invite_to_family(
    family_id: str,
    invitation_data: FamilyInvitationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Inviter un utilisateur à rejoindre la famille"""
    # Vérifier que l'utilisateur peut inviter des membres
    family_member = get_family_member(family_id, current_user, db)
    
    if not family_member.can_invite_members:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'avez pas la permission d'inviter des membres"
        )
    
    try:
        # Vérifier que l'email n'est pas déjà membre
        existing_member = db.query(User).filter(User.email == invitation_data.email).first()
        if existing_member:
            existing_family_member = db.query(FamilyMember).filter(
                FamilyMember.family_id == family_id,
                FamilyMember.user_id == existing_member.id,
                FamilyMember.is_active == True
            ).first()
            
            if existing_family_member:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cet utilisateur est déjà membre de la famille"
                )
        
        # Créer l'invitation
        invite_token = generate_invite_token(family_id, invitation_data.email)
        expires_at = datetime.utcnow() + timedelta(days=7)
        
        invitation = FamilyInvitation(
            family_id=family_id,
            email=invitation_data.email,
            invited_by=current_user.id,
            role=invitation_data.role,
            invite_token=invite_token,
            expires_at=expires_at
        )
        
        db.add(invitation)
        db.commit()
        
        # Envoyer email d'invitation
        try:
            await EmailService.send_family_invitation(
                to_email=invitation_data.email,
                family_name=family.name,
                inviter_name=f"{current_user.first_name} {current_user.last_name}",
                invite_token=invite_token
            )
        except Exception as e:
            logger.warning(f"Impossible d'envoyer l'email d'invitation: {e}")
        
        logger.info(f"Invitation envoyée à {invitation_data.email} pour la famille {family_id}")
        
        return {
            "message": "Invitation envoyée avec succès",
            "invite_token": invite_token,  # Pour les tests, à supprimer en production
            "expires_at": expires_at
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de l'envoi de l'invitation: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'envoi de l'invitation"
        )


@router.post("/{family_id}/accept-invite")
async def accept_family_invitation(
    family_id: str,
    accept_data: FamilyInvitationAccept,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Accepter une invitation à rejoindre une famille"""
    try:
        # Vérifier le token d'invitation
        invite_data = verify_invite_token(accept_data.invite_token)
        if not invite_data or invite_data["family_id"] != family_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token d'invitation invalide"
            )
        
        # Vérifier que l'email correspond
        if invite_data["email"] != current_user.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cette invitation ne vous est pas destinée"
            )
        
        # Vérifier que l'invitation existe et est valide
        invitation = db.query(FamilyInvitation).filter(
            FamilyInvitation.invite_token == accept_data.invite_token,
            FamilyInvitation.status == "pending",
            FamilyInvitation.expires_at > datetime.utcnow()
        ).first()
        
        if not invitation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invitation invalide ou expirée"
            )
        
        # Vérifier que l'utilisateur n'est pas déjà membre
        existing_member = db.query(FamilyMember).filter(
            FamilyMember.family_id == family_id,
            FamilyMember.user_id == current_user.id,
            FamilyMember.is_active == True
        ).first()
        
        if existing_member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vous êtes déjà membre de cette famille"
            )
        
        # Ajouter l'utilisateur à la famille
        family_member = FamilyMember(
            family_id=family_id,
            user_id=current_user.id,
            role=invitation.role,
            invited_by=invitation.invited_by
        )
        
        db.add(family_member)
        
        # Marquer l'invitation comme acceptée
        invitation.status = "accepted"
        invitation.accepted_at = datetime.utcnow()
        invitation.accepted_by = current_user.id
        
        db.commit()
        
        logger.info(f"Invitation acceptée par {current_user.email} pour la famille {family_id}")
        
        return {"message": "Invitation acceptée avec succès"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de l'acceptation de l'invitation: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'acceptation de l'invitation"
        )


@router.get("/{family_id}/members", response_model=List[FamilyMemberResponse])
async def get_family_members(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les membres d'une famille"""
    # Vérifier que l'utilisateur est membre de la famille
    get_family_member(family_id, current_user, db)
    
    members = db.query(FamilyMember).filter(
        FamilyMember.family_id == family_id,
        FamilyMember.is_active == True
    ).all()
    
    # Enrichir avec les informations utilisateur
    member_responses = []
    for member in members:
        user = db.query(User).filter(User.id == member.user_id).first()
        member_responses.append(FamilyMemberResponse(
            id=str(member.id),
            family_id=str(member.family_id),
            user_id=str(member.user_id),
            role=member.role,
            can_manage_envelopes=member.can_manage_envelopes,
            can_manage_transactions=member.can_manage_transactions,
            can_manage_investments=member.can_manage_investments,
            can_invite_members=member.can_invite_members,
            can_approve_transactions=member.can_approve_transactions,
            joined_at=member.joined_at,
            invited_by=str(member.invited_by) if member.invited_by else None,
            is_active=member.is_active,
            user_email=user.email if user else None,
            user_first_name=user.first_name if user else None,
            user_last_name=user.last_name if user else None
        ))
    
    return member_responses


@router.get("/{family_id}/invitations", response_model=List[FamilyInvitationResponse])
async def get_family_invitations(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les invitations d'une famille"""
    # Vérifier que l'utilisateur peut gérer les invitations
    family_member = get_family_member(family_id, current_user, db)
    
    if not family_member.can_invite_members:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'avez pas la permission de voir les invitations"
        )
    
    invitations = db.query(FamilyInvitation).filter(
        FamilyInvitation.family_id == family_id
    ).all()
    
    return [
        FamilyInvitationResponse(
            id=str(inv.id),
            family_id=str(inv.family_id),
            email=inv.email,
            invited_by=str(inv.invited_by),
            role=inv.role,
            status=inv.status,
            created_at=inv.created_at,
            expires_at=inv.expires_at,
            accepted_at=inv.accepted_at
        )
        for inv in invitations
    ]


@router.patch("/{family_id}/members/{member_id}/restrictions")
async def update_member_restrictions(
    family_id: str,
    member_id: str,
    restrictions: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mettre à jour les restrictions d'accès d'un membre (admin uniquement)"""
    # Vérifier que l'utilisateur est admin de la famille
    get_family_admin(family_id, current_user, db)
    
    try:
        from app.services.permission_service import PermissionService
        permission_service = PermissionService(db)
        
        # Mettre à jour les restrictions
        success = permission_service.set_member_restrictions(
            family_id=family_id,
            user_id=member_id,
            restrictions=restrictions
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Membre non trouvé"
            )
        
        logger.info(f"Restrictions mises à jour pour {member_id} dans la famille {family_id}")
        
        return {
            "message": "Restrictions mises à jour avec succès",
            "restrictions": restrictions
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour des restrictions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la mise à jour des restrictions"
        )


@router.get("/{family_id}/members/{member_id}/restrictions")
async def get_member_restrictions(
    family_id: str,
    member_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Récupérer les restrictions d'accès d'un membre (admin uniquement)"""
    # Vérifier que l'utilisateur est admin de la famille
    get_family_admin(family_id, current_user, db)
    
    try:
        from app.services.permission_service import PermissionService
        permission_service = PermissionService(db)
        
        restrictions = permission_service.get_member_restrictions(
            family_id=family_id,
            user_id=member_id
        )
        
        return {
            "member_id": member_id,
            "restrictions": restrictions
        }
    
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des restrictions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la récupération des restrictions"
        )
