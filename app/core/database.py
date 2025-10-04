from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Configuration de la base de données
if "sqlite" in settings.DATABASE_URL:
    # Utiliser StaticPool uniquement pour SQLite (surtout en mémoire/tests)
    engine = create_engine(
        settings.DATABASE_URL,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
        echo=settings.DEBUG,
    )
else:
    # Pour PostgreSQL et autres SGBD, utiliser le pool par défaut (QueuePool)
    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base pour les modèles SQLAlchemy
Base = declarative_base()

# Métadonnées pour les migrations
metadata = MetaData()


def get_db():
    """Dependency pour obtenir une session de base de données"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Créer toutes les tables"""
    Base.metadata.create_all(bind=engine)


def drop_tables():
    """Supprimer toutes les tables"""
    Base.metadata.drop_all(bind=engine)
