import pickle

from app import create_app
from app.layers.layer2_cnn.visual_similarity import build_visual_analyser, load_references


def test_reference_loader_and_visual_analyser_factory(tmp_path, monkeypatch):
    path = tmp_path / "references.pkl"
    references = {"Trusted": {"phash": "ffd", "embedding": [1.0, 0.0]}}
    with path.open("wb") as handle:
        pickle.dump(references, handle)

    assert load_references(path) == references

    async def screenshot(_url):
        return None

    monkeypatch.setattr("app.layers.layer2_cnn.visual_similarity.capture_screenshot", screenshot)
    result = build_visual_analyser(path)("https://example.test")
    assert result["stage"] == "unavailable"


def test_app_factory_keeps_visual_layer_unavailable_without_reference_artifact():
    class TestConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False

    app = create_app(TestConfig)
    assert app.test_client().get("/health").status_code == 200