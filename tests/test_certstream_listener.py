from app import create_app
from app.layers.layer4_bot.certstream_listener import (
    domains_from_certspotter_payload,
    domains_from_certstream_event,
    process_certspotter_payload,
    process_certstream_event,
    process_domain,
)
import aiohttp


def test_certstream_event_extracts_normalized_domains():
    event = {"data": {"leaf_cert": {"all_domains": ["*.PayPa1-Secure.xyz", "example.org"]}}}
    assert domains_from_certstream_event(event) == ["paypa1-secure.xyz", "example.org"]


def test_certspotter_payload_extracts_normalized_domains():
    payload = [
        {"id": "certificate-1", "dns_names": ["*.PayPa1-Secure.xyz", "example.org"]},
        {"id": "certificate-2", "dns_names": ["example.org", "g00gle-login.tk"]},
    ]
    assert domains_from_certspotter_payload(payload) == [
        "paypa1-secure.xyz",
        "example.org",
        "g00gle-login.tk",
    ]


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


def test_certspotter_payload_uses_the_same_promotion_boundary():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    payload = [{"dns_names": ["paypa1-login-verify-account.xyz"]}]
    with app.app_context():
        results = process_certspotter_payload(
            payload,
            scan=lambda _url: {"verdict": "PHISHING", "final_score": 96},
            domain_age_days=2,
            brands=["paypal"],
        )
    assert results[0]["promoted"] is True


def test_certstream_consumer_uses_certspotter_after_reconnects_exhausted(monkeypatch):
    class FailingWebSocket:
        async def __aenter__(self):
            raise aiohttp.ClientError("CertStream unavailable")

        async def __aexit__(self, *_args):
            return False

    class FailingSession:
        def ws_connect(self, _url, heartbeat):
            assert heartbeat == 30
            return FailingWebSocket()

    async def fake_poll(_url, *, session=None):
        assert isinstance(session, FailingSession)
        return [{"dns_names": ["g00gle-login.tk"]}]

    monkeypatch.setattr("app.layers.layer4_bot.certstream_listener.poll_certspotter", fake_poll)
    received = []

    import asyncio

    from app.layers.layer4_bot.certstream_listener import consume_certstream

    events_seen = asyncio.run(
        consume_certstream(
            "wss://certstream.test",
            lambda event: received.append(("certstream", event)),
            session=FailingSession(),
            max_reconnects=0,
            fallback_url="https://certspotter.test",
            fallback_handler=lambda payload: received.append(("fallback", payload)),
        )
    )

    assert events_seen == 0
    assert received == [("fallback", [{"dns_names": ["g00gle-login.tk"]}])]
