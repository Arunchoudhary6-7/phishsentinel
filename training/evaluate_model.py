import json
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from app.layers.layer1_xgboost.classifier import URLClassifier
from training.train_layer1 import read_feature_csv


def evaluate_model(dataset_path, model_path, *, random_state=42):
    features, labels = read_feature_csv(dataset_path)
    _, x_test, _, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=random_state, stratify=labels
    )
    classifier = URLClassifier.load(model_path)
    probabilities = classifier.model.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    true_negative, false_positive, false_negative, true_positive = confusion_matrix(
        y_test, predictions, labels=[0, 1]
    ).ravel()
    return {
        "samples": int(len(y_test)),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1": float(f1_score(y_test, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "false_positive_rate": float(false_positive / max(1, true_negative + false_positive)),
        "confusion_matrix": {
            "true_negative": int(true_negative),
            "false_positive": int(false_positive),
            "false_negative": int(false_negative),
            "true_positive": int(true_positive),
        },
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate a persisted PhishSentinel Layer 1 model")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    metrics = evaluate_model(args.dataset, args.model)
    rendered = json.dumps(metrics, indent=2)
    print(rendered)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()