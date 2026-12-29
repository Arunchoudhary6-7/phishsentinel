import asyncio

from app import create_app
from app.engine.decision_engine import DecisionEngine
from app.layers.layer3_db import repository


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CACHE_TTL_SECONDS = 86400


class FakeClassifier:
    def __init__(self, score):
        self.score = score
        self.feature_names = ("url_length",)
        self.model = None

    def predict(self, _features):
        return {"ml_score": self.score, "ml_probability": self.score / 100}


def feature_loader(_url):
    return {"url_length": 20}


def test_confirmed_entry_short_circuits_model():
    app = create_app(TestConfig)
    with app.app_context():
        repository.report("https://confirmed.test", tier="CONFIRMED")
        result = DecisionEngine(FakeClassifier(1), feature_loader=feature_loader).scan("https://confirmed.test")

        assert result["verdict"] == "PHISHING"
        assert result["recommended_action"] == "BLOCK"
        assert result["final_score"] == 100.0
        assert result["processing_path"] == ["cache_miss", "db_override"]


def test_high_confidence_l1_skips_visual_layer_and_caches():
    app = create_app(TestConfig)
    with app.app_context():
        engine = DecisionEngine(FakeClassifier(99), visual_analyser=lambda _url: {"cnn_score": 40}, feature_loader=feature_loader)
        first = engine.scan("https://high-confidence.test")
        second = engine.scan("https://high-confidence.test")

        assert first["verdict"] == "PHISHING"
        assert first["recommended_action"] == "BLOCK"
        assert "L1_confidence_gate" in first["processing_path"]
        assert second["cached"] is True
        assert second["processing_path"] == ["cache_hit"]


def test_ambiguous_l1_uses_weighted_visual_fusion():
    app = create_app(TestConfig)
    with app.app_context():
        engine = DecisionEngine(FakeClassifier(50), visual_analyser=lambda _url: {"cnn_score": 80}, feature_loader=feature_loader)
        result = engine.scan("https://ambiguous.test")

        assert result["final_score"] == 49.0
        assert result["verdict"] == "SUSPICIOUS"
        assert result["layer_scores"]["cnn_score"] == 80.0
        assert result["visual_analysis"]["stage"] == "cnn"


def test_force_visual_runs_layer_two_for_high_confidence_l1():
    app = create_app(TestConfig)
    with app.app_context():
        engine = DecisionEngine(FakeClassifier(99), visual_analyser=lambda _url: {"cnn_score": 20}, feature_loader=feature_loader)
        result = engine.scan("https://forced-visual.test", force_visual=True)
        assert "L2_visual_forced" in result["processing_path"]
        assert result["layer_scores"]["cnn_score"] == 20.0


def test_unavailable_visual_layer_does_not_downgrade_l1_score():
    app = create_app(TestConfig)
    with app.app_context():
        engine = DecisionEngine(
            FakeClassifier(99),
            visual_analyser=lambda _url: {"stage": "unavailable", "cnn_score": 0.0},
            feature_loader=feature_loader,
        )
        result = engine.scan("https://unavailable-visual.test", force_visual=True)

        assert result["final_score"] == 99.0
        assert result["verdict"] == "PHISHING"
        assert result["visual_analysis"]["stage"] == "unavailable"
        assert "L2_unavailable_fallback" in result["processing_path"]


def test_scan_endpoint_reports_missing_production_model():
    app = create_app(TestConfig)
    response = app.test_client().post("/scan", json={"url": "https://example.test"})

    assert response.status_code == 503
    assert response.get_json()["error"] == "MODEL_UNAVAILABLE"


def test_legacy_cache_is_rescanned_to_restore_missing_metadata():
    from app import db
    from app.layers.layer3_db import cache

    app = create_app(TestConfig)
    with app.app_context():
        entry = cache.set_cached("https://legacy.test", {"verdict": "SAFE", "final_score": 1})
        entry.layer_scores = '{"ml_score":1}'
        db.session.commit()
        result = DecisionEngine(FakeClassifier(99), feature_loader=feature_loader).scan("https://legacy.test")
        assert result["cached"] is False
        assert result["recommended_action"] == "BLOCK"
        assert result["features"] == {"url_length": 20}


def test_forced_visual_does_not_reuse_confidence_gated_cache():
    app = create_app(TestConfig)
    with app.app_context():
        calls = []
        engine = DecisionEngine(
            FakeClassifier(99), feature_loader=feature_loader,
            visual_analyser=lambda url: calls.append(url) or {"stage": "cnn", "cnn_score": 80},
        )
        engine.scan("https://forced-cache.test")
        fresh = engine.scan("https://forced-cache.test", force_visual=True)
        hit = engine.scan("https://forced-cache.test", force_visual=True)
        assert len(calls) == 1
        assert fresh["cached"] is False
        assert hit["cached"] is True
        assert hit["visual_analysis"] == fresh["visual_analysis"]
        assert hit["features"] == fresh["features"]


def test_configured_thresholds_and_confidence_gates_are_used_and_invalidate_cache():
    app = create_app(TestConfig)
    with app.app_context():
        engine = DecisionEngine(FakeClassifier(75), feature_loader=feature_loader)
        first = engine.scan("https://policy.test")
        assert first["verdict"] == "PHISHING"
        app.config.update(SAFE_THRESHOLD=20, PHISHING_THRESHOLD=80)
        fresh = engine.scan("https://policy.test")
        assert fresh["cached"] is False
        assert fresh["verdict"] == "SUSPICIOUS"
        assert engine.scan("https://policy.test")["cached"] is True
        assert engine.verdict_for(20) == "SAFE"
        assert engine.verdict_for(20.01) == "SUSPICIOUS"
        assert engine.verdict_for(80) == "PHISHING"
        app.config.update(L1_HIGH_CONFIDENCE=0.7)
        gated = engine.scan("https://gate-policy.test")
        assert "L1_confidence_gate" in gated["processing_path"]


def test_invalid_threshold_configuration_is_rejected():
    import pytest

    app = create_app(TestConfig)
    with app.app_context():
        app.config.update(SAFE_THRESHOLD=80, PHISHING_THRESHOLD=20)
        with pytest.raises(ValueError, match="SAFE_THRESHOLD"):
            DecisionEngine.verdict_for(50)
