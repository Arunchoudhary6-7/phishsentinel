from app import create_app


def test_visual_screenshot_endpoint_returns_capture(monkeypatch):
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    async def fake_capture(_url):
        return b"png-bytes"

    monkeypatch.setattr("app.api.routes.capture_screenshot", fake_capture)
    response = create_app(TestConfig).test_client().post("/visual/screenshot", json={"url": "https://example.test"})
    assert response.status_code == 200
    assert response.get_json()["image"].startswith("data:image/png;base64,")