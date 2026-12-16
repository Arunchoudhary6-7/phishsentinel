import asyncio
from datetime import datetime, timezone


def _as_datetime(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def domain_age_from_creation_date(creation_date, now=None):
    created = _as_datetime(creation_date)
    if created is None:
        return 0
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return max(0, (current - created).days)


def _query_creation_date(domain):
    try:
        import whoisit

        result = whoisit.query(domain)
        if isinstance(result, dict):
            return result.get("creation_date") or result.get("created")
        return getattr(result, "creation_date", None) or getattr(result, "created", None)
    except Exception:
        return None


async def get_domain_age_days(domain, *, lookup=None, now=None):
    """Return WHOIS domain age without blocking the event loop.

    ``lookup`` is injectable for tests and can return a date or a WHOIS object.
    """
    lookup = lookup or _query_creation_date
    try:
        result = lookup(domain)
        result = await result if asyncio.iscoroutine(result) else result
        if isinstance(result, dict):
            result = result.get("creation_date") or result.get("created")
        elif not isinstance(result, (datetime, str)):
            result = getattr(result, "creation_date", None) or getattr(result, "created", None)
        if isinstance(result, (list, tuple)):
            result = result[0] if result else None
        return domain_age_from_creation_date(result, now=now)
    except Exception:
        return 0