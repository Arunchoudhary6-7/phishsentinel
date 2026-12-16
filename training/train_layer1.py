import csv
from pathlib import Path

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from app.layers.layer1_xgboost.classifier import URLClassifier
from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES


def read_feature_csv(dataset_path):
    with Path(dataset_path).open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    missing = [name for name in (*FEATURE_NAMES, "label") if name not in (rows[0] if rows else {})]
    if missing:
        raise ValueError(f"dataset is missing columns: {', '.join(missing)}")
    values = np.asarray([[float(row[name]) for name in FEATURE_NAMES] for row in rows], dtype=float)
    labels = np.asarray([int(row["label"]) for row in rows], dtype=int)
    if len(values) < 6 or len(set(labels)) < 2:
        raise ValueError("dataset must contain at least six rows and both label classes")
    return values, labels


def train_model(features, labels, *, model_path=None, random_state=42):
    x_train, x_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=random_state, stratify=labels
    )
    base_model = XGBClassifier(
        n_estimators=60,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=random_state,
        n_jobs=1,
    )
    calibrated = CalibratedClassifierCV(base_model, method="isotonic", cv=3)
    calibrated.fit(x_train, y_train)
    predictions = calibrated.predict(x_test)
    probabilities = calibrated.predict_proba(x_test)[:, 1]
    metrics = {
        "accuracy": accuracy_score(y_test, predictions),
        "precision": precision_score(y_test, predictions, zero_division=0),
        "recall": recall_score(y_test, predictions, zero_division=0),
        "f1": f1_score(y_test, predictions, zero_division=0),
        "roc_auc": roc_auc_score(y_test, probabilities),
        "false_positive_rate": float(((predictions == 1) & (y_test == 0)).sum() / max(1, (y_test == 0).sum())),
    }
    classifier = URLClassifier(calibrated)
    if model_path:
        classifier.save(model_path)
    return classifier, metrics


def train_from_csv(dataset_path, model_path):
    features, labels = read_feature_csv(dataset_path)
    return train_model(features, labels, model_path=model_path)