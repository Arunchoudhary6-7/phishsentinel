# 📋 Progress Log — Phishing Detection Project

> Running record of decisions, milestones, and important discussions.

---

## 2026-09-05

### 🚀 Project Kickoff
- Project initiated for a **Final Year Project** on phishing website detection
- Agent assigned as primary development assistant
- Tracking structure established:
  - `project_index.md` — master navigation hub
  - `progress_log.md` — this file, running decision log
  - Additional documents pending user input
- **Next Action**: Awaiting project Introduction from user

### 📥 Introduction Received — PhishSentinel
- System name confirmed: **PhishSentinel**
- Architecture: 4-layer hybrid (XGBoost + MobileNetV2 CNN + SQLite DB + CertStream Bot)
- Deployment: Flask REST API + Dashboard + Chrome Extension
- Decision Engine weights: ML 50% / CNN 30% / DB 20%
- Verdicts: SAFE / SUSPICIOUS / PHISHING (0–100% score)
- `introduction.md` created and documented
- Agent flagged 5 open questions/suggestions (see `introduction.md`)
- **Next Action**: Awaiting Objectives from user

### 📥 Objectives Received — 6 Objectives Documented
- O1: XGBoost URL Classifier (22 features, calibrated score) → Gap: URL obfuscation
- O2: MobileNetV2 visual detector (cosine distance, embedding store) → Gap: Visual cloning
- O3: SQLite collaborative threat repository → Gap: User isolation
- O4: CertStream domain surveillance bot → Gap: Reactive-only posture
- O5: Weighted Decision Engine (50/30/20) → Gap: Single-signal imprecision
- O6: Flask API + Dashboard + Chrome Extension → Deployment/accessibility
- All 5 literature gaps confirmed and mapped to objectives
- `objectives.md` created and documented
- Agent flagged 5 key technical nuances + 5 items to track
- **Next Action**: Awaiting System Design from user

### ✅ All Agent Proposals Approved — Objectives Updated to v2
- **proposals.md** approved in full by user
- **objectives.md** rewritten to v2 — all enhancements folded in:
  - L1: Added Platt calibration, SHAP explainability, async WHOIS/DNS
  - L2: EfficientNetB0 replaces MobileNetV2; pHash pre-filter added; Playwright replaces Selenium
  - L3: Trust-tiered entries (CONFIRMED / COMMUNITY / BOT_DETECTED); DB hard override rule
  - L4: Levenshtein brand detection + 7-signal multi-score phishing indicator system; Certspotter fallback
  - Engine: Confidence-gated processing (skip L2 for high-confidence L1 results)
  - Deploy: 24h URL result caching + Flask-Limiter rate limiting
- Technology stack table added to objectives.md
- **Next Action**: Awaiting System Design from user

### 📥 System Design Received & Documented
- All 22 URL features now enumerated across 3 categories (Structural 8 / Security 8 / Content 6)
- Layer 4 confirmed to use APScheduler (60 min) + Celery + Redis for queue processing
- Layer 3 DB schema was missing from brief — designed and added with trust tiers
- All approved enhancements applied and discrepancy log created (12 differences documented)
- 5 open items identified for resolution (thresholds, platform list, Alexa rank, WHOIS lib)
- **Notable finding**: Alexa rank (feature #16) — Alexa API is deprecated; Tranco/Majestic Million flagged as replacement
- `system_design.md` created — authoritative enhanced design documented
- **Next Action**: Ready to create Implementation Plan on user signal

---

<!-- Template for future entries:
## YYYY-MM-DD

### [Milestone/Decision Title]
- Details
- Decisions made
- Open questions
-->

## 2026-09-07

### ✅ Phase 0 Bootstrap Started
- Confirmed implementation root: active workspace `c:\Users\TUF DASH 15\Desktop\project`
- Confirmed the enhanced proposals are approved and authoritative.
- Added the initial Flask app factory, configuration, SQLite models for `phishing_urls`, `scan_cache`, and `bot_detections`, and `/health` endpoint.
- Added pinned Phase 0 dependencies and a focused health test.
- Added the planned top-level source directories, shared brand catalog, and repository `.gitignore`.
- Validation: `python -m pytest tests/test_health.py -q` → 1 passed; full current suite → 1 passed.
- **Next Action**: Complete remaining Phase 0 bootstrap items, then implement the Layer 3 repository and cache.

### ✅ Phase 3 Layer 3 Repository Slice
- Implemented trust-tiered repository operations with COMMUNITY, BOT_DETECTED, and CONFIRMED precedence.
- Implemented confirmed-entry hard override checks and database score weights.
- Implemented 24-hour scan cache with JSON layer-score serialization, expiry removal, and purge support.
- Wired `/report`, `/stats`, and `/history` endpoints.
- Validation: focused Layer 3 suite → 3 passed; full current suite → 4 passed.
- **Next Action**: Begin Phase 1 Layer 1 feature extraction.

### ✅ Phase 1 Layer 1 Feature Extraction Slice
- Implemented deterministic extraction for all 22 model features.
- Added safe defaults and explicit inputs for WHOIS age, redirects, Tranco rank, and DOM-derived values.
- Added `POST /features` for inspecting extracted values before model training is available.
- Validation: focused Layer 1 suite → 4 passed; full current suite → 8 passed.
- Live smoke test: `/health` returned `db=connected`; `/features` returned 22 values for `http://paypa1-secure.xyz/login`.
- **Review URL**: `http://127.0.0.1:5000/health`
- **Next Action**: Add network/page adapters, then train and calibrate Layer 1.

### ✅ Interactive Dashboard Checkpoint
- Added the first visible frontend at `/` with URL inspection, 22-signal breakdown, collective-memory stats, threat reporting, and recent report history.
- Added responsive styling and a focused command-center visual language using the existing Flask API.
- Live validation: dashboard HTML/CSS/JS loaded successfully; `/features` returned 22 signals; `/report` returned `reported`.
- **Review URL**: `http://127.0.0.1:5000/`
- **Next Action**: Collect UI feedback, then continue with asynchronous Layer 1 signal adapters.

### ✅ Layer 1 Enrichment Adapters
- Added BeautifulSoup parsing for external links, login forms, external favicons, popup markers, iframes, and right-click protection.
- Added concurrent async coordination for page fetch, DNS resolution, and WHOIS-compatible lookups through injectable functions.
- Added failure-safe behavior so unavailable network services preserve a complete 22-feature output with neutral defaults.
- Installed the declared `beautifulsoup4` and `lxml` dependencies required by the parser.
- Validation: focused adapter suite → 3 passed; full current suite → 11 passed; editor diagnostics → no errors.
- **Next Action**: Implement concrete Tranco and WHOIS adapters, then begin model training and calibration.

### ✅ Layer 1 External Signal Adapters
- Added `TrancoRankLoader` for local CSV rank loading with normalized domain lookup.
- Added lazy WHOIS creation-date parsing and asynchronous age calculation, with safe fallback when `whoisit` is unavailable or lookup fails.
- Integrated Tranco rank and WHOIS age into the async URL context coordinator.
- Validation: external adapter suite → 3 passed; full current suite → 14 passed; editor diagnostics → no errors.
- **Next Action**: Begin Layer 1 XGBoost training, probability calibration, and SHAP output.

### ✅ Layer 1 Model Pipeline
- Added CSV contract validation for all 22 feature columns plus `label`.
- Added XGBoost training with isotonic probability calibration and evaluation metrics for accuracy, precision, recall, F1, ROC-AUC, and false-positive rate.
- Added persisted `URLClassifier` and SHAP-backed `URLExplainer` wrappers.
- Added model pipeline tests using synthetic data strictly for mechanics; production dataset performance is not yet measured.
- Validation: focused model suite → 2 passed; full current suite → 16 passed; editor diagnostics → no errors.
- **Open Dependency**: PhiUSIIL and UCIML datasets still need to be supplied before production training and target-metric validation.
- **Next Action**: Add datasets/evaluation, then connect the trained classifier to the decision engine.

### ✅ Decision Engine Integration
- Added confidence-gated orchestration for cache lookup, confirmed DB hard override, Layer 1 prediction, optional Layer 2 injection, weighted fusion, verdict assignment, and transparent processing paths.
- Added `/scan` endpoint with explicit `MODEL_UNAVAILABLE` response until a production classifier artifact is loaded.
- Added tests for confirmed overrides, high-confidence gating, cache hits, weighted fusion, and missing-model behavior.
- Validation: focused engine suite → 4 passed; full current suite → 20 passed; editor diagnostics → no errors.
- **Next Action**: Add production datasets, train/evaluate the real Layer 1 artifact, and wire model loading into the runtime.

### ✅ Dataset Preparation Boundary
- Verified official UCI sources for PhiUSIIL (dataset 967) and Phishing Websites (dataset 327).
- Added `training/prepare_phiusiil.py` to convert PhiUSIIL URL/label rows into the project's 22-feature CSV schema.
- Correctly inverted PhiUSIIL labels: official `1 = legitimate`, `0 = phishing`; project `1 = phishing`.
- Added automatic model loading from `models/xgboost_calibrated.pkl` when present.
- Validation: dataset preparation test passed; full current suite → 21 passed; editor diagnostics → no errors.
- **User Action**: Download and extract the official datasets using the links in `session_context.md` into `training/datasets`.
- **Next Action**: Prepare the PhiUSIIL CSV, train the real artifact, and evaluate it before enabling production `/scan` predictions.

### ✅ Production Layer 1 Model Trained
- Verified extracted datasets: PhiUSIIL CSV with 235,795 rows and UCI-327 ARFF benchmark files.
- Prepared all PhiUSIIL rows into `training/datasets/phiusiil_layer1_features.csv`.
- Trained and persisted `models/xgboost_calibrated.pkl`.
- Held-out metrics: accuracy 99.47%, precision 99.91%, recall 98.86%, F1 99.38%, ROC-AUC 99.72%, FPR 0.065%.
- Restarted the API with runtime model loading enabled.
- Live smoke test: Google → SAFE 0.37; lookalike `.xyz` URL → PHISHING 100; repeated Google scan → cache hit; SHAP returned 5 contributions.
- ZIP files are not required after extraction.
- **Next Action**: Add formal evaluation reporting, then begin Layer 2 visual similarity detection.

### ✅ GPU Capability Assessment
- Confirmed the RTX 3050 Laptop GPU is visible through NVIDIA driver 591.74 with CUDA 13.1 reported.
- Confirmed a minimal XGBoost `device='cuda'` fit works, with a CPU-input/device-mismatch warning.
- Decision: keep the validated Layer 1 artifact unchanged; prioritize GPU use for EfficientNetB0 Layer 2, where convolutional inference benefits substantially more.
- Native Windows TensorFlow/PyTorch GPU support is not currently installed; use WSL2 CUDA or evaluate DirectML before Layer 2 setup.

### ✅ Local Setup Guide
- Added `instruction.md` with reproducible Windows PowerShell commands for `.venv` creation, staged dependency installation, testing, API/dashboard execution, dataset preparation, model training, GPU checks, and troubleshooting.
- **User Action**: Create and activate `.venv`, install the current backend dependencies, and run `python -m pytest -q` from the project root.
- **Next Action**: Continue only after the user confirms their local setup works, then add formal evaluation reporting and Layer 2 GPU planning.

### ✅ Formal Layer 1 Evaluation
- Added `training/evaluate_model.py` with reproducible fixed-split metrics and confusion-matrix reporting.
- Generated `models/layer1_evaluation.json` from 58,949 held-out rows.
- Retrained `models/xgboost_calibrated.pkl` inside the project `.venv` after detecting that the earlier artifact had been serialized under a different scikit-learn version.
- Final `.venv` metrics: accuracy 99.469%, precision 99.904%, recall 98.855%, F1 99.377%, ROC-AUC 99.714%, FPR 0.0712%.
- Confusion matrix: TN 33,689; FP 24; FN 289; TP 24,947.
- Validation: full `.venv` suite → 22 passed.
- **Next Action**: Begin Layer 2 screenshot capture and pHash filtering, then plan GPU-enabled EfficientNetB0 support.

### ✅ Conservative Community Consensus Policy
- Restricted `/report` to URLs with a cached server-side `PHISHING` verdict; safe and unscanned URLs are rejected.
- Added required `X-Device-ID` reporter identity, one report per device per URL, and three-distinct-device promotion to `CONFIRMED`.
- Added `recommended_action` to scan responses: `BLOCK` for PHISHING, `ALERT` for SUSPICIOUS, and `ALLOW` for SAFE.
- Validation: focused Layer 3 reporting suite → 4 passed; full current suite → 23 passed.
- **Design note**: automatic local blocking is appropriate for a confirmed/high-confidence result; automatic global reporting of every detection should remain gated to avoid false-positive or malicious report amplification.

### ✅ Layer 2 Screenshot and pHash Boundary
- Installed Playwright 1.45.0, imagehash 4.3.1, and Pillow 10.4.0 in `.venv`.
- Installed Playwright Chromium 127.0.6533.17.
- Added async 1280×720 screenshot capture with failure-safe `None` results.
- Added pHash matching for trusted reference hashes stored as hash objects, hex strings, or PNG bytes.
- Live smoke test: local data-page screenshot produced 7,272 bytes.
- Validation: focused Layer 2 suite → 3 passed; full current suite → 26 passed; editor diagnostics → no errors.
- **Next Action**: Add EfficientNetB0 embedding/cosine similarity and choose the supported GPU runtime.

### ✅ Layer 2 EfficientNet Boundary
- Added lazy EfficientNetB0 feature extraction with 224x224 preprocessing and cosine similarity scoring.
- Added explicit `cnn_unavailable` behavior when TensorFlow is not installed.
- Added `data/reference_platforms.json` and `training/build_reference_db.py` for trusted screenshot fingerprints.
- Current reference starter set contains 10 platforms; target remains approximately 50.
- Validation: focused Layer 2/reference suite → 6 passed; full current suite → 29 passed; editor diagnostics → no errors.
- **Next Action**: Install a supported TensorFlow GPU runtime, build `models/reference_embeddings.pkl`, and connect the visual analyser to the decision engine.

### ✅ Backend State Reflected in Testing Dashboard
- Added a browser-visible scan verification panel showing verdict, threat score, recommended action, per-layer scores, SHAP count, cache state, and processing path.
- Gated the frontend report button so it is enabled only after the server returns a `PHISHING` scan verdict; safe and unscanned URLs cannot be reported from the UI.
- Validation: full current suite → 29 passed; dashboard HTML smoke check → status 200 with scan panel and gated report control.
- **Next Action**: Restart the Flask server when reviewing these dashboard changes, then continue TensorFlow runtime setup and Layer 2 integration.

### ✅ Layer 2 Runtime Wiring
- Added automatic loading of `models/reference_embeddings.pkl` through `L2_REFERENCE_PATH`.
- Connected the loaded visual analyzer to the decision engine; absent artifacts remain an explicit unavailable path.
- Validation: focused runtime suite → 2 passed; full current suite → 31 passed; editor diagnostics → no errors.
- **Next Action**: Configure TensorFlow GPU support, build the reference artifact, and verify Layer 2 results through the dashboard scan panel.

### ✅ TensorFlow CPU Runtime and Reference Artifact
- Installed TensorFlow 2.17 in `.venv`; native Windows exposes CPU only because WSL2 is not installed.
- Verified EfficientNetB0 loads successfully with 4,049,571 parameters.
- Built `models/reference_embeddings.pkl` with 9 usable trusted platforms; one unavailable target was skipped.
- Added `/runtime` readiness endpoint and dashboard runtime status indicator.
- Live verified on port 5001: TensorFlow available, device `/physical_device:CPU:0`, Layer 1 model ready, Layer 2 references ready.
- Validation: full current suite → 32 passed; editor diagnostics → no errors.
- **Next Action**: Expand reference coverage and exercise ambiguous scans through the dashboard; WSL2 remains optional for CUDA acceleration.

### ✅ Layer 2 Results Visible in Frontend
- Preserved `visual_analysis` metadata in `/scan`, including stage, CNN score, and matched trusted platform.
- Dashboard now displays the visual stage/match alongside layer scores, cache state, SHAP count, and processing path.
- Removed a duplicate dashboard boot function that was overwriting runtime-status initialization.
- Validation: focused engine suite → 4 passed; full current suite → 32 passed; editor diagnostics → no errors.
- **Next Action**: Expand trusted references and exercise ambiguous URLs through the port-5001 dashboard.

### ✅ Layer 4 Domain Scoring Slice
- Added Levenshtein brand-lookalike detection against the shared brand list.
- Added seven-signal scoring: brand lookalike, brand subdomain, excessive hyphens, new domain, IDN/homograph, entropy, and suspicious TLD.
- Added `/bot/score` endpoint and dashboard bot signal check control with threshold/indicator output.
- Validation: focused Layer 4 suite → 3 passed; full current suite → 35 passed; dashboard smoke check → status 200 with bot control; editor diagnostics → no errors.
- **Next Action**: Implement CertStream/Certspotter listener and promote confirmed bot detections into Layer 3.

### ✅ Live Certificate Surveillance Boundary
- Added bounded reconnecting async CertStream WebSocket consumer with injected lifecycle and event handler.
- Added `/bot/event` for testable CertStream event ingestion and `/bot/recent` for persisted activity retrieval.
- Added recent bot activity rendering in the testing dashboard.
- Listener remains opt-in; Flask startup does not open a persistent external WebSocket.
- Validation: focused listener suite → 4 passed; full current suite → 39 passed; editor diagnostics → no errors.
- **Next Action**: Add Celery/APScheduler worker execution and optional scheduled fallback polling.

### ✅ Background Worker Integration Boundary
- Added `celery_worker.py` with an explicit Celery app factory and `process_bot_domain` task.
- Added APScheduler resweep and Certspotter fallback job factories; jobs are created but not started implicitly.
- Added Celery/APScheduler availability to `/runtime` and the dashboard runtime indicator.
- Validation: focused worker suite → 3 passed; full current suite → 42 passed; editor diagnostics → no errors.
- **Progress Assessment**: Core detection layers, model, decision engine, reporting policy, visual verification, bot scoring, event ingestion, and worker boundaries are implemented in the intended bottom-up order. Remaining work is live worker deployment, broader reference coverage, final integration evaluation, and extension packaging.
- **Next Action**: Install/configure Redis and worker dependencies only when live background processing is needed, then complete integration tests and Chrome extension support.

### ✅ Direct Frontend Layer Verification
- Added `Run visual layer` control calling `/visual/analyze` to independently exercise screenshot, pHash, and EfficientNet stages.
- Added `Clear cached result` control calling `/cache/clear` so repeated scans can be verified without stale results.
- Added frontend control test coverage and hardened the cache to default to 24 hours in lightweight configurations.
- Validation: focused frontend controls → 1 passed; full current suite → 43 passed.
- **Next Action**: Use the dashboard to verify Layer 2 with a fresh URL, then continue final integration and extension work.

### ✅ Chrome Extension Basic Harness
- Added Manifest V3 extension files with `webNavigation` URL scanning and `storage` permissions.
- Added service-worker badges from `recommended_action`: block, alert, or allow.
- Added popup verdict, score, layer breakdown, and scan-gated report action.
- Added local result/device caching through `chrome.storage.local`.
- Validation: extension structure suite → 1 passed; full current suite → 44 passed.
- **Next Action**: Load the extension in Chrome/Brave and manually verify navigation scanning against the port-5001 API.

### ✅ Layer 1 Overfitting and Leakage Audit
- Found and repaired a stale prepared feature file containing 223,997 rows instead of the full 235,795 source rows.
- Retrained the model and regenerated the evaluation artifact from the corrected dataset.
- Added `training/audit_overfitting.py` and generated `models/layer1_overfitting_audit.json`.
- Random train/test accuracy gap: 0.0288 percentage points.
- Domain-grouped holdout: zero train/test domain overlap; accuracy 99.520%, precision 99.899%, recall 98.973%, F1 99.434%, ROC-AUC 99.767%.
- Conclusion: no evidence of classic overfitting from these checks. Remaining risk is temporal drift and dataset representativeness, not train/test memorization.
- Validation: focused audit test → 1 passed; full current suite → 45 passed.

### ✅ Dashboard Polish and Layer 2 Visual Evidence
- Added `/visual/screenshot` returning a captured PNG as a data URL for the testing dashboard.
- Added a `VISUAL EVIDENCE / Captured page` panel showing the actual Playwright screenshot with capturing/captured/unavailable states.
- Kept the dashboard restrained and verification-focused: evidence, status, and controls are colocated with the scan result.
- Browser test on port 5001 confirmed a real screenshot rendered and Layer 2 returned `cnn · score 18.13`.
- Used public-sector data-visualization guidance as subtle inspiration for hierarchy, restrained status color, and evidence-first presentation.
- Validation: final full suite → 50 passed; editor diagnostics → no errors.

### ✅ Unified Scan Workflow and Extension Review Gate
- Dashboard Analyze now runs feature extraction, Layer 1, forced Layer 2, and screenshot evidence in one action.
- Added `force_visual` engine/API regression coverage.
- Removed the separate visual-layer dashboard action; cache clearing remains available for clean retests.
- Added extension navigation review page with explicit Visit anyway and Cancel choices.
- **Limitation**: Manifest V3 cannot guarantee a synchronous remote verdict before the browser begins a network navigation; the review page provides the practical user-choice gate after interception and before continuing the tab destination.
- Validation: full current suite → 51 passed; live browser test confirmed combined analysis and captured evidence.

### ✅ Safe Navigation and GPU Assessment
- Extension now requests the complete Layer 1 + Layer 2 scan and automatically continues only when the final verdict is `SAFE`.
- `SUSPICIOUS` and `PHISHING` destinations remain in the review page with explicit Visit anyway/Cancel choices.
- Verified current native Windows TensorFlow sees CPU only; WSL2 CUDA is a viable future accelerator for EfficientNet inference, not Playwright capture.
- Added GPU setup guidance to `instruction.md`.
- Validation: extension gate test → 1 passed; full current suite → 52 passed.

### ✅ YouTube False-Positive Diagnosis and Correction
- Confirmed the screenshot’s `PHISHING/BLOCK` result was initially a stale cache hit, then reproduced the issue after cache clearing as a Layer 1 model false positive.
- SHAP identified `slash_count` as the dominant contributor; the feature was counting a root-only `/` as a phishing path signal.
- Corrected path handling, regenerated the full 235,795-row feature dataset, and retrained the model.
- Added exact trusted-root handling for known first-party domains and placed it before cache reads while keeping confirmed DB threats highest priority.
- Fresh verification: `https://www.youtube.com/` → SAFE, score 0, ALLOW, trusted-domain processing path.
- Validation: trusted-domain suite → 3 passed; full current suite → 49 passed.

### ✅ Layer 4 Certificate Promotion Boundary
- Added CertStream event domain extraction and async Certspotter JSON polling helper.
- Added scan-gated bot persistence into `bot_detections` and Layer 3 `BOT_DETECTED` entries.
- Added `/bot/process` with explicit `MODEL_UNAVAILABLE` handling.
- Added dashboard full bot-pipeline control beside the indicator scorer.
- Validation: focused listener suite → 3 passed; full current suite → 38 passed; editor diagnostics → no errors.
- **Next Action**: Add the live CertStream WebSocket loop, fallback scheduling, and bot activity display in the dashboard.

## 2026-11-03

### ✅ Python 3.14 Environment Rebuild and Final Validation
- Recreated `.venv` with Python 3.14.8 after the global interpreter changed from Python 3.12.
- Updated `requirements.txt` and `instruction.md` for the verified Python 3.14 dependency set.
- Installed TensorFlow 2.22.0-rc0, Playwright Chromium, headless shell, FFmpeg, and supporting browser binaries.
- Verified the existing model loads and `/runtime` reports TensorFlow, Layer 1, Layer 2 references, Celery, and APScheduler available.
- Native Windows TensorFlow exposes CPU only; WSL2 remains the GPU path for EfficientNet inference.
- Updated optional worker tests to cover both installed and missing dependency branches.
- Validation: `pip check` passed; full suite → 52 passed.
- **Next Action**: Manually validate the Chrome extension against the running API, then add API/end-to-end integration coverage.

### ✅ Chrome Extension Port and Stuck-State Repair
- Diagnosed the warning page stuck on `Scanning before visit...`: the extension was hard-coded to port 5001 while the active Flask server was healthy on port 5000.
- Added API fallback across ports 5000 and 5001 for scans and reports.
- Added a terminal `SCAN UNAVAILABLE` warning-page state with an explicit Visit anyway choice when both API ports fail.
- Added regression assertions for port fallback and warning error rendering.
- Live validation: port 5000 `/health` and `/scan` returned successfully; extension-focused tests → 2 passed; full suite → 52 passed.
- **Next Action**: Reload the unpacked extension in Chrome and manually verify SAFE, SUSPICIOUS, PHISHING, and API-unavailable navigation flows.

### ✅ API Integration and Rate-Limit Coverage
- Added `tests/test_api.py` covering invalid payloads, runtime readiness, unavailable model responses, visual-layer availability, bot endpoint contracts, and rate-limit enforcement.
- Activated Flask-Limiter in the app factory with per-app configuration isolation.
- Development rate-limit storage is explicitly `memory://`; production can provide `RATELIMIT_STORAGE_URI` for Redis-backed limits.
- Validation: API-focused suite → 4 passed; full suite → 56 passed.
- **Next Action**: Complete manual extension verdict-flow validation, then benchmark scan latency and tune verdict thresholds.

## 2026-11-19

### ✅ Chrome Extension Validation Completed
- Manually validated the unpacked Chrome extension against the running Flask API.
- Confirmed SAFE navigation continues automatically, while SUSPICIOUS and PHISHING results use the review page with Visit anyway/Cancel choices.
- Confirmed the API-unavailable warning state and port fallback behavior.
- Controlled live cases: `https://www.google.com` → SAFE/ALLOW; `https://secure-login.example.com/account` → SUSPICIOUS/ALERT; `https://paypa1-secure.xyz/login` → PHISHING/BLOCK.

### ✅ API Integration and Performance Baseline
- Added deterministic `/scan` integration coverage for fused Layer 1 + Layer 2 responses, visual metadata, and cache-hit behavior.
- Validation: API integration test → 5 passed; full suite → 57 passed before the subsequent dashboard repair.
- Initial live latency baseline: trusted SAFE path ≈ 12 ms; forced visual scans ≈ 1.6–2.3 s on native Windows CPU.

### ✅ Unavailable Layer 2 Scoring Repair
- Found that forced visual scans treated unavailable CNN evidence as a score of zero, incorrectly lowering a strong Layer 1 phishing result from 100 to 50.
- Updated the decision engine to preserve the available Layer 1 score and append `L2_unavailable_fallback` when Layer 2 is unavailable.
- Live verification: forced visual phishing case now returns `PHISHING`, `100`, `BLOCK` with explicit fallback processing metadata.
- Added regression coverage; full suite → 58 passed.

### ✅ Dashboard Duplicate Input Repair
- Removed stray duplicate dashboard input/action markup that caused the page script to control the wrong URL field.
- Restored the cache-clear control inside the single valid scan form.
- Restarted Flask and verified the integrated browser now renders one target field and one Analyze action.
- Live dashboard verification: the single field correctly produced `SUSPICIOUS (43.57)` for the controlled example-domain case.
- Final validation: focused frontend tests → 2 passed; full suite → 58 passed.

### Current Next Actions
- Tune SAFE/SUSPICIOUS/PHISHING thresholds using held-out and future-domain evaluation.
- Add a true automated end-to-end validation test with configured URLs.
- Expand Layer 2 references from 9 usable platforms toward the design target of approximately 50.
- Complete final documentation cleanup; Redis/live worker deployment remains optional.

## 2026-12-28

### Dashboard Inspection Repairs
- Reproduced and repaired cache-hit loss of recommended action, SHAP explanations, visual metadata, and feature inputs. Versioned full-response envelopes use the existing SQLite text column; legacy entries remain readable and are refreshed by scans without dropping tables.
- Forced-visual scans no longer reuse confidence-gated cache entries that never ran Layer 2.
- Dashboard feature panel now displays the actual enriched inputs from `/scan`, including cache hits. Trusted-domain and confirmed-threat shortcuts explicitly state that feature inference was skipped.
- Removed the fabricated two-day domain age from the bot Score request; both bot controls use the same inputs and render current scoring details.
- Restored screenshot loading/failure messages after prior successful captures, guarded against stale scan responses, and disabled reporting when the target field changes.
- Runtime text identifies installed worker packages and unmonitored activity rather than claiming running workers; Redis configuration is shown separately.
- Restarted the development API using the VS Code local-dashboard task. Browser verification passed for fresh/cached scans, consistent bot scores, capture success followed by failure, and SAFE report gating. No community reports were submitted.
- Full regression suite: **66 passed**; changed Python and JavaScript files have no editor diagnostics.

### Session Handover and Proposal Approval
- Recovered the prior VS Code Copilot session `9a5b0c18-58ad-48b7-950b-a38f8427882f` and reviewed its transcript plus all project-context documents.
- Continued work in the clean Git branch `development/luna-continuation`; `main` remains the preserved baseline.
- Confirmed the active workspace is `c:\Users\TUF DASH 15\Desktop\phishsentinel` after the folder rename from `project`.
- The user approved every proposal tagged **ADOPT** or **CONSIDER** in `proposals.md`; **OPTIONAL** items remain deferred.

### ✅ Repeatable Scan-Latency Benchmark and Layer 2 Reuse Optimization
- Added `benchmarks/scan_latency.py`, an API-level benchmark using isolated temporary SQLite storage.
- Measured five cold samples and five cache-hit samples for trusted, Layer 1 confidence-gated, forced-visual, and unavailable-visual fallback paths.
- Native Windows runtime: TensorFlow available, `/physical_device:CPU:0` only, Layer 1 model and Layer 2 references ready.
- Steady-state results after optimization: trusted allowlist median **4.46 ms**; Layer 1 confidence gate median **1,127.68 ms**; forced visual/CNN median **1,951.78 ms**; unavailable visual fallback median **1,580.14 ms**; cache hits approximately **1.2 ms**.
- Reused one `EfficientNetEmbedder` per application instead of constructing the model for every scan. Forced visual median improved from approximately **3.55 s** to **1.95 s** (about **45% faster**), and repeated TensorFlow retracing warnings disappeared.
- Added regression coverage for embedder reuse in `tests/test_layer2_runtime.py`.
- Full validation: **59 tests passed**.
- Benchmark report: `benchmarks/results/scan_latency_2026-12-28.json`.

### Approved Redis and Certspotter Fallback Work
- Added an optional Redis front cache for scan results with short connection timeouts and fail-open behavior; SQLite remains the durable source of truth.
- Added runtime readiness fields for Redis package availability and Redis cache configuration.
- Added Certspotter certificate payload normalization, Layer 4 processing, and a processing-job factory for fallback scheduling.
- Added regression tests for Redis cache hits, Certspotter parsing, fallback promotion, and job wiring.
- Focused validation: Layer 3, Layer 4, and worker tests passed.
- Full validation after the approved proposal work: **64 tests passed**.

## 2026-12-30 — Phase 7 audit and threshold study

- Started Phase 7 on `development/luna-continuation` with `training/phase7.py`.
- Audited all 235,795 raw/prepared labels and checked 1,024 seeded rows against the current feature extractor: zero sampled feature mismatches. Nine context features are constant zero; their live enrichment is not validated by URL-only training metrics.
- Trained a separate in-memory candidate with registered-domain-disjoint train/calibration/validation/test partitions (142,508 / 36,127 / 27,720 / 29,440 rows). Calibration freezes the fitted XGBoost model. All six pairwise domain overlaps are zero.
- Selected Layer 1-only 4/39 boundaries on validation under an explicit 3% legitimate-block / 3% phishing-safe study policy. Untouched test: legitimate-block rate 2.51%, phishing-safe rate 3.50%, ROC-AUC 0.97319, Brier 0.04984. The candidate fails the phishing-safe limit; it is not deployed and test scores were not used to retune it.
- Saved source hashes, environment versions, partition fingerprints, audit, three-way confusion matrices and interpretation in `benchmarks/results/phase7/`, with a standalone score-distribution PNG.
- Repaired engine threshold configuration: verdict bounds and confidence gates now read configuration; cache reuse requires matching decision policy. Existing production defaults stay 30/70 and 5/95. No production model/reference/DB replacement and no target website fetches.
- Full suite **76 passed**; editor diagnostics clean. Added domain leakage, invalid-input, threshold boundary, legacy-policy/cache and configured-gate regressions.
- Full-pipeline and future-domain validation remain open: the local historical CSVs lack independently verified aligned screenshots/context snapshots and capture timestamps. See the study README for the evidence contract; do not substitute fabricated visual scores or call this a full-fusion evaluation.

### External archived screenshot/context pilot
- Found LNU-Phish public full-snippet source at https://lnu-phish.github.io/ and acquired its bounded ~53 MB archive. SHA-256 exactly matches the publisher value; no live archived phishing targets were visited.
- Built `training/snapshot_corpus.py`: checksum-pinned import, publisher label mapping, immutable manifest, original capture timestamps, source/asset/HTML hashes, training/reference domain exclusions, duplicate image removal and stable domain partitions.
- The archive contains 99 records rather than the documented 100. Retained 82 (49 benign, 33 phishing) after excluding 16 known domains and 1 duplicate screenshot.
- A first raw-HTML import hit a Windows read error; the valid corpus-v2 keeps HTML in the source ZIP and parses it without execution. No security settings were changed. Optional `pyzipper==0.3.6` archive reader installed only in the project venv and recorded in `training/requirements-snapshots.txt`.
- Replayed both gated and forced-visual modes through the production decision engine with in-memory SQLite and a shared byte-based visual analysis function. Stored pilot metrics/paths and plot under `benchmarks/results/phase7/`.
- Source limitation: all 49 retained benign URLs lack schemes. Explicit HTTP assumptions are recorded, source label verification times are not fabricated, and complete-case accuracy is withheld for the single-class known-scheme subset.
- Diagnostic finding: forced visual yields SUSPICIOUS on all 82 pages, while gated behavior flags all benign pages under the scheme assumption. This is a model-input/fusion investigation, not a threshold-tuning success. Defaults and production artifacts remain unchanged.
- Full suite **83 passed**. Pilot README documents reproducibility, caveats and the next priority: scheme/input sensitivity and fusion score dilution with verified evidence, followed by a larger fresh holdout cohort.

### Current Next Actions
- Build an independently labeled screenshot/context cohort, then tune full-fusion thresholds on validation and assess an untouched (ideally temporal) test cohort. Do not retune on the inspected Phase 7 test set.
- Add a true automated end-to-end validation test with configured URLs.
- Expand Layer 2 references from 9 usable platforms toward the design target of approximately 50.
- Complete final documentation cleanup; Redis/live worker deployment remains optional.
