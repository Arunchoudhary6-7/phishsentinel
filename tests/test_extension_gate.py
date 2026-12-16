from pathlib import Path


def test_extension_has_navigation_review_gate():
    root = Path(__file__).parents[1] / "extension"
    manifest = (root / "manifest.json").read_text(encoding="utf-8")
    background = (root / "background.js").read_text(encoding="utf-8")
    assert "webNavigation" in manifest
    assert "onBeforeNavigate" in background
    assert "warning.html" in background
    assert "127.0.0.1:5000" in background
    assert "127.0.0.1:5001" in background
    assert "lastError" in background
    assert (root / "warning.html").exists()
    warning = (root / "warning.js").read_text(encoding="utf-8")
    assert "visit-anyway" in warning
    assert "result.verdict === 'SAFE'" in warning
    assert "renderError" in warning
    assert "lastError" in warning
    assert "force_visual: true" in background