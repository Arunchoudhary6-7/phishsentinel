# Phase 7 checkpoint — 2026-12-30

**Status: Layer 1 study complete; full-fusion threshold rollout is not justified.**

This experiment trained a separate candidate in memory. It did not overwrite
the production classifier, visual references, thresholds, or threat database.
Results below do **not** measure the deployed model or the full visual pipeline.

## Reproduce

From the repository root, using the existing local datasets and environment:

```powershell
.\.venv\Scripts\python.exe -m training.phase7
```

The [report](./report.json) records dataset SHA-256 hashes, package versions,
split fingerprints, policy, feature audit, confusion counts, and metrics.
The [score-distribution plot](./test_score_distribution.png) shows the untouched
test cohort. No websites are contacted. A run replaces this study's report and
plot, not production artifacts. Re-running the fixed seed is reproducibility,
not permission to search seeds or retune against this test set.

## Feature audit

- Raw/prepared label sequences agree across all **235,795** rows.
- **1,024** seeded random rows match the current extractor across all 22 features.
  This is sampled feature parity, not an exhaustive feature comparison.
- **9 features are constant zero**: domain age, redirects, Tranco rank, external
  links, login form, external favicon, popups, iframe, and right-click lock.
- The offline preparation uses URL-only extraction; a controlled injected-I/O
  probe demonstrates that runtime enrichment can produce different values.
- These constant features have zero gain importance in the candidate. The study
  therefore cannot validate their usefulness or claim 22 independent signals.
- The available CSV contains no aligned screenshot corpus or timestamped future
  cohort. Its historical labels must not be assumed valid for arbitrary live
  page fetches years later.

## Leakage controls

Registered domains are derived with a bundled public suffix list, including
private suffixes. Subdomains of the same registered domain stay together.

| Partition | Rows | Role |
|---|---:|---|
| Train | 142,508 | XGBoost fitting |
| Calibration | 36,127 | Isotonic calibration of the frozen estimator |
| Validation | 27,720 | Threshold selection only |
| Test | 29,440 | Final evaluation with selected thresholds fixed |

All six pairwise domain overlaps are **zero**. Classifier/calibrator never see
validation or test samples. The candidate uses one train/calibration split,
unlike the deployed cross-validated ensemble; these results are not directly
comparable to the earlier random-split evaluation or exact-host domain audit.

## Threshold study

Provisional study objective: maximize validation decisive coverage while keeping
legitimate-to-PHISHING and phishing-to-SAFE rates each at or below 3%. This is a
declared experimental policy, not a guarantee or a production acceptance claim.
SUSPICIOUS is an abstention, not silently counted as a correct binary decision.

The validation-selected boundaries were **SAFE <= 4**, **PHISHING >= 39**.
They were fixed before evaluating the test cohort. No thresholds were changed
after examining that test result.

| Candidate's untouched test result | Numeric baseline 30 / 70 | Selected 4 / 39 |
|---|---:|---:|
| Legitimate incorrectly PHISHING | 0.47% | 2.51% |
| Phishing incorrectly SAFE | 9.40% | **3.50%** |
| Phishing blocked (recall) | 83.66% | 88.72% |
| SUSPICIOUS / abstention | 5.34% | 17.87% |

The selected setting **fails** the test false-SAFE limit. ROC-AUC is 0.97319;
Brier score is 0.04984. These are **Layer 1 candidate** measurements only.

## Production decision and remaining Phase 7 work

Keep production thresholds at **SAFE <= 30**, **30 < score < 70 SUSPICIOUS**,
and **PHISHING >= 70**. Confidence gates remain <= 5 and >= 95. The engine now
actually reads these settings from configuration, and cached decisions are
refreshed when that policy changes. Keeping defaults does not certify them.

Before choosing final *fusion* thresholds:

1. Build a provenance-recorded, independently labeled cohort with capture time,
   label-verification time/source, URL, enriched feature inputs and captured
   screenshots (or explicit capture-failure records). Do not substitute a zero
   visual score for unavailable evidence.
2. Keep domains disjoint from model training and separate development/validation
   from an untouched test cohort. A temporal claim additionally needs a real
   collection-time split; no dates may be fabricated for the existing CSV.
3. Freeze the candidate model/reference versions and evaluate both confidence-
   gated and forced-visual modes through the actual decision engine, with
   isolated DB/cache state. Report allowlist, DB override, capture success and
   unavailable-fallback paths separately.
4. Select thresholds on validation only and assess once on the new untouched
   test cohort. Do not apply this Layer 1-only 4 / 39 proposal to fused scores.

Full-pipeline held-out evaluation and final threshold deployment remain open in
the [task checklist](../../../project%20context/task.md).
