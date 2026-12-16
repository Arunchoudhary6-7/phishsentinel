import hashlib
import json
from datetime import datetime, timedelta, timezone

from flask import current_app

from app import db
from app.layers.layer3_db.models import ScanCache


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def url_hash(url):
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()


def get_cached(url):
    entry = db.session.get(ScanCache, url_hash(url))
    if entry is None:
        return None

    if entry.expires_at <= utcnow():
        db.session.delete(entry)
        db.session.commit()
        return None

    return {
        "url": entry.url,
        "verdict": entry.verdict,
        "final_score": entry.final_score,
        "layer_scores": json.loads(entry.layer_scores) if entry.layer_scores else {},
        "cached_at": entry.cached_at,
        "expires_at": entry.expires_at,
    }


def set_cached(url, result, ttl=None):
    ttl = current_app.config.get("CACHE_TTL_SECONDS", 24 * 60 * 60) if ttl is None else ttl
    now = utcnow()
    entry = db.session.get(ScanCache, url_hash(url))
    if entry is None:
        entry = ScanCache(url_hash=url_hash(url), url=url.strip())
        db.session.add(entry)

    entry.verdict = result["verdict"]
    entry.final_score = result["final_score"]
    entry.layer_scores = json.dumps(result.get("layer_scores", {}))
    entry.cached_at = now
    entry.expires_at = now + timedelta(seconds=ttl)
    db.session.commit()
    return entry


def purge_expired():
    deleted = ScanCache.query.filter(ScanCache.expires_at <= utcnow()).delete()
    db.session.commit()
    return deleted


def clear_cached(url):
    entry = db.session.get(ScanCache, url_hash(url))
    if entry is None:
        return False
    db.session.delete(entry)
    db.session.commit()
    return True