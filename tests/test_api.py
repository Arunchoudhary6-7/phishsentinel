from app import create_app
from app.api import routes


class ApiConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    L1_MODEL_PATH = None
    L2_REFERENCE_PATH = None
    RATELIMIT_DEFAULT = "60 per minute"
    RATELIMIT_STORAGE_URI = "memory://"


class IntegrationClassifier:
    feature_names = ("url_length",)
    model = None

    def predict(self, _features):
        return {"ml_score": 50.0, "ml_probability": 0.5}


def integration_features(_url):
    return {"url_length": 20}


def test_api_rejects_missing_payload_values():
    client = create_app(ApiConfig).test_client()

    assert client.post("/features", json={}).status_code == 400
    assert client.post("/scan", json={}).status_code == 400
    assert client.post("/bot/score", json={}).status_code == 400
    assert client.post("/bot/event", json={}).status_code == 400
    assert client.post("/visual/analyze", json={}).status_code == 400
    assert client.post("/visual/screenshot", json={}).status_code == 400
    assert client.post("/cache/clear", json={}).status_code == 400


def test_api_reports_runtime_and_unavailable_optional_layers():
    client = create_app(ApiConfig).test_client()

    runtime = client.get("/runtime")
    assert runtime.status_code == 200
    assert runtime.get_json()["layer1_model_available"] is False

    visual = client.post("/visual/analyze", json={"url": "https://example.test"})
    assert visual.status_code == 503
    assert visual.get_json()["error"] == "VISUAL_MODEL_UNAVAILABLE"

    scan = client.post("/scan", json={"url": "https://example.test"})
    assert scan.status_code == 503
    assert scan.get_json()["error"] == "MODEL_UNAVAILABLE"


def test_api_scan_fuses_layers_and_returns_cached_result(monkeypatch):
    client = create_app(ApiConfig).test_client()
    monkeypatch.setattr(routes.decision_engine, "classifier", IntegrationClassifier())
    monkeypatch.setattr(routes.decision_engine, "feature_loader", integration_features)
    monkeypatch.setattr(
        routes.decision_engine,
        "visual_analyser",
        lambda _url: {"stage": "cnn", "cnn_score": 80.0, "matched_platform": "Example"},
    )

    first = client.post("/scan", json={"url": "https://integration.test"})
    assert first.status_code == 200
    first_body = first.get_json()
    assert first_body["verdict"] == "SUSPICIOUS"
    assert first_body["recommended_action"] == "ALERT"
    assert first_body["final_score"] == 49.0
    assert first_body["layer_scores"] == {"ml_score": 50.0, "cnn_score": 80.0, "db_score": 0.0}
    assert first_body["visual_analysis"]["matched_platform"] == "Example"
    assert first_body["cached"] is False

    second = client.post("/scan", json={"url": "https://integration.test"})
    assert second.status_code == 200
    second_body = second.get_json()
    assert second_body["cached"] is True
    assert second_body["processing_path"] == ["cache_hit"]
    for field in ("recommended_action", "shap_values", "visual_analysis", "features", "layer_scores"):
        assert second_body[field] == first_body[field]
    assert first_body["features"] == {"url_length": 20}


def test_api_bot_score_and_recent_activity_contracts():
    client = create_app(ApiConfig).test_client()

    score = client.post("/bot/score", json={"domain": "g00gle-verify.tk", "domain_age_days": 1})
    assert score.status_code == 200
    assert score.get_json()["flagged"] is True

    recent = client.get("/bot/recent")
    assert recent.status_code == 200
    assert recent.get_json() == []


def test_default_rate_limit_returns_429_when_exceeded():
    class LimitedConfig(ApiConfig):
        RATELIMIT_DEFAULT = "2 per minute"

    client = create_app(LimitedConfig).test_client()

    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 429
