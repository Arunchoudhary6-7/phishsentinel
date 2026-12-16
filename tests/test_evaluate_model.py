from training.evaluate_model import evaluate_model
from training.train_layer1 import train_model
from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES

import numpy as np


def test_evaluation_reports_metrics_and_confusion_matrix(tmp_path):
    rng = np.random.default_rng(12)
    features = rng.normal(size=(40, len(FEATURE_NAMES)))
    labels = (features[:, 0] > 0).astype(int)
    model_path = tmp_path / "model.pkl"
    train_model(features, labels, model_path=model_path)

    import csv

    dataset_path = tmp_path / "features.csv"
    with dataset_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*FEATURE_NAMES, "label"])
        writer.writeheader()
        for row, label in zip(features, labels):
            writer.writerow({**dict(zip(FEATURE_NAMES, row)), "label": label})

    metrics = evaluate_model(dataset_path, model_path)

    assert metrics["samples"] == 10
    assert 0 <= metrics["accuracy"] <= 1
    assert set(metrics["confusion_matrix"]) == {
        "true_negative",
        "false_positive",
        "false_negative",
        "true_positive",
    }