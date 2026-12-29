"""Offline, domain-disjoint Layer 1 threshold study; never deploys a model.

Run from the repository root with ``python -m training.phase7``. No target
websites are contacted and no application database or production model is
modified. Visual-fusion evaluation requires separate labeled visual evidence.
"""

import argparse
import asyncio
import hashlib
import json
import math
from importlib.metadata import version
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import tldextract
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from xgboost import XGBClassifier

from app.config import Config
from app.layers.layer1_xgboost.async_fetcher import extract_features_with_context
from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES, extract_features
from training.prepare_phiusiil import _label_to_phishing


DEFAULT_THRESHOLDS = (Config.SAFE_THRESHOLD, Config.PHISHING_THRESHOLD)
CONTEXT_FEATURES = (
    "domain_age_days", "redirect_count", "tranco_rank", "external_link_count",
    "has_login_form", "favicon_external", "popup_count", "has_iframe", "right_click_disabled",
)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def registered_domains(urls):
    # Use the bundled public suffix list, including private suffixes (e.g.
    # github.io), without downloading or consulting changing network state.
    extractor = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=True)
    domains = []
    for url in urls:
        parts = extractor(url)
        domain = parts.top_domain_under_public_suffix or parts.fqdn or parts.domain
        if not domain:
            raise ValueError("A source URL has no usable hostname")
        domains.append(domain.lower())
    return np.asarray(domains)


def split_domains(groups, labels, seed=42):
    """Approximately 60/15/12.5/12.5 by groups, not guaranteed by row count."""
    indices = np.arange(len(labels))

    def split(pool, test_size, offset):
        left, right = next(GroupShuffleSplit(
            n_splits=1, test_size=test_size, random_state=seed + offset,
        ).split(pool, labels[pool], groups=groups[pool]))
        return pool[left], pool[right]

    development, test = split(indices, 0.125, 0)
    development, validation = split(development, 1 / 7, 1)
    train, calibration = split(development, 0.2, 2)
    partitions = dict(train=train, calibration=calibration, validation=validation, test=test)
    for name, rows in partitions.items():
        if set(np.unique(labels[rows])) != {0, 1}:
            raise ValueError(f"{name} must contain both classes; supply a larger dataset")
    return partitions


def validate_scores(labels, scores):
    labels, scores = np.asarray(labels), np.asarray(scores, dtype=float)
    if labels.ndim != 1 or scores.ndim != 1 or len(labels) != len(scores) or not len(labels):
        raise ValueError("Labels and scores must be nonempty one-dimensional paired arrays")
    if set(np.unique(labels)) != {0, 1}:
        raise ValueError("Both classes (0 legitimate, 1 phishing) are required")
    if not np.all(np.isfinite(scores)) or np.any((scores < 0) | (scores > 100)):
        raise ValueError("Scores must be finite values between 0 and 100")
    return labels, scores


def triage_metrics(labels, scores, safe, phishing):
    labels, scores = validate_scores(labels, scores)
    if not 0 <= safe < phishing <= 100:
        raise ValueError("Require 0 <= safe < phishing <= 100")
    safe_mask, blocked = scores <= safe, scores >= phishing
    suspicious = ~(safe_mask | blocked)
    legitimate, malicious = labels == 0, labels == 1
    confusion = [[int(np.sum(class_mask & decision)) for decision in (safe_mask, suspicious, blocked)]
                 for class_mask in (legitimate, malicious)]
    tp = int(np.sum(blocked & malicious))
    return {
        "samples": int(len(labels)),
        "thresholds": {"safe_max": int(safe), "phishing_min": int(phishing)},
        "confusion_rows_legitimate_phishing_columns_safe_suspicious_phishing": confusion,
        "false_positive_rate": float(np.sum(blocked & legitimate) / legitimate.sum()),
        "false_safe_rate": float(np.sum(safe_mask & malicious) / malicious.sum()),
        "phishing_block_recall": float(tp / malicious.sum()),
        "phishing_block_precision": float(tp / max(1, blocked.sum())),
        "suspicious_rate": float(suspicious.mean()),
        "decisive_coverage": float((safe_mask | blocked).mean()),
    }


def select_thresholds(labels, scores, max_fpr=0.03, max_false_safe=0.03):
    """Tune only on validation; constraints are explicit study policy, not proof."""
    labels, scores = validate_scores(labels, scores)
    if not 0 <= max_fpr <= 1 or not 0 <= max_false_safe <= 1:
        raise ValueError("Rate constraints must be in [0, 1]")
    legitimate, malicious = labels == 0, labels == 1
    lows, highs = {}, {}
    for threshold in range(101):
        allowed, blocked = scores <= threshold, scores >= threshold
        if np.sum(allowed & malicious) / malicious.sum() <= max_false_safe:
            lows[threshold] = int(allowed.sum())
        if np.sum(blocked & legitimate) / legitimate.sum() <= max_fpr:
            highs[threshold] = int(blocked.sum())
    choices = [(low, high) for low in lows for high in highs if low < high]
    if not choices:
        return None
    return max(choices, key=lambda pair: (
        lows[pair[0]] + highs[pair[1]],
        -abs(pair[0] - DEFAULT_THRESHOLDS[0]) - abs(pair[1] - DEFAULT_THRESHOLDS[1]),
        pair[1], -pair[0],
    ))


def audit_features(raw, prepared, seed, sample_size=1024):
    """Check original row-label alignment and sampled extraction parity."""
    if len(raw) != len(prepared):
        raise ValueError("Raw/prepared row counts differ; regenerate prepared data first")
    labels = np.asarray([_label_to_phishing(value) for value in raw["label"]])
    if not np.array_equal(labels, prepared["label"].to_numpy()):
        raise ValueError("Raw/prepared labels are not aligned")
    if not np.all(np.isfinite(prepared[list(FEATURE_NAMES)].to_numpy(dtype=float))):
        raise ValueError("Prepared features contain nonfinite values")
    rows = np.random.default_rng(seed).choice(len(raw), min(sample_size, len(raw)), replace=False)
    mismatches = {name: 0 for name in FEATURE_NAMES}
    for index in rows:
        expected = extract_features(raw.iloc[index]["URL"])
        for name in FEATURE_NAMES:
            if not math.isclose(float(prepared.iloc[index][name]), expected[name], abs_tol=1e-9, rel_tol=1e-9):
                mismatches[name] += 1
    constant = {name: float(prepared[name].iloc[0]) for name in FEATURE_NAMES if prepared[name].nunique() == 1}

    # Controlled evidence of training/live differences without contacting sites.
    async def probe():
        async def page(_url):
            return {"html": '<form><input type="password"></form><iframe></iframe>', "redirect_count": 2}

        return await extract_features_with_context(
            "https://diagnostic.example/login", page_fetcher=page,
            dns_resolver=lambda _host: "192.0.2.1", whois_lookup=lambda _host: 365,
            tranco_rank_lookup=lambda _host: 100,
        )

    live = asyncio.run(probe())
    offline = extract_features("https://diagnostic.example/login")
    return {
        "rows": len(raw), "row_label_alignment": True,
        "parity_sample_size": len(rows), "parity_mismatches": mismatches,
        "constant_training_features": constant,
        "context_features": list(CONTEXT_FEATURES),
        "controlled_probe_not_live_measurement": {
            name: {"training_default": offline[name], "enriched": live[name]}
            for name in FEATURE_NAMES if offline[name] != live[name]
        },
        "warning": "Prepared training is URL-only; context features lack training variation. No visual snapshots are present.",
    }


def plot_distributions(labels, scores, selected, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bins = np.linspace(0, 100, 41)
    for value, name, color in ((0, "Legitimate", "#2874a6"), (1, "Phishing", "#c0392b")):
        ax.hist(scores[labels == value], bins=bins, weights=np.ones(np.sum(labels == value)) / np.sum(labels == value),
                alpha=0.5, color=color, label=name)
    for threshold, name in zip(selected or DEFAULT_THRESHOLDS, ("SAFE max", "PHISHING min")):
        ax.axvline(threshold, linestyle="--", color="#333333", label=f"{name}: {threshold}")
    ax.set(xlabel="Candidate Layer 1 score / 100", ylabel="Fraction within class",
           title="Untouched domain-held-out test distribution (Layer 1 only)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)


def run_study(raw_path, prepared_path, output_dir, seed=42, max_fpr=0.03, max_false_safe=0.03):
    if not 0 <= max_fpr <= 1 or not 0 <= max_false_safe <= 1:
        raise ValueError("Rate constraints must be in [0, 1]")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print("Loading local datasets and auditing extraction parity...", flush=True)
    raw = pd.read_csv(raw_path, usecols=["URL", "label"])
    prepared = pd.read_csv(prepared_path)
    if raw["URL"].isna().any():
        raise ValueError("Missing source URLs")
    audit = audit_features(raw, prepared, seed)
    if any(audit["parity_mismatches"].values()):
        raise ValueError("Prepared features differ from current extractor; regenerate before tuning")
    groups = registered_domains(raw["URL"])
    labels = prepared["label"].to_numpy(dtype=int)
    values = prepared[list(FEATURE_NAMES)].to_numpy(dtype=float)
    partitions = split_domains(groups, labels, seed)
    names = list(partitions)
    overlaps = {f"{a}/{b}": len(set(groups[partitions[a]]) & set(groups[partitions[b]]))
                for i, a in enumerate(names) for b in names[i + 1:]}
    if any(overlaps.values()):
        raise ValueError("Domain leakage across evaluation partitions")
    print("Training separate candidate; production artifacts are untouched...", flush=True)
    base = XGBClassifier(n_estimators=60, max_depth=4, learning_rate=0.08,
                         subsample=0.9, colsample_bytree=0.9, objective="binary:logistic",
                         eval_metric="logloss", random_state=seed, n_jobs=1)
    base.fit(values[partitions["train"]], labels[partitions["train"]])
    candidate = CalibratedClassifierCV(FrozenEstimator(base), method="isotonic")
    cal = partitions["calibration"]
    candidate.fit(values[cal], labels[cal])
    validation = partitions["validation"]
    val_scores = candidate.predict_proba(values[validation])[:, 1] * 100
    selected = select_thresholds(labels[validation], val_scores, max_fpr, max_false_safe)
    print(f"Validation selected {selected}; evaluating untouched test once...", flush=True)
    test = partitions["test"]
    probabilities = candidate.predict_proba(values[test])[:, 1]
    test_scores = probabilities * 100
    default_metrics = triage_metrics(labels[test], test_scores, *DEFAULT_THRESHOLDS)
    tuned_metrics = triage_metrics(labels[test], test_scores, *selected) if selected else None
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(), "seed": seed,
        "software": {package: version(package) for package in ("scikit-learn", "xgboost", "numpy", "pandas", "tldextract")},
        "scope": "New candidate Layer 1 only; NOT a deployed-model or full-fusion evaluation",
        "sources": {str(path): sha256(path) for path in (raw_path, prepared_path)},
        "feature_audit": audit,
        "split_protocol": "Public-suffix registered-domain groups; separate train, isotonic calibration, threshold validation and untouched test",
        "partitions": {name: {"rows": len(indices), "domains": len(set(groups[indices])),
                              "legitimate": int(np.sum(labels[indices] == 0)), "phishing": int(np.sum(labels[indices] == 1)),
                              "row_indices_sha256": hashlib.sha256(indices.astype("<i8").tobytes()).hexdigest()}
                       for name, indices in partitions.items()},
        "pairwise_domain_overlap": overlaps,
        "candidate_feature_importance": dict(zip(FEATURE_NAMES, map(float, base.feature_importances_))),
        "policy": {"max_legitimate_block_rate": max_fpr, "max_phishing_safe_rate": max_false_safe,
                   "objective": "Maximize validation decisive coverage on an integer 0-100 grid; SUSPICIOUS is abstention"},
        "validation": {"baseline": triage_metrics(labels[validation], val_scores, *DEFAULT_THRESHOLDS),
                       "selected": triage_metrics(labels[validation], val_scores, *selected) if selected else None},
        "test": {"baseline": default_metrics, "selected": tuned_metrics,
                 "roc_auc": float(roc_auc_score(labels[test], probabilities)),
                 "brier_score": float(brier_score_loss(labels[test], probabilities))},
        "production_rollout": {
            "approved": False, "thresholds_unchanged": list(DEFAULT_THRESHOLDS),
            "blockers": [
                "No labeled, aligned screenshot/DOM/WHOIS snapshots for full-pipeline fusion evaluation",
                "Prepared context features are constant; URL-only performance is not 22-signal live validation",
                "Current persisted model uses a different split; candidate study cannot certify that model",
                "No independent timestamped future-domain cohort; this is a historical domain holdout, not temporal validation",
            ],
        },
    }
    if tuned_metrics:
        report["test"]["selected_meets_study_constraints"] = (
            tuned_metrics["false_positive_rate"] <= max_fpr and tuned_metrics["false_safe_rate"] <= max_false_safe)
        if not report["test"]["selected_meets_study_constraints"]:
            report["production_rollout"]["blockers"].append("Selected Layer 1 thresholds failed the untouched test error-rate constraint; do not retune on that test set")
    report_path = output_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    plot_distributions(labels[test], test_scores, selected, output_dir / "test_score_distribution.png")
    print(f"Report: {report_path}", flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("training/datasets/PhiUSIIL_Phishing_URL_Dataset.csv"))
    parser.add_argument("--prepared", type=Path, default=Path("training/datasets/phiusiil_layer1_features.csv"))
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/phase7"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-fpr", type=float, default=0.03)
    parser.add_argument("--max-false-safe", type=float, default=0.03)
    args = parser.parse_args()
    run_study(args.raw, args.prepared, args.output, args.seed, args.max_fpr, args.max_false_safe)


if __name__ == "__main__":
    main()
