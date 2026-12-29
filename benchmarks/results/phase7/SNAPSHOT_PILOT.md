# Archived screenshot/context pilot — 2026-12-30

## What was completed

Prepared and replayed a real archived corpus through the existing decision
engine in confidence-gated and forced-visual modes, using a separate in-memory
SQLite database. Production thresholds, model files and threat data were not
changed. No archived target URLs were visited and no saved JavaScript executed.

Source: [LNU-Phish authors' dataset page](https://lnu-phish.github.io/).
The public full-snippet archive supplies labels, HTML, screenshots and context.
The publisher describes 100 samples, but the downloaded JSON contains **99**:
**59 `ben` / 40 `mal`**. Import maps these explicitly to 0 / 1 and verifies
agreement with archive directories. These are publisher labels at historical
capture time, not current labels or new independent manual verification.

Published and downloaded archive SHA-256 agree:

```text
9228db6d8ce2ffb9870ba3425003c8d79392b1ee416295bea1122709311986b0
```

Original evidence is stored locally under ignored `training/datasets/lnu_phish/`.
The valid corpus is **corpus-v2**; the incomplete first import is not usable.
HTML is retained inside the archive and parsed in memory rather than extracted
as loose executable files. Screenshots and derived context have per-file hashes;
HTML has a source-member/row reference and hash. The manifest also has a hash.

## Cohort and leakage controls

- Excluded **16** pages on registered domains already present in the full local
  PhiUSIIL source or configured visual-reference list (conservative exclusion of
  the entire prior dataset, not just an assumed training subset).
- Removed **1** exact duplicate screenshot before partitioning.
- Retained **82** pages: **49 publisher-benign / 33 publisher-phishing**.
- Stable domain-hash partitions: validation **38** (24/14), pilot_test **44**
  (25/19). Domain and screenshot identities cannot cross those partitions.
- The source capture timestamps are in 2019, not newly invented dates.
- WHOIS age is computed at the original capture time. Missing Tranco values stay
  explicitly missing/default zero; Alexa rank is not renamed to Tranco rank.

## Critical limitations

All 49 retained benign records omit their URL scheme. The adapter explicitly
records HTTP as an assumption, not observed evidence. The HTTPS input is a major
model signal, so this cohort cannot establish real benign false-positive rates.
The scheme-known subset contains only phishing records; complete-case accuracy
is consequently withheld in the report. Both modes also use today's local
reference fingerprints against historical screenshots, a possible visual drift.
The source does not provide a reliable final redirect URL for every page.

This small, inspected pilot is **not** a temporal holdout, final untouched test,
full deployed-accuracy claim, or threshold-tuning dataset. Label/source mistakes,
scheme ambiguity and dataset shift are not solved by changing verdict cutoffs.

## Observed diagnostic results (not acceptance metrics)

| Mode | Pilot observations |
|---|---|
| Confidence-gated | All 49 publisher-benign pages flagged PHISHING under the HTTP assumption; 30/33 publisher-phishing pages PHISHING, 3 SUSPICIOUS |
| Forced visual | All **82** pages SUSPICIOUS; all used the CNN path |

The [machine-readable report](./snapshot_pilot.json) includes source hashes,
model/reference hashes, scheme uncertainty, per-sample paths, scores and
stratified summaries. The [plot](./snapshot_pilot.png) shows the collapse into
the ambiguous score range in forced-visual mode.

No thresholds were selected on the pilot, and no production rollout is approved.
The next technical priority is to isolate model-input/scheme sensitivity and
visual-fusion score dilution using verified inputs, then evaluate changes on a
larger independently labeled cohort with recorded schemes and frozen captures.
Final tuning must use new validation and an untouched test cohort, not optimize
against these inspected pilot scores.

## Reproduction

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r training\requirements-snapshots.txt
.\.venv\Scripts\python.exe -m training.snapshot_corpus prepare
.\.venv\Scripts\python.exe -m training.snapshot_corpus replay
```

`prepare` downloads only the pinned approximately 53 MB archive when absent,
verifies its checksum and uses the authors' published password. It refuses to
overwrite an existing corpus. Run `replay` alone when the corpus already exists.
Use `--corpus` for a new import directory. Archive assets are not executed and
are deliberately not committed to Git; only diagnostic reports and plots are.

Regression coverage includes source-label conflicts, training-domain exclusions,
duplicate screenshots, path escape, corrupted assets/HTML, and withholding
complete-case accuracy when schemes are unknown. Full suite: **83 passed**.
