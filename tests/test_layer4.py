from app import create_app
from app.layers.layer4_bot.brand_detector import detect_brand_lookalike
from app.layers.layer4_bot.indicator_scorer import score_domain


def test_brand_detector_catches_lookalike():
    match = detect_brand_lookalike("paypa1-secure.xyz", brands=["paypal"])
    assert match["brand"] == "paypal"
    assert match["distance"] <= 2


def test_indicator_scorer_flags_multi_signal_domain():
    result = score_domain("paypa1-login-verify-account.xyz", domain_age_days=2, brands=["paypal"])
    assert result["flagged"] is True
    assert result["score"] >= 60
    assert {item["name"] for item in result["indicators"]} >= {"brand_lookalike", "new_domain", "suspicious_tld"}


def test_bot_score_endpoint():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    response = create_app(TestConfig).test_client().post(
        "/bot/score", json={"domain": "g00gle-verify.tk", "domain_age_days": 1}
    )
    assert response.status_code == 200
    assert response.get_json()["flagged"] is True