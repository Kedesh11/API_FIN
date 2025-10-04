#!/usr/bin/env python3
"""
Script de démarrage pour le worker Celery
Usage: celery -A celery_worker worker --loglevel=info
"""

from app.core.celery_app import celery_app

if __name__ == "__main__":
    celery_app.start()
