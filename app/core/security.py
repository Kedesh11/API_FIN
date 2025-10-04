from datetime import datetime, timedelta
from typing import Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.core.config import settings
import secrets
import hashlib
import base64


# Configuration du hachage des mots de passe
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Créer un token d'accès JWT"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict):
    """Créer un token de rafraîchissement JWT"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(token: str, token_type: str = "access") -> dict:
    """Vérifier et décoder un token JWT"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != token_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Type de token invalide"
            )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide"
        )


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifier un mot de passe"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hacher un mot de passe"""
    return pwd_context.hash(password)


def generate_password_reset_token(email: str) -> str:
    """Générer un token de réinitialisation de mot de passe"""
    delta = timedelta(hours=1)  # Token valide 1 heure
    now = datetime.utcnow()
    expires = now + delta
    exp = expires.timestamp()
    encoded_jwt = jwt.encode(
        {"exp": exp, "nbf": now, "sub": email, "type": "password_reset"},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    return encoded_jwt


def verify_password_reset_token(token: str) -> Optional[str]:
    """Vérifier un token de réinitialisation de mot de passe"""
    try:
        decoded_token = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if decoded_token.get("type") != "password_reset":
            return None
        return decoded_token.get("sub")
    except JWTError:
        return None


def generate_invite_token(family_id: str, email: str) -> str:
    """Générer un token d'invitation famille"""
    delta = timedelta(days=7)  # Token valide 7 jours
    now = datetime.utcnow()
    expires = now + delta
    exp = expires.timestamp()
    encoded_jwt = jwt.encode(
        {"exp": exp, "nbf": now, "family_id": family_id, "email": email, "type": "invite"},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    return encoded_jwt


def verify_invite_token(token: str) -> Optional[dict]:
    """Vérifier un token d'invitation famille"""
    try:
        decoded_token = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if decoded_token.get("type") != "invite":
            return None
        return {
            "family_id": decoded_token.get("family_id"),
            "email": decoded_token.get("email")
        }
    except JWTError:
        return None


def hash_refresh_token(token: str) -> str:
    """Hacher un token de rafraîchissement pour le stockage"""
    return hashlib.sha256(token.encode()).hexdigest()


def generate_api_key() -> str:
    """Générer une clé API"""
    return secrets.token_urlsafe(32)


def encrypt_sensitive_data(data: str) -> str:
    """Chiffrer des données sensibles"""
    from cryptography.fernet import Fernet
    # Préférer une clé Fernet fournie; sinon dériver depuis ENCRYPTION_KEY
    raw_key = getattr(settings, "FERNET_KEY", None)
    if raw_key:
        key = raw_key.encode() if isinstance(raw_key, str) else raw_key
    else:
        if not settings.ENCRYPTION_KEY:
            raise ValueError("Clé de chiffrement non configurée")
        # Dériver une clé Fernet valide: base64 url-safe de 32 octets
        sha = hashlib.sha256(settings.ENCRYPTION_KEY.encode()).digest()
        key = base64.urlsafe_b64encode(sha)
    f = Fernet(key)
    return f.encrypt(data.encode()).decode()


def decrypt_sensitive_data(encrypted_data: str) -> str:
    """Déchiffrer des données sensibles"""
    from cryptography.fernet import Fernet
    raw_key = getattr(settings, "FERNET_KEY", None)
    if raw_key:
        key = raw_key.encode() if isinstance(raw_key, str) else raw_key
    else:
        if not settings.ENCRYPTION_KEY:
            raise ValueError("Clé de chiffrement non configurée")
        sha = hashlib.sha256(settings.ENCRYPTION_KEY.encode()).digest()
        key = base64.urlsafe_b64encode(sha)
    f = Fernet(key)
    return f.decrypt(encrypted_data.encode()).decode()
