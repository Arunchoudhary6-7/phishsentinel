import hashlib
import json
from datetime import datetime, timedelta, timezone

from flask import current_app

from app import db
from app.layers.layer3_db.models import ScanCache


_REDIS_CLIENT_EXTENSION = "phishsentinel.redis_scan_cache"


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def url_hash(url):
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()


def _redis_key(url):
    prefix = current_app.config.get("REDIS_CACHE_PREFIX", "phishsentinel:scan-cache:")
    return f"{prefix}v2:{url_hash(url)}"


def _redis_client():
    """Return a configured Redis client, or ``None`` when Redis is unavailable.

    Redis is deliberately an optional acceleration layer. Any import or
    connection failure falls back to SQLite so scans remain available during
    local development and Redis outages.
    """
    redis_url = current_app.config.get("REDIS_URL")
    if not redis_url:
        return None

    cached = current_app.extensions.get(_REDIS_CLIENT_EXTENSION)
    if cached is False:
        return None
    if cached is not None:
        return cached

    try:
        import redis

        client = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=current_app.config.get("REDIS_SOCKET_TIMEOUT", 0.2),
            socket_timeout=current_app.config.get("REDIS_SOCKET_TIMEOUT", 0.2),
        )
        client.ping()
    except Exception:
        current_app.extensions[_REDIS_CLIENT_EXTENSION] = False
        return None

    current_app.extensions[_REDIS_CLIENT_EXTENSION] = client
    return client


def _redis_get(url):
    client = _redis_client()
    if client is None:
        return None
    try:
        payload = client.get(_redis_key(url))
        if payload is None:
            return None
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8")
        return json.loads(payload)
    except Exception:
        return None


def _redis_set(url, result, *, cached_at, expires_at, ttl):
    client = _redis_client()
    if client is None:
        return
    payload = {
        **result,
        "url": url.strip(),
        "verdict": result["verdict"],
        "final_score": result["final_score"],
        "layer_scores": result.get("layer_scores", {}),
        "cached_at": cached_at.isoformat(),
        "expires_at": expires_at.isoformat(),
    }
    try:
        client.setex(_redis_key(url), max(1, int(ttl)), json.dumps(payload, default=str))
    except Exception:
        # SQLite remains the durable fallback if Redis becomes unavailable.
        return


def _redis_delete(url):
    client = _redis_client()
    if client is None:
        return False
    try:
        return bool(client.delete(_redis_key(url)))
    except Exception:
        return False


def get_cached(url):
    redis_result = _redis_get(url)
    if redis_result is not None:
        return redis_result

    entry = db.session.get(ScanCache, url_hash(url))
    if entry is None:
        return None

    if entry.expires_at <= utcnow():
        db.session.delete(entry)
        db.session.commit()
        return None

    stored = json.loads(entry.layer_scores) if entry.layer_scores else {}
    # Versioned envelope uses the existing text column: no destructive schema
    # migration is needed, and historical layer-score-only rows still load.
    metadata = stored.get("result", {}) if stored.get("cache_version") == 2 else {}
    scores = metadata.get("layer_scores", {}) if metadata else stored
    result = {
        **metadata,
        "url": entry.url,
        "verdict": entry.verdict,
        "final_score": entry.final_score,
        "layer_scores": scores,
        "cached_at": entry.cached_at,
        "expires_at": entry.expires_at,
    }
    ttl = max(1, int((entry.expires_at - utcnow()).total_seconds()))
    _redis_set(entry.url, result, cached_at=entry.cached_at, expires_at=entry.expires_at, ttl=ttl)
    return result


def set_cached(url, result, ttl=None):
    ttl = current_app.config.get("CACHE_TTL_SECONDS", 24 * 60 * 60) if ttl is None else ttl
    now = utcnow()
    entry = db.session.get(ScanCache, url_hash(url))
    if entry is None:
        entry = ScanCache(url_hash=url_hash(url), url=url.strip())
        db.session.add(entry)

    entry.verdict = result["verdict"]
    entry.final_score = result["final_score"]
    entry.layer_scores = json.dumps({"cache_version": 2, "result": result}, default=str)
    entry.cached_at = now
    entry.expires_at = now + timedelta(seconds=ttl)
    db.session.commit()
    _redis_set(url, result, cached_at=now, expires_at=entry.expires_at, ttl=ttl)
    return entry


def purge_expired():
    deleted = ScanCache.query.filter(ScanCache.expires_at <= utcnow()).delete()
    db.session.commit()
    return deleted


def clear_cached(url):
    redis_deleted = _redis_delete(url)
    entry = db.session.get(ScanCache, url_hash(url))
    if entry is None:
        return redis_deleted
    db.session.delete(entry)
    db.session.commit()
    return True
