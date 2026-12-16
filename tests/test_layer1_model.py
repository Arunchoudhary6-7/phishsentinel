import csv

import numpy as np

from app.layers.layer1_xgboost.classifier import URLClassifier
from app.layers.layer1_xgboost.explainer import URLExplainer
from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES, extract_features
from training.train_layer1 import read_feature_csv, train_model


def _training_data():
    rng = np.random.default_rng(7)
    features = rng.normal(size=(48, len(FEATURE_NAMES)))
    labels = (features[:, 0] + features[:, 4] > 0).astype(int)
    return features, labels


def test_training_calibrates_predicts_and_explains(tmp_path):
    model_path = tmp_path / "model.pkl"
    classifier, metrics = train_model(*_training_data(), model_path=model_path)
    result = classifier.predict(dict(zip(FEATURE_NAMES, _training_data()[0][0])))
    explanation = URLExplainer(classifier).explain(dict(zip(FEATURE_NAMES, _training_data()[0][0])))

    assert model_path.exists()
    assert 0 <= result["ml_probability"] <= 1
    assert 0 <= result["ml_score"] <= 100
    assert set(metrics) == {"accuracy", "precision", "recall", "f1", "roc_auc", "false_positive_rate"}
    assert explanation
    assert set(explanation[0]) == {"feature", "contribution"}


def test_feature_csv_reader_requires_contract(tmp_path):
    path = tmp_path / "features.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*FEATURE_NAMES, "label"])
        writer.writeheader()
        for index in range(6):
            values = extract_features("https://example.com")
            values["url_length"] = index
            writer.writerow({**values, "label": index % 2})

    features, labels = read_feature_csv(path)
    assert features.shape == (6, 22)
    assert labels.tolist() == [0, 1, 0, 1, 0, 1]