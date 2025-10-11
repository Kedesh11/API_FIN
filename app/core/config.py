from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    # Base
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    API_VERSION: str = "v1"
    
    # Paramètres par défaut
    DEFAULT_CURRENCY: str = "XOF"
    DEFAULT_TIMEZONE: str = "Africa/Libreville"
    DEFAULT_LANGUAGE: str = "fr"
    
    # Database
    DATABASE_URL: str
    DATABASE_TEST_URL: Optional[str] = None
    
    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # OAuth
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    APPLE_CLIENT_ID: Optional[str] = None
    FACEBOOK_CLIENT_ID: Optional[str] = None
    FACEBOOK_CLIENT_SECRET: Optional[str] = None
    
    # AWS S3
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "eu-west-1"
    S3_BUCKET: str = "gestion-financiere-documents"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # ML
    ML_MODEL_PATH: str = "./models"
    ML_TRAINING_DATA_PATH: str = "./data/training"
    MLFLOW_TRACKING_URI: str = "http://localhost:5000"
    
    # External APIs
    PLAID_CLIENT_ID: Optional[str] = None
    PLAID_SECRET: Optional[str] = None
    PLAID_ENV: str = "sandbox"
    ALPHA_VANTAGE_API_KEY: Optional[str] = None
    OPEN_BANKING_API_KEY: Optional[str] = None
    
    # OpenAI Configuration
    OPENAI_API_KEY: Optional[str] = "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"
    OPENAI_MODEL_TRANSACTION: str = "gpt-4-turbo-preview"
    OPENAI_MODEL_INVESTMENT: str = "gpt-4"
    OPENAI_MODEL_ANOMALY: str = "gpt-4-turbo-preview"
    OPENAI_MODEL_CHAT: str = "gpt-5"
    OPENAI_MAX_TOKENS: int = 4000
    OPENAI_TEMPERATURE: float = 0.3
    # Optional Fernet key for encryption (preferred if provided)
    FERNET_KEY: Optional[str] = None
    
    # Email & Notifications
    MAIL_USERNAME: Optional[str] = None
    MAIL_PASSWORD: Optional[str] = None
    MAIL_FROM: Optional[str] = None
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_FROM_NAME: str = "Gestion Financière"
    MAIL_TLS: bool = True
    MAIL_SSL: bool = False
    # Application base URL for building links in emails, etc.
    APP_BASE_URL: Optional[str] = None
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    # Trusted hosts for production
    ALLOWED_HOSTS: List[str] = ["*"]
    
    # Monitoring
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_PORT: int = 8000
    
    # Security
    ENCRYPTION_KEY: Optional[str] = None
    KMS_KEY_ID: Optional[str] = None
    
    # WebSocket
    WEBSOCKET_HEARTBEAT_INTERVAL: int = 30
    
    class Config:
        env_file = ".env.local"
        case_sensitive = True


settings = Settings()
