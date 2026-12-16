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