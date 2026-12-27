from datetime import datetime, timedelta, timezone

from app import create_app, db
from app.layers.layer3_db import cache, repository


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CACHE_TTL_SECONDS = 86400


def test_repository_tiers_and_override():
    app = create_app(TestConfig)
    with app.app_context():
        entry = repository.report("https://example.test/login")
        assert entry.domain == "example.test"
        assert repository.get_db_score(entry.url) == 20.0
        assert not repository.hard_override_check(entry.url)

        repository.report(entry.url, tier="CONFIRMED", source="admin")
        assert repository.get_db_score(entry.url) == 100.0
        assert repository.hard_override_check(entry.url)
        assert repository.lookup(entry.url).report_count == 2


def test_cache_round_trip_and_expiry():
    app = create_app(TestConfig)
    with app.app_context():
        result = {
            "verdict": "SUSPICIOUS",
            "final_score": 42.5,
            "layer_scores": {"ml_score": 40.0},
        }
        cache.set_cached("https://example.test", result, ttl=60)
        cached = cache.get_cached("https://example.test")
        assert cached["layer_scores"] == result["layer_scores"]

        entry = cache.ScanCache.query.one()
        entry.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        db.session.commit()
        assert cache.get_cached("https://example.test") is None


def test_redis_cache_front_is_optional_and_backed_by_sqlite(monkeypatch):
    app = create_app(TestConfig)

    class FakeRedis:
        def __init__(self):
            self.values = {}

        def get(self, key):
            return self.values.get(key)

        def setex(self, key, _ttl, value):
            self.values[key] = value

        def delete(self, key):
            return 1 if self.values.pop(key, None) is not None else 0

    fake_redis = FakeRedis()
    monkeypatch.setattr(cache, "_redis_client", lambda: fake_redis)

    with app.app_context():
        result = {
            "verdict": "SAFE",
            "final_score": 4.0,
            "layer_scores": {"ml_score": 4.0},
            "recommended_action": "ALLOW",
            "features": {"url_length": 21},
            "visual_analysis": {"stage": "cnn", "cnn_score": 3},
            "shap_values": [{"feature": "url_length", "contribution": 0.1}],
        }
        cache.set_cached("https://redis.example", result, ttl=60)
        assert fake_redis.values

        # Prove a Redis hit can serve the result without the SQLite row.
        db.session.query(cache.ScanCache).delete()
        db.session.commit()
        cached = cache.get_cached("https://redis.example")
        assert cached["verdict"] == "SAFE"
        assert cached["layer_scores"] == result["layer_scores"]
        for field in ("recommended_action", "features", "visual_analysis", "shap_values"):
            assert cached[field] == result[field]

        assert cache.clear_cached("https://redis.example") is True
        assert fake_redis.values == {}


def test_report_stats_and_history_endpoints():
    app = create_app(TestConfig)
    client = app.test_client()

    with app.app_context():
        cache.set_cached("https://reported.test", {"verdict": "PHISHING", "final_score": 95, "layer_scores": {}})
    response = client.post("/report", headers={"X-Device-ID": "device-1"}, json={"url": "https://reported.test"})
    assert response.status_code == 201
    assert response.get_json() == {"status": "reported", "tier": "COMMUNITY", "promoted_to_confirmed": False}

    stats = client.get("/stats")
    assert stats.get_json()["community"] == 1
    assert stats.get_json()["total"] == 1

    history = client.get("/history")
    assert history.get_json()[0]["url"] == "https://reported.test"


def test_reports_require_phishing_scan_and_distinct_devices_for_confirmation():
    app = create_app(TestConfig)
    client = app.test_client()

    missing_scan = client.post("/report", headers={"X-Device-ID": "device-1"}, json={"url": "https://unknown.test"})
    assert missing_scan.status_code == 409

    with app.app_context():
        cache.set_cached("https://safe.test", {"verdict": "SAFE", "final_score": 2, "layer_scores": {}})
    safe_report = client.post("/report", headers={"X-Device-ID": "device-1"}, json={"url": "https://safe.test"})
    assert safe_report.status_code == 422

    with app.app_context():
        cache.set_cached("https://consensus.test", {"verdict": "PHISHING", "final_score": 90, "layer_scores": {}})
    duplicate = client.post("/report", headers={"X-Device-ID": "device-1"}, json={"url": "https://consensus.test"})
    assert duplicate.status_code == 201
    assert client.post("/report", headers={"X-Device-ID": "device-1"}, json={"url": "https://consensus.test"}).status_code == 200
    assert client.post("/report", headers={"X-Device-ID": "device-2"}, json={"url": "https://consensus.test"}).get_json()["promoted_to_confirmed"] is False
    promoted = client.post("/report", headers={"X-Device-ID": "device-3"}, json={"url": "https://consensus.test"})
    assert promoted.get_json()["promoted_to_confirmed"] is True
    with app.app_context():
        assert repository.hard_override_check("https://consensus.test")
