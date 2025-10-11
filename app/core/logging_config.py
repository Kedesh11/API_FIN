"""
Configuration avancée du logging pour l'application
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Any, Dict

from app.core.config import settings


# Créer le dossier de logs s'il n'existe pas
LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(exist_ok=True)

# Nom du fichier de log avec date
LOG_FILE = LOGS_DIR / f"api_{datetime.now().strftime('%Y%m%d')}.log"
ERROR_LOG_FILE = LOGS_DIR / f"api_errors_{datetime.now().strftime('%Y%m%d')}.log"


class ColoredFormatter(logging.Formatter):
    """Formateur de logs avec couleurs pour la console"""
    
    # Codes couleurs ANSI
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Vert
        'WARNING': '\033[33m',    # Jaune
        'ERROR': '\033[31m',      # Rouge
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """Formater le message avec couleurs"""
        log_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']
        
        # Format de base
        formatter = logging.Formatter(
            f'{log_color}%(asctime)s | %(levelname)-8s{reset} | '
            f'%(name)-30s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        return formatter.format(record)


class RequestIdFilter(logging.Filter):
    """Filtre pour ajouter un ID de requête aux logs"""
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Ajouter request_id au record"""
        if not hasattr(record, 'request_id'):
            record.request_id = 'N/A'
        return True


def setup_logging() -> None:
    """Configurer le système de logging"""
    
    # Configuration de base
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    
    # Handler console avec couleurs
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(ColoredFormatter())
    console_handler.addFilter(RequestIdFilter())
    
    # Handler fichier (tous les logs)
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)-30s | %(request_id)-12s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    file_handler.addFilter(RequestIdFilter())
    
    # Handler fichier (erreurs uniquement)
    error_handler = logging.FileHandler(ERROR_LOG_FILE, encoding='utf-8')
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(file_formatter)
    error_handler.addFilter(RequestIdFilter())
    
    # Configuration du logger racine
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers = []  # Clear existing handlers
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(error_handler)
    
    # Configuration des loggers spécifiques
    
    # Logger FastAPI
    fastapi_logger = logging.getLogger("fastapi")
    fastapi_logger.setLevel(log_level)
    
    # Logger Uvicorn
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.setLevel(log_level)
    
    uvicorn_access = logging.getLogger("uvicorn.access")
    uvicorn_access.setLevel(logging.INFO)
    
    # Logger SQLAlchemy (moins verbeux par défaut)
    sqlalchemy_logger = logging.getLogger("sqlalchemy.engine")
    if settings.DEBUG:
        sqlalchemy_logger.setLevel(logging.INFO)
    else:
        sqlalchemy_logger.setLevel(logging.WARNING)
    
    # Logger application
    app_logger = logging.getLogger("app")
    app_logger.setLevel(log_level)
    
    # Log de démarrage
    root_logger.info("=" * 80)
    root_logger.info("Système de logging initialisé")
    root_logger.info(f"Niveau de log: {settings.LOG_LEVEL}")
    root_logger.info(f"Mode debug: {settings.DEBUG}")
    root_logger.info(f"Fichier de log: {LOG_FILE}")
    root_logger.info(f"Fichier d'erreurs: {ERROR_LOG_FILE}")
    root_logger.info("=" * 80)


def get_logger(name: str) -> logging.Logger:
    """Obtenir un logger configuré"""
    return logging.getLogger(name)


# Configuration pour uvicorn
def get_uvicorn_log_config() -> Dict[str, Any]:
    """Configuration de logging pour uvicorn"""
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S"
            },
            "access": {
                "format": "%(asctime)s | ACCESS    | %(client_addr)s - \"%(request_line)s\" %(status_code)s",
                "datefmt": "%Y-%m-%d %H:%M:%S"
            }
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr"
            },
            "access": {
                "formatter": "access",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout"
            },
            "file": {
                "formatter": "default",
                "class": "logging.FileHandler",
                "filename": str(LOG_FILE),
                "encoding": "utf-8"
            },
            "error_file": {
                "formatter": "default",
                "class": "logging.FileHandler",
                "filename": str(ERROR_LOG_FILE),
                "encoding": "utf-8",
                "level": "ERROR"
            }
        },
        "loggers": {
            "uvicorn": {
                "handlers": ["default", "file", "error_file"],
                "level": settings.LOG_LEVEL.upper(),
                "propagate": False
            },
            "uvicorn.error": {
                "handlers": ["default", "file", "error_file"],
                "level": "ERROR",
                "propagate": False
            },
            "uvicorn.access": {
                "handlers": ["access", "file"],
                "level": "INFO",
                "propagate": False
            },
            "fastapi": {
                "handlers": ["default", "file", "error_file"],
                "level": settings.LOG_LEVEL.upper(),
                "propagate": False
            },
            "sqlalchemy.engine": {
                "handlers": ["default", "file"],
                "level": "INFO" if settings.DEBUG else "WARNING",
                "propagate": False
            },
            "app": {
                "handlers": ["default", "file", "error_file"],
                "level": settings.LOG_LEVEL.upper(),
                "propagate": False
            }
        }
    }

