import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from xgboost import XGBClassifier

from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES


def _metrics(labels, probabilities):
    predictions = (probabilities >= 0.5).astype(int)
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(labels, probabilities)),
    }


def audit_overfitting(prepared_path, raw_path, *, random_state=42):
    prepared = pd.read_csv(prepared_path)
    raw = pd.read_csv(raw_path, usecols=["Domain"])
    features = prepared[list(FEATURE_NAMES)].to_numpy(dtype=float)
    labels = prepared["label"].to_numpy(dtype=int)
    groups = raw["Domain"].fillna("").astype(str).str.lower().to_numpy()
    if len(features) != len(groups):
        raise ValueError("prepared and raw datasets have different row counts; regenerate prepared features")

    train_indices, test_indices = train_test_split(
        np.arange(len(labels)), test_size=0.25, random_state=random_state, stratify=labels
    )
    random_model = XGBClassifier(
        n_estimators=60, max_depth=4, learning_rate=0.08, subsample=0.9,
        colsample_bytree=0.9, objective="binary:logistic", eval_metric="logloss",
        random_state=random_state, n_jobs=1,
    )
    random_model.fit(features[train_indices], labels[train_indices])
    random_train = _metrics(labels[train_indices], random_model.predict_proba(features[train_indices])[:, 1])
    random_test = _metrics(labels[test_indices], random_model.predict_proba(features[test_indices])[:, 1])

    grouped_train, grouped_test = next(
        GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=random_state).split(features, labels, groups=groups)
    )
    grouped_model = CalibratedClassifierCV(
        XGBClassifier(
            n_estimators=60, max_depth=4, learning_rate=0.08, subsample=0.9,
            colsample_bytree=0.9, objective="binary:logistic", eval_metric="logloss",
            random_state=random_state, n_jobs=1,
        ), method="isotonic", cv=3
    )
    grouped_model.fit(features[grouped_train], labels[grouped_train])
    grouped_test_metrics = _metrics(labels[grouped_test], grouped_model.predict_proba(features[grouped_test])[:, 1])
    train_domains = set(groups[grouped_train])
    test_domains = set(groups[grouped_test])
    return {
        "rows": int(len(labels)),
        "unique_domains": int(len(set(groups))),
        "random_train": random_train,
        "random_test": random_test,
        "random_accuracy_gap": float(random_train["accuracy"] - random_test["accuracy"]),
        "grouped_train_rows": int(len(grouped_train)),
        "grouped_test_rows": int(len(grouped_test)),
        "grouped_train_domains": int(len(train_domains)),
        "grouped_test_domains": int(len(test_domains)),
        "grouped_domain_overlap": int(len(train_domains & test_domains)),
        "grouped_test": grouped_test_metrics,
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Audit Layer 1 overfitting and domain leakage")
    parser.add_argument("prepared", type=Path)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit_overfitting(args.prepared, args.raw)
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()