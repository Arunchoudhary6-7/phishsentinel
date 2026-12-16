import csv

from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES
from training.audit_overfitting import audit_overfitting


def test_overfitting_audit_rejects_misaligned_files(tmp_path):
    prepared = tmp_path / "prepared.csv"
    raw = tmp_path / "raw.csv"
    with prepared.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*FEATURE_NAMES, "label"])
        writer.writeheader()
        writer.writerow({**{name: 0 for name in FEATURE_NAMES}, "label": 0})
    raw.write_text("Domain\nexample.com\nexample.org\n", encoding="utf-8")
    try:
        audit_overfitting(prepared, raw)
    except ValueError as error:
        assert "different row counts" in str(error)
    else:
        raise AssertionError("misaligned datasets must be rejected")