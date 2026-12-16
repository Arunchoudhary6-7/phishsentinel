from app import create_app
from app.layers.layer4_bot.certstream_listener import domains_from_certstream_event, process_certstream_event, process_domain


def test_certstream_event_extracts_normalized_domains():
    event = {"data": {"leaf_cert": {"all_domains": ["*.PayPa1-Secure.xyz", "example.org"]}}}
    assert domains_from_certstream_event(event) == ["paypa1-secure.xyz", "example.org"]


def test_flagged_domain_is_promoted_only_after_phishing_scan():
    app = create_app(type("Config", (), {"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "SQLALCHEMY_TRACK_MODIFICATIONS": False}))
    with app.app_context():
        phishing = process_domain(
            "paypa1-login-verify-account.xyz",
            scan=lambda _url: {"verdict": "PHISHING", "final_score": 96},
            domain_age_days=2,
            brands=["paypal"],
        )
        safe = process_domain(
            "paypa1-login-verify-account.xyz",
            scan=lambda _url: {"verdict": "SAFE", "final_score": 5},
            domain_age_days=2,
            brands=["paypal"],
        )
        assert phishing["promoted"] is True
        assert safe["promoted"] is False


def test_bot_process_endpoint():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    response = app.test_client().post("/bot/process", json={"domain": "g00gle-verify.tk"})
    assert response.status_code == 503


def test_certstream_event_processing_and_recent_endpoint():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    event = {"data": {"leaf_cert": {"all_domains": ["paypa1-login-verify-account.xyz"]}}}
    with app.app_context():
        results = process_certstream_event(event, scan=lambda _url: {"verdict": "PHISHING", "final_score": 96}, domain_age_days=2, brands=["paypal"])
        assert results[0]["promoted"] is True
    response = app.test_client().get("/bot/recent")
    assert response.status_code == 200
    assert response.get_json()[0]["promoted"] is True