import numpy as np
import pandas as pd
import pytest

from app.layers.layer1_xgboost.feature_extractor import extract_features
from training.phase7 import audit_features, registered_domains, select_thresholds, split_domains, triage_metrics


def test_group_splits_isolate_registered_domains_and_private_hosts():
    assert registered_domains([
        "https://login.example.co.uk/a", "https://www.example.co.uk/b",
        "https://alice.github.io", "https://bob.github.io",
    ]).tolist() == ["example.co.uk", "example.co.uk", "alice.github.io", "bob.github.io"]
    groups = np.repeat([f"site-{i}.com" for i in range(100)], 2)
    labels = np.tile([0, 1], 100)
    splits = split_domains(groups, labels)
    assert len(np.unique(np.concatenate(list(splits.values())))) == len(groups)
    for name, indices in splits.items():
        assert set(labels[indices]) == {0, 1}
        for other, other_indices in splits.items():
            if name != other:
                assert not set(groups[indices]) & set(groups[other_indices])
        assert np.array_equal(indices, split_domains(groups, labels)[name])


def test_threshold_selection_respects_both_error_constraints():
    labels = np.asarray([0, 0, 0, 1, 1, 1])
    scores = np.asarray([0, 10, 40, 60, 90, 100])
    selected = select_thresholds(labels, scores, max_fpr=0, max_false_safe=0)
    metrics = triage_metrics(labels, scores, *selected)
    assert metrics["false_positive_rate"] == 0
    assert metrics["false_safe_rate"] == 0
    assert metrics["decisive_coverage"] == 1
    # No threshold change may certify an irreducible endpoint inversion.
    assert select_thresholds([0, 1], [100, 0], 0, 0) is None


def test_three_way_metrics_treat_suspicious_as_abstention_and_honor_boundaries():
    metrics = triage_metrics([0, 0, 0, 1, 1, 1], [30, 50, 70, 30, 50, 70], 30, 70)
    assert metrics["confusion_rows_legitimate_phishing_columns_safe_suspicious_phishing"] == [[1, 1, 1], [1, 1, 1]]
    assert metrics["false_positive_rate"] == pytest.approx(1 / 3)
    assert metrics["false_safe_rate"] == pytest.approx(1 / 3)
    assert metrics["phishing_block_recall"] == pytest.approx(1 / 3)
    assert metrics["suspicious_rate"] == pytest.approx(1 / 3)


@pytest.mark.parametrize("labels,scores", [([0, 1], [0, np.nan]), ([0, 1], [0, 101]), ([0], [0]), ([0, 1], [0])])
def test_invalid_evaluation_inputs_are_rejected(labels, scores):
    with pytest.raises(ValueError):
        select_thresholds(labels, scores)


def test_feature_audit_checks_alignment_and_extractor_parity_without_network():
    urls = ["https://example.org", "https://paypa1-login.test"]
    raw = pd.DataFrame({"URL": urls, "label": [1, 0]})
    prepared = pd.DataFrame([{**extract_features(url), "label": label} for url, label in zip(urls, [0, 1])])
    audit = audit_features(raw, prepared, seed=42)
    assert audit["row_label_alignment"] is True
    assert not any(audit["parity_mismatches"].values())
    assert audit["constant_training_features"]["domain_age_days"] == 0
    prepared.loc[0, "url_length"] += 1
    assert audit_features(raw, prepared, seed=42)["parity_mismatches"]["url_length"] == 1
    prepared.loc[0, "label"] = 1
    with pytest.raises(ValueError, match="aligned"):
        audit_features(raw, prepared, seed=42)
