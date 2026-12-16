from app import create_app
from app.engine.decision_engine import DecisionEngine
from app.layers.layer3_db.trusted_domains import is_trusted_root_url


def test_trusted_root_matching_is_exact():
    assert is_trusted_root_url("https://www.youtube.com/")
    assert not is_trusted_root_url("https://www.youtube.com/watch?v=test")
    assert not is_trusted_root_url("https://youtube-login.example")


def test_engine_allows_trusted_root_before_ml():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    with app.app_context():
        result = DecisionEngine(classifier=None).scan("https://www.youtube.com/")
    assert result["verdict"] == "SAFE"
    assert result["recommended_action"] == "ALLOW"
    assert result["processing_path"][-1] == "trusted_domain_allowlist"


def test_trusted_root_replaces_stale_cached_false_positive():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    with app.app_context():
        from app.layers.layer3_db import cache

        cache.set_cached("https://www.youtube.com/", {"verdict": "PHISHING", "final_score": 100, "layer_scores": {}})
        result = DecisionEngine(classifier=None).scan("https://www.youtube.com/")
    assert result["verdict"] == "SAFE"
    assert result["processing_path"][-1] == "trusted_domain_allowlist"