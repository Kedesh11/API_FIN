from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import time

from app.core.config import settings
from app.core.database import create_tables
from app.api.v1 import auth, users, families, ai
from app.schemas.common import ErrorResponse

# Configuration du logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)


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


# Middleware de logging des requêtes
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware pour logger les requêtes"""
    start_time = time.time()
    
    # Log de la requête
    logger.info(
        f"Requête: {request.method} {request.url.path} - "
        f"Client: {request.client.host if request.client else 'unknown'}"
    )
    
    # Traitement de la requête
    response = await call_next(request)
    
    # Calcul du temps de traitement
    process_time = time.time() - start_time
    
    # Log de la réponse
    logger.info(
        f"Réponse: {response.status_code} - "
        f"Temps: {process_time:.3f}s"
    )
    
    # Ajouter le temps de traitement dans les headers
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


# Gestionnaire d'erreurs global
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Gestionnaire d'erreurs global"""
    logger.error(f"Erreur non gérée: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            code="INTERNAL_SERVER_ERROR",
            message="Une erreur interne s'est produite",
            details={"path": request.url.path} if settings.DEBUG else None
        ).dict()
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
