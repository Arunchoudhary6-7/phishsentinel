import csv
from pathlib import Path

from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES, extract_features


def _label_to_phishing(value):
    label = str(value).strip().lower()
    if label in {"1", "legitimate", "benign", "safe"}:
        return 0
    if label in {"0", "phishing", "malicious", "unsafe"}:
        return 1
    raise ValueError(f"unsupported PhiUSIIL label: {value}")


def prepare_phiusiil(source_path, output_path, *, limit=None):
    """Convert the official PhiUSIIL URL/label CSV into the project schema.

    PhiUSIIL defines label 1 as legitimate and 0 as phishing, while this
    project uses label 1 for phishing probability.
    """
    source_path = Path(source_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    processed = 0
    with source_path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        url_column = next((name for name in reader.fieldnames or [] if name.lower() == "url"), None)
        label_column = next((name for name in reader.fieldnames or [] if name.lower() == "label"), None)
        if not url_column or not label_column:
            raise ValueError("PhiUSIIL CSV must contain URL and label columns")
        with output_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=[*FEATURE_NAMES, "label"])
            writer.writeheader()
            for row in reader:
                if limit is not None and processed >= limit:
                    break
                url = (row.get(url_column) or "").strip()
                if not url:
                    continue
                writer.writerow({**extract_features(url), "label": _label_to_phishing(row[label_column])})
                processed += 1
    return processed