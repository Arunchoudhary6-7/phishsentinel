import asyncio


def create_resweep_scheduler(job, *, interval_minutes=60):
    """Create, but do not start, the optional APScheduler resweep service."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
    except ImportError as error:
        raise RuntimeError("APScheduler is not installed; install scheduler dependencies first") from error

    scheduler = BackgroundScheduler()
    scheduler.add_job(job, "interval", minutes=interval_minutes, id="bot_resweep", replace_existing=True)
    return scheduler


def create_certspotter_job(api_url, handler):
    async def poll():
        from app.layers.layer4_bot.certstream_listener import poll_certspotter

        payload = await poll_certspotter(api_url)
        result = handler(payload)
        if asyncio.iscoroutine(result):
            await result
        return result

    def job():
        return asyncio.run(poll())

    return job


def create_certspotter_processing_job(api_url, *, scan=None, domain_age_days=None, brands=None):
    """Create a fallback job that promotes Certspotter domains through Layer 4."""
    from app.layers.layer4_bot.certstream_listener import process_certspotter_payload

    return create_certspotter_job(
        api_url,
        lambda payload: process_certspotter_payload(
            payload,
            scan=scan,
            domain_age_days=domain_age_days,
            brands=brands,
        ),
    )
