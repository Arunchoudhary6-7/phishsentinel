import asyncio

from PIL import Image, ImageDraw

from app.layers.layer2_cnn.phash_filter import match_phash
from app.layers.layer2_cnn.visual_similarity import analyse, embedding_match


def _png_bytes(color, text):
    from io import BytesIO

    image = Image.new("RGB", (320, 180), color)
    ImageDraw.Draw(image).text((20, 20), text, fill="white")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_phash_matches_near_identical_reference():
    trusted = _png_bytes("#123b59", "Trusted login")
    result = match_phash(trusted, {"Trusted": {"phash": trusted}})

    assert result["matched_platform"] == "Trusted"
    assert result["cnn_score"] == 95.0
    assert result["stage"] == "phash"


def test_phash_does_not_match_distant_reference():
    result = match_phash(_png_bytes("#ffffff", "Other"), {"Trusted": {"phash": _png_bytes("#123b59", "Trusted login")}})

    assert result["matched_platform"] is None
    assert result["cnn_score"] == 0.0


def test_visual_analysis_returns_unavailable_when_capture_fails(monkeypatch):
    async def no_screenshot(_url, **_kwargs):
        return None

    monkeypatch.setattr("app.layers.layer2_cnn.visual_similarity.capture_screenshot", no_screenshot)
    result = asyncio.run(analyse("https://example.test", {}))

    assert result == {"cnn_score": 0.0, "matched_platform": None, "stage": "unavailable"}


def test_embedding_match_scores_visual_clone():
    result = embedding_match([1.0, 0.0], {"PayPal": {"embedding": [0.99, 0.01]}})

    assert result["matched_platform"] == "PayPal"
    assert result["cnn_score"] > 98
    assert result["stage"] == "cnn"


def test_embedding_match_scores_non_clone_as_low_similarity():
    result = embedding_match([1.0, 0.0], {"Other": {"embedding": [0.0, 1.0]}})

    assert result["matched_platform"] is None
    assert result["cnn_score"] == 30.0