# PhishSentinel - Session Context

## Session Date
2026-11-19

## Current Understanding
- PhishSentinel is a four-layer phishing detection system exposed through a Flask REST API, dashboard, and Chrome extension.
- Layer 1 uses 22 URL features, calibrated XGBoost probabilities, and SHAP explanations.
- Layer 2 uses Playwright screenshots, pHash filtering, and EfficientNetB0 visual embeddings.
- Layer 3 is a SQLite threat repository with COMMUNITY, BOT_DETECTED, and CONFIRMED trust tiers; CONFIRMED entries hard-override scans.
- Layer 4 monitors certificate transparency events, scores brand/domain indicators, and feeds suspicious domains into Layer 3.
- The decision engine checks cache and database first, gates Layer 2 based on Layer 1 confidence, then fuses scores using ML 50%, CNN 30%, and DB 20% for non-confirmed entries.
- Verdict ranges are currently SAFE 0-30, SUSPICIOUS 31-69, and PHISHING 70-100, pending empirical tuning.
- Native Windows TensorFlow remains CPU-only; the current live Flask dashboard is served on port 5000.

## Authoritative Execution Order
1. Phase 0: bootstrap project, configuration, SQLite models, and /health.
2. Phase 1-2: Layer 1 features, model training, calibration, and SHAP.
3. Phase 3: threat repository and cache.
4. Phase 4: visual detector.
5. Phase 5: surveillance bot.
6. Phase 6: decision engine and /scan.
7. Phase 7-10: threshold tuning, dashboard, extension, and integration testing.

## Current State
- Phase 0 implementation now exists in the active workspace: initial project structure, Flask app factory, configuration, SQLite models, `/health`, dependencies, shared brand data, and focused tests.
- Phase 3 Layer 3 repository slice now exists: trust-tier lookup/reporting, confirmed hard override checks, tier weights, 24-hour cache, and `/report`, `/stats`, `/history` endpoints.
- Phase 1 deterministic 22-feature URL extraction now exists, with safe defaults for unavailable network/page signals and an inspectable `/features` endpoint.
- An interactive dashboard is now available at `/`, with URL analysis, signal breakdown, community reporting, database stats, and recent report history.
- Layer 1 now owns a BeautifulSoup DOM adapter and an async enrichment coordinator with injectable I/O and failure-safe defaults.
- Layer 1 now also owns local Tranco CSV loading and a lazy, async WHOIS age adapter with neutral fallback behavior when the optional package or remote service is unavailable.
- Layer 1 now also owns a CSV-driven calibrated XGBoost training pipeline, persisted classifier wrapper, and SHAP explanation wrapper.
- The confidence-gated Decision Engine and `/scan` endpoint now orchestrate cache, confirmed DB overrides, Layer 1, optional Layer 2, fusion, verdicts, SHAP values, and processing paths.
- Added official PhiUSIIL CSV normalization with correct label inversion and automatic runtime loading when `models/xgboost_calibrated.pkl` exists.
- Prepared all 235,795 PhiUSIIL rows and trained `models/xgboost_calibrated.pkl`.
- Live `/scan` now returns trained predictions, SHAP values, confidence-gated paths, and cache hits.
- Community reporting is now scan-gated: only a server-side `PHISHING` result can be reported, one report is accepted per device per URL, and three distinct devices promote the URL to `CONFIRMED`.
- Scan responses now include `recommended_action`: `BLOCK`, `ALERT`, or `ALLOW`.
- Layer 2 now has a working Playwright screenshot capture and pHash reference filter; Chromium is installed in the user's environment and a local data-page capture produced a 7,272-byte PNG.
- The original 21-test checkpoint has since grown into a 52-test suite; the latest full run passes in the rebuilt Python 3.14 environment.
- Production metrics: accuracy 99.47%, precision 99.91%, recall 98.86%, F1 99.38%, ROC-AUC 99.72%, false-positive rate 0.065%.
- Added `instruction.md` with Windows PowerShell setup, virtual environment, staged dependency installation, tests, server/API commands, dataset preparation, model training, and GPU checks.
- User recreated and verified `.venv` with Python 3.14.8; dependencies are installed and `pip check` reports no broken requirements.
- Formal evaluation now exists at `models/layer1_evaluation.json`, and the model artifact was retrained inside `.venv` to align with pinned dependency versions.
- Hardware check: RTX 3050 Laptop GPU (4 GB VRAM), NVIDIA driver 591.74, CUDA 13.1 reported by `nvidia-smi`.
- XGBoost accepts `device='cuda'` in the current environment, but CPU input produces a device-mismatch warning; GPU acceleration is optional for the small 22-feature tabular model.
- TensorFlow 2.22.0-rc0 is installed in `.venv`; native Windows exposes `/physical_device:CPU:0` only. EfficientNetB0 GPU work should use WSL2 CUDA or a deliberate Windows DirectML setup; plan for small batches because VRAM is 4 GB.
- Layer 2 has a working EfficientNetB0 embedder, cosine similarity scoring, and trusted-reference database builder; live embedding generation is available through the CPU runtime.
- The trusted reference list currently contains 10 configured platforms as a reproducible starting set; the design target remains approximately 50.
- TensorFlow 2.17 was the earlier runtime checkpoint; the current `.venv` uses TensorFlow 2.22.0-rc0 and native Windows still exposes `/physical_device:CPU:0` only.
- `models/reference_embeddings.pkl` was generated with 9 usable trusted platforms; one unavailable platform was skipped safely.
- `/runtime` is available for backend/frontend readiness checks. The verified current server is on port 5001 because port 5000 had a stale process serving older routes.
- `/scan` now preserves Layer 2 `visual_analysis` metadata, including stage (`phash`, `cnn`, `cnn_unavailable`, or `unavailable`) and matched trusted platform; the dashboard displays it.
- Layer 4 now provides brand lookalike detection and seven-signal domain scoring through `/bot/score`; the dashboard includes a simple bot signal check control.
- Layer 4 now parses CertStream events, provides a Certspotter polling helper, and promotes flagged domains into `BOT_DETECTED` only when the full server-side scan returns `PHISHING`.
- `/bot/process` and the dashboard full-pipeline control return an explicit `MODEL_UNAVAILABLE` response when no scan model is available.
- Layer 4 now has a bounded reconnecting CertStream WebSocket consumer, event processing endpoint, recent bot activity endpoint, and dashboard activity list; the listener remains opt-in and does not start with Flask.
- Added opt-in Celery task and APScheduler fallback job factories; neither connects to Redis or starts a background process during normal Flask startup.
- `/runtime` and the dashboard now show Celery/APScheduler availability alongside TensorFlow, model, and reference readiness.
- The earlier 42-test checkpoint has been superseded; the current full suite passes with 52 tests.
- The dashboard now exposes `/scan` verdict, score, recommended action, layer scores, SHAP count, cache state, and processing path; reporting is disabled unless the current server scan returns `PHISHING`.
- The dashboard now has direct `Run visual layer` and `Clear cached result` controls, making Layer 2 independently testable and preventing stale cache results from confusing verification.
- Persisted Layer 2 references now load automatically from `models/reference_embeddings.pkl` when present and connect to the decision engine; without the artifact, Layer 2 remains explicitly unavailable.
- The earlier 43-test checkpoint has been superseded; the current full suite passes with 52 tests, including frontend control coverage.
- Added a basic Manifest V3 Chrome extension harness with navigation scanning, badges, popup verdict/layer display, local result storage, and scan-gated reporting.
- The full test suite passes with 44 tests.
- Diagnosed a YouTube false positive: SHAP showed `slash_count` as the dominant trigger, and stale cached results could preserve old `PHISHING` decisions after model changes.
- Corrected path-slash extraction, regenerated all 235,795 training rows, retrained the model, and added an exact trusted-root guard with stale-cache precedence protection.
- Fresh YouTube result is now `SAFE`, score `0`, action `ALLOW`, path `cache_miss > db_miss > trusted_domain_allowlist`.
- The full test suite passes with 49 tests.
- Dashboard polish pass completed: Layer 2 now shows the captured screenshot beside its stage/score, and scan controls expose clear visual/cached states without changing the test-harness scope.
- Dashboard Analyze now sends `force_visual:true`, so one click runs Layer 1 and Layer 2 together; the manual URL field remains as a dashboard test input while the extension handles browser navigation URLs.
- Extension now provides a review interstitial before continuing navigation, with Visit anyway/Cancel actions. MV3 limitations mean this is an extension-level navigation gate, not a guaranteed network-level block before any browser request.
- Extension navigation scans now request `force_visual:true`; SAFE results automatically continue, while SUSPICIOUS and PHISHING results remain on the review page for user choice.
- GPU assessment: RTX 3050/CUDA is viable for EfficientNetB0 inference through WSL2, but native Windows TensorFlow currently exposes CPU only; GPU will not remove Playwright screenshot/network latency.
- Browser verification succeeded on port 5001: screenshot evidence rendered with `CAPTURED` state and a live Layer 2 CNN score.
- The full test suite passes with 51 tests.
- Repaired the prepared PhiUSIIL feature file: it now correctly contains all 235,795 source rows.
- Overfitting audit: random train/test accuracy gap is 0.0288 percentage points; domain-grouped holdout has zero domain overlap and achieves 99.520% accuracy, 99.434% F1, and 99.767% ROC-AUC.
- Generated `models/layer1_overfitting_audit.json`. A time-based/future-domain split remains a recommended follow-up for drift testing.
- The environment required installation of the initial pinned Phase 0 dependencies; the complete manifest is now recorded for later phases.

## Confirmed Decisions
- Implementation belongs under the active workspace `c:\Users\TUF DASH 15\Desktop\phishsentinel`.
- The enhanced design in `objectives.md` and `system_design.md` is authoritative; proposals are approved despite the stale status line in `proposals.md`.

## Latest Verification — 2026-11-03
- TensorFlow 2.22.0-rc0 imports successfully; native Windows reports CPU only.
- Playwright Chromium, headless shell, FFmpeg, and support binaries are installed.
- `/runtime` returned HTTP 200 with TensorFlow, Layer 1 model, Layer 2 references, Celery, and APScheduler available.
- The full test suite passes: 56 tests, including API integration and rate-limit coverage.

## Latest Verification — 2026-11-19
- Chrome extension validation is complete for SAFE, SUSPICIOUS, PHISHING, and API-unavailable flows.
- Added deterministic API scan integration coverage for weighted fusion, visual metadata, and cache hits.
- Fixed unavailable Layer 2 scoring so missing CNN evidence no longer downgrades a high-confidence Layer 1 phishing result; the response records `L2_unavailable_fallback`.
- Fixed duplicate dashboard input markup; the integrated browser now renders one target field and one Analyze action.
- Live results: Google → SAFE/ALLOW; `secure-login.example.com` → SUSPICIOUS/ALERT; `paypa1-secure.xyz` → PHISHING/BLOCK.
- Initial live latency baseline: trusted SAFE path ≈ 12 ms; forced visual scans ≈ 1.6–2.3 s.
- Full suite passes: 58 tests.

## Latest Verification — 2026-12-28
- Active branch: `development/luna-continuation`.
- Added an isolated API-level scan-latency benchmark at `benchmarks/scan_latency.py`.
- Five-sample results: trusted allowlist median 4.46 ms; Layer 1 confidence gate median 1,127.68 ms; forced visual/CNN median 1,951.78 ms; unavailable visual fallback median 1,580.14 ms; cache hits approximately 1.2 ms.
- Reused one EfficientNet embedder per application, reducing forced visual steady-state latency by approximately 45% and removing repeated TensorFlow retracing warnings.
- Full suite passes: 66 tests.
- Shared-browser inspection issues fixed: full scan metadata retained in SQLite/Redis cache, actual scan feature inputs displayed, bot score/pipeline consistency, screenshot failure visibility, accurate worker package wording, and report invalidation when editing a target.
- Redis scan-cache front and Certspotter fallback processing are now implemented as approved CONSIDER items, with graceful local fallback when Redis is unavailable.

## Next Action After Confirmation
Next: diagnose scheme/input sensitivity and forced-visual score dilution before final threshold tuning. An external 82-page archived pilot now exists, but benign URL schemes are unknown and all forced-visual results are SUSPICIOUS, so it cannot certify detection accuracy. A larger independently labeled, scheme-known cohort and a fresh untouched test set are still needed. Add end-to-end validation, expand Layer 2 references, and complete documentation. Keep the dashboard as a thin test harness.

## Phase 7 checkpoint — 2026-12-30
- Separate offline study: `python -m training.phase7`; report and interpretation in `benchmarks/results/phase7/`.
- All 235,795 raw/prepared labels align; sampled feature parity is exact on 1,024 rows. Nine context features are constant zero in training; no evidence of useful learned context signals.
- Domain-disjoint partitions: train 142,508 / calibration 36,127 / validation 27,720 / untouched test 29,440. All pairwise registered-domain overlaps are zero.
- Validation proposed Layer 1-only SAFE <= 4 / PHISHING >= 39. Test legitimate-block rate 2.51%, phishing-to-SAFE rate 3.50% (fails declared 3% limit). No retuning on test; no production rollout.
- Production remains 30/70 with 5/95 confidence gates. Engine now reads configuration and includes decision policy in cache validity; legacy policy-less cache entries refresh automatically.
- No production model/reference/DB replacement and no target website fetches. Future-domain and full-pipeline claims require independently labeled, aligned capture evidence not present in the local CSVs.
- Full suite: **76 passed**.

## Archived evidence pilot — 2026-12-30
- Acquired LNU-Phish public full-snippet ZIP and verified publisher SHA-256 `9228db6d8ce2ffb9870ba3425003c8d79392b1ee416295bea1122709311986b0`.
- Actual archive: 99 records, 59 benign / 40 phishing. Excluded 16 known-training/reference-domain pages and 1 duplicate image, retaining 82 (49/33). Stable validation/pilot_test splits contain 38/44 pages.
- `python -m training.snapshot_corpus prepare` imports to ignored `training/datasets/lnu_phish/corpus-v2`; `replay` uses archived images and parsed HTML via the production decision engine with isolated SQLite and no live target visits.
- Added `analyse_screenshot` as a shared production visual path for byte-based evidence replay; existing live capture behavior is preserved.
- All 49 retained benign URLs omit schemes. HTTP assumptions are flagged and complete-case accuracy is withheld because the scheme-known subset has no benign records. Historical 2019 publisher labels are not current or newly independently verified labels.
- Diagnostic observations: gated mode flagged all benign records under that assumption; forced-visual mode produced SUSPICIOUS for all 82 pages. No cutoff changes or production rollout.
- See `benchmarks/results/phase7/SNAPSHOT_PILOT.md`, `snapshot_pilot.json` and `snapshot_pilot.png`. Full suite **83 passed**.

## Dataset Instructions
- PhiUSIIL official page: https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
- PhiUSIIL direct ZIP: https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip
- Expected extracted file: `training/datasets/PhiUSIIL_Phishing_URL_Dataset.csv`
- UCI Phishing Websites official page: https://archive.ics.uci.edu/dataset/327/phishing+websites
- UCI Phishing Websites direct ZIP: https://archive.ics.uci.edu/static/public/327/phishing+websites.zip
- UCI-327 has a separate 30-feature ARFF schema and is not silently mapped to the project's 22 URL features.
- ZIP archives are optional after extraction; the extracted CSV/ARFF files are sufficient for this workspace.
