from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES, extract_features
from app import create_app


def test_extractor_returns_all_22_features():
    features = extract_features("https://google.com/google/account/login")

    assert tuple(features) == FEATURE_NAMES
    assert len(features) == 22
    assert features["has_https"] == 1
    assert features["has_login_form"] == 0
    assert features["brand_in_path"] == 1


def test_extractor_flags_suspicious_url_signals():
    features = extract_features(
        "http://paypa1-secure.xyz/login?redirect=https://paypal.com",
        domain_age_days=2,
        redirect_count=3,
        tranco_rank=0,
        page_features={
            "has_login_form": True,
            "has_iframe": True,
            "external_link_count": 12,
        },
    )

    assert features["has_https"] == 0
    assert features["suspicious_tld"] == 1
    assert features["hyphen_count"] == 1
    assert features["domain_age_days"] == 2
    assert features["brand_in_path"] == 1
    assert features["typosquatting_score"] > 0
    assert features["has_login_form"] == 1
    assert features["has_iframe"] == 1


def test_extractor_accepts_host_without_scheme_and_rejects_empty_url():
    assert extract_features("192.168.1.1/login")["has_ip_address"] == 1

    try:
        extract_features("  ")
    except ValueError as error:
        assert str(error) == "url must be a non-empty string"
    else:
        raise AssertionError("empty URLs must be rejected")


def test_slash_count_measures_path_only():
    assert extract_features("https://www.youtube.com/")["slash_count"] == 0
    assert extract_features("https://example.com/account/login")["slash_count"] == 1


def test_features_endpoint_exposes_extractor_output():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    response = create_app(TestConfig).test_client().post(
        "/features", json={"url": "https://google.com"}
    )

    assert response.status_code == 200
    assert response.get_json()["feature_count"] == 22