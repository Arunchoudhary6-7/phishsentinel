import os

import pytest

from app.layers.layer4_bot.scheduler import create_certspotter_job, create_certspotter_processing_job, create_resweep_scheduler


def test_scheduler_factory_is_explicit_when_dependency_missing():
    try:
        from apscheduler.schedulers.background import BackgroundScheduler

        scheduler = create_resweep_scheduler(lambda: None)
    except RuntimeError as error:
        assert "APScheduler is not installed" in str(error)
    else:
        assert isinstance(scheduler, BackgroundScheduler)
        assert scheduler.get_job("bot_resweep") is not None
        scheduler.shutdown(wait=False) if scheduler.running else None


def test_certspotter_job_passes_payload_to_handler(monkeypatch):
    async def fake_poll(_url):
        return {"certificates": []}

    monkeypatch.setattr("app.layers.layer4_bot.certstream_listener.poll_certspotter", fake_poll)
    received = []
    job = create_certspotter_job("https://certspotter.test", received.append)
    job()
    assert received == [{"certificates": []}]


def test_certspotter_processing_job_uses_layer4_handler(monkeypatch):
    async def fake_poll(_url):
        return [{"dns_names": ["example.org"]}]

    monkeypatch.setattr("app.layers.layer4_bot.certstream_listener.poll_certspotter", fake_poll)
    received = []
    monkeypatch.setattr(
        "app.layers.layer4_bot.certstream_listener.process_certspotter_payload",
        lambda payload, **kwargs: received.append((payload, kwargs)) or ["processed"],
    )
    result = create_certspotter_processing_job("https://certspotter.test", scan="scan")()
    assert result == ["processed"]
    assert received[0][0] == [{"dns_names": ["example.org"]}]
    assert received[0][1]["scan"] == "scan"


def test_celery_factory_is_explicit_when_dependency_missing():
    from celery_worker import create_celery_app

    if os.getenv("CELERY_BROKER_URL"):
        pytest.skip("external Celery broker configured")
    try:
        celery_app = create_celery_app()
    except RuntimeError as error:
        assert "Celery is not installed" in str(error)
    else:
        assert celery_app.main == "phishsentinel"
        assert "phishsentinel.process_bot_domain" in celery_app.tasks
