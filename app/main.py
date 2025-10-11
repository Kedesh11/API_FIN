from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import time
import uuid

from app.core.config import settings
from app.core.database import create_tables
from app.core.logging_config import setup_logging, get_logger
from app.api.v1 import auth, users, families, ai, envelopes, transactions, accounts
from app.schemas.common import ErrorResponse

# Configuration du logging avancé
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestionnaire de cycle de vie de l'application"""
    # Startup
    logger.info("Démarrage de l'application...")
    
    # Créer les tables si elles n'existent pas
    try:
        create_tables()
        logger.info("Tables de base de données créées/vérifiées")
    except Exception as e:
        logger.error(f"Erreur lors de la création des tables: {e}")
    
    yield
    
    # Shutdown
    logger.info("Arrêt de l'application...")


# Création de l'application FastAPI
app = FastAPI(
    title="API Gestion Financière & Investissement",
    description="API backend pour l'application mobile de gestion financière avec IA et investissement",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)

# Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware pour les hôtes de confiance
if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )


# Middleware de logging avancé des requêtes
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware pour logger les requêtes avec détails avancés"""
    # Générer un ID unique pour la requête
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    start_time = time.time()
    
    # Récupérer les informations de la requête
    client_host = request.client.host if request.client else 'unknown'
    client_port = request.client.port if request.client else 'unknown'
    user_agent = request.headers.get('user-agent', 'unknown')
    
    # Log détaillé de la requête entrante
    logger.info(
        f"📥 REQUÊTE ENTRANTE",
        extra={
            'request_id': request_id,
            'method': request.method,
            'path': request.url.path,
            'query': str(request.query_params) if request.query_params else None,
            'client': f"{client_host}:{client_port}",
            'user_agent': user_agent[:100]  # Limiter la longueur
        }
    )
    
    try:
        # Traitement de la requête
        response = await call_next(request)
        
        # Calcul du temps de traitement
        process_time = time.time() - start_time
        
        # Déterminer le niveau de log selon le status code
        if response.status_code >= 500:
            log_level = logging.ERROR
            emoji = "💥"
        elif response.status_code >= 400:
            log_level = logging.WARNING
            emoji = "⚠️"
        elif response.status_code >= 300:
            log_level = logging.INFO
            emoji = "🔄"
        else:
            log_level = logging.INFO
            emoji = "✅"
        
        # Log de la réponse
        logger.log(
            log_level,
            f"{emoji} RÉPONSE | Status: {response.status_code} | "
            f"Temps: {process_time:.3f}s | ID: {request_id[:8]}"
        )
        
        # Ajouter des headers de diagnostic
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.3f}"
        
        return response
        
    except Exception as e:
        # Log de l'exception
        process_time = time.time() - start_time
        logger.error(
            f"💥 EXCEPTION | {type(e).__name__}: {str(e)} | "
            f"Path: {request.url.path} | Temps: {process_time:.3f}s | "
            f"ID: {request_id[:8]}",
            exc_info=True,
            extra={'request_id': request_id}
        )
        raise


# Gestionnaire d'erreurs global amélioré
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Gestionnaire d'erreurs global avec logging détaillé"""
    request_id = getattr(request.state, 'request_id', 'N/A')
    
    # Log détaillé de l'erreur
    logger.error(
        f"💥 ERREUR NON GÉRÉE | "
        f"Type: {type(exc).__name__} | "
        f"Message: {str(exc)} | "
        f"Path: {request.url.path} | "
        f"Method: {request.method} | "
        f"Request ID: {request_id[:8] if request_id != 'N/A' else 'N/A'}",
        exc_info=True,
        extra={
            'request_id': request_id,
            'path': request.url.path,
            'method': request.method,
            'client': request.client.host if request.client else 'unknown',
            'error_type': type(exc).__name__
        }
    )
    
    # Préparer les détails d'erreur
    error_details = None
    if settings.DEBUG:
        import traceback
        error_details = {
            "path": request.url.path,
            "method": request.method,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "request_id": request_id,
            "traceback": traceback.format_exc().split('\n')[-10:]  # Dernières 10 lignes
        }
    
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            code="INTERNAL_SERVER_ERROR",
            message="Une erreur interne s'est produite",
            details=error_details
        ).dict(),
        headers={"X-Request-ID": request_id} if request_id != 'N/A' else {}
    )


# Routes de santé
@app.get("/health")
async def health_check():
    """Vérification de santé de l'API"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0",
        "environment": "development" if settings.DEBUG else "production"
    }


# Inclusion des routers
app.include_router(auth.router, prefix=f"/api/{settings.API_VERSION}")
app.include_router(users.router, prefix=f"/api/{settings.API_VERSION}")
app.include_router(families.router, prefix=f"/api/{settings.API_VERSION}")
app.include_router(envelopes.router, prefix=f"/api/{settings.API_VERSION}")
app.include_router(transactions.router, prefix=f"/api/{settings.API_VERSION}")
app.include_router(accounts.router, prefix=f"/api/{settings.API_VERSION}")
app.include_router(ai.router, prefix=f"/api/{settings.API_VERSION}")


# Route racine
@app.get("/")
async def root():
    """Route racine de l'API"""
    return {
        "message": "API Gestion Financière & Investissement",
        "version": "1.0.0",
        "docs": "/docs" if settings.DEBUG else "Documentation non disponible en production",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
