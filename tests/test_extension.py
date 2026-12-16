import json
from pathlib import Path


def test_extension_manifest_and_scripts_exist():
    root = Path(__file__).parents[1] / "extension"
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3
    assert manifest["background"]["service_worker"] == "background.js"
    assert (root / "background.js").exists()
    assert (root / "popup" / "popup.html").exists()
    assert "recommended_action" in (root / "background.js").read_text(encoding="utf-8")
    assert "/report" in (root / "popup" / "popup.js").read_text(encoding="utf-8")
