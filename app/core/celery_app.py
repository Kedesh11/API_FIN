from celery import Celery
from app.core.config import settings

# Configuration Celery
celery_app = Celery(
    "gestion_financiere",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.transaction_tasks",
        "app.tasks.ml_tasks", 
        "app.tasks.investment_tasks",
        "app.tasks.notification_tasks"
    ]
)

# Configuration Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    result_expires=3600,  # 1 heure
    task_acks_late=True,
    worker_disable_rate_limits=False,
    task_routes={
        "app.tasks.ml_tasks.*": {"queue": "ml"},
        "app.tasks.investment_tasks.*": {"queue": "investment"},
        "app.tasks.transaction_tasks.*": {"queue": "transactions"},
        "app.tasks.notification_tasks.*": {"queue": "notifications"},
    },
    task_default_queue="default",
    task_default_exchange="default",
    task_default_exchange_type="direct",
    task_default_routing_key="default",
)

# Configuration des queues
celery_app.conf.task_routes.update({
    "app.tasks.ml_tasks.*": {"queue": "ml"},
    "app.tasks.investment_tasks.*": {"queue": "investment"}, 
    "app.tasks.transaction_tasks.*": {"queue": "transactions"},
    "app.tasks.notification_tasks.*": {"queue": "notifications"},
})

# Configuration des retry
celery_app.conf.task_annotations = {
    "*": {
        "rate_limit": "10/s",
        "max_retries": 3,
        "default_retry_delay": 60,
    },
    "app.tasks.ml_tasks.*": {
        "rate_limit": "2/s",
        "max_retries": 2,
        "default_retry_delay": 300,
    }
}

if __name__ == "__main__":
    celery_app.start()
