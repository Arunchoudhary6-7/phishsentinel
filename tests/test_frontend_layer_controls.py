from pathlib import Path

from app import create_app
from app.layers.layer3_db import cache


def test_visual_and_cache_controls_are_available():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    assert "force_visual:true" in (Path(__file__).parents[1] / "dashboard" / "static" / "js" / "dashboard.js").read_text(encoding="utf-8")
    assert "Run visual layer" not in page
    assert "clear-cache-button" in page

    with app.app_context():
        cache.set_cached("https://example.test", {"verdict": "SAFE", "final_score": 1, "layer_scores": {}})
    response = client.post("/cache/clear", json={"url": "https://example.test"})
    assert response.get_json() == {"cleared": True}