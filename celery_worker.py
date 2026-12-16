import os


def create_celery_app():
    try:
        from celery import Celery
    except ImportError as error:
        raise RuntimeError("Celery is not installed; install celery and Redis dependencies first") from error

    broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    celery = Celery("phishsentinel", broker=broker_url, backend=os.getenv("CELERY_RESULT_BACKEND", broker_url))
    celery.conf.update(task_serializer="json", result_serializer="json", accept_content=["json"])

    @celery.task(name="phishsentinel.process_bot_domain")
    def process_bot_domain_task(domain):
        from app import create_app
        from app.api.routes import decision_engine
        from app.layers.layer4_bot.certstream_listener import process_domain

        app = create_app()
        with app.app_context():
            return process_domain(domain, scan=decision_engine.scan)

    celery.process_bot_domain_task = process_bot_domain_task
    return celery


try:
    celery_app = create_celery_app()
except RuntimeError:
    celery_app = None