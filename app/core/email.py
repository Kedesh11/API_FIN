from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Configuration email
mail_config = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM or settings.MAIL_USERNAME,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_TLS=settings.MAIL_TLS,
    MAIL_SSL=settings.MAIL_SSL,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

# Instance FastMail
fastmail = FastMail(mail_config)


class EmailService:
    """Service d'envoi d'emails"""
    
    @staticmethod
    async def send_family_invitation(
        to_email: str, 
        family_name: str, 
        inviter_name: str, 
        invite_token: str
    ):
        """Envoyer une invitation famille"""
        try:
            base_url = getattr(settings, "APP_BASE_URL", "") or ""
            invite_url = f"{base_url.rstrip('/')}/invite/{invite_token}" if base_url else f"/invite/{invite_token}"
            message = MessageSchema(
                subject=f"Invitation à rejoindre la famille {family_name}",
                recipients=[to_email],
                body=f"""
                <h2>Invitation Familiale</h2>
                <p>Bonjour,</p>
                <p>{inviter_name} vous invite à rejoindre la famille <strong>{family_name}</strong> sur l'application de Gestion Financière.</p>
                
                <p>Pour accepter cette invitation, cliquez sur le lien ci-dessous :</p>
                <p><a href="{invite_url}" style="background-color: #4CAF50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Accepter l'invitation</a></p>
                
                <p>Cette invitation expire dans 7 jours.</p>
                
                <p>Cordialement,<br>L'équipe Gestion Financière</p>
                """,
                subtype="html"
            )
            
            await fastmail.send_message(message)
            logger.info(f"Email d'invitation envoyé à {to_email}")
            
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi de l'email d'invitation: {e}")
            raise

    @staticmethod
    async def send_password_reset(to_email: str, reset_token: str):
        """Envoyer un email de réinitialisation de mot de passe"""
        try:
            base_url = getattr(settings, "APP_BASE_URL", "") or ""
            reset_url = f"{base_url.rstrip('/')}/reset-password/{reset_token}" if base_url else f"/reset-password/{reset_token}"
            message = MessageSchema(
                subject="Réinitialisation de votre mot de passe",
                recipients=[to_email],
                body=f"""
                <h2>Réinitialisation de mot de passe</h2>
                <p>Bonjour,</p>
                <p>Vous avez demandé la réinitialisation de votre mot de passe.</p>
                
                <p>Pour créer un nouveau mot de passe, cliquez sur le lien ci-dessous :</p>
                <p><a href="{reset_url}" style="background-color: #2196F3; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Réinitialiser le mot de passe</a></p>
                
                <p>Ce lien expire dans 1 heure.</p>
                <p>Si vous n'avez pas demandé cette réinitialisation, ignorez cet email.</p>
                
                <p>Cordialement,<br>L'équipe Gestion Financière</p>
                """,
                subtype="html"
            )
            
            await fastmail.send_message(message)
            logger.info(f"Email de réinitialisation envoyé à {to_email}")
            
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi de l'email de réinitialisation: {e}")
            raise

    @staticmethod
    async def send_welcome_email(to_email: str, user_name: str):
        """Envoyer un email de bienvenue"""
        try:
            message = MessageSchema(
                subject="Bienvenue sur Gestion Financière",
                recipients=[to_email],
                body=f"""
                <h2>Bienvenue {user_name} !</h2>
                <p>Félicitations, votre compte a été créé avec succès.</p>
                
                <p>Vous pouvez maintenant :</p>
                <ul>
                    <li>Créer vos enveloppes budgétaires</li>
                    <li>Suivre vos dépenses et revenus</li>
                    <li>Planifier vos investissements</li>
                    <li>Partager votre budget en famille</li>
                </ul>
                
                <p>Commencez dès maintenant en vous connectant à votre compte.</p>
                
                <p>Cordialement,<br>L'équipe Gestion Financière</p>
                """,
                subtype="html"
            )
            
            await fastmail.send_message(message)
            logger.info(f"Email de bienvenue envoyé à {to_email}")
            
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi de l'email de bienvenue: {e}")
            raise

    @staticmethod
    async def send_transaction_alert(
        to_email: str, 
        user_name: str, 
        transaction_description: str, 
        amount: float, 
        envelope_name: str
    ):
        """Envoyer une alerte de transaction importante"""
        try:
            message = MessageSchema(
                subject="Alerte Transaction Importante",
                recipients=[to_email],
                body=f"""
                <h2>Alerte Transaction</h2>
                <p>Bonjour {user_name},</p>
                <p>Une transaction importante a été détectée :</p>
                
                <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <p><strong>Description :</strong> {transaction_description}</p>
                    <p><strong>Montant :</strong> {amount:,.0f} FCFA</p>
                    <p><strong>Enveloppe :</strong> {envelope_name}</p>
                </div>
                
                <p>Connectez-vous à votre compte pour plus de détails.</p>
                
                <p>Cordialement,<br>L'équipe Gestion Financière</p>
                """,
                subtype="html"
            )
            
            await fastmail.send_message(message)
            logger.info(f"Alerte transaction envoyée à {to_email}")
            
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi de l'alerte transaction: {e}")
            raise
