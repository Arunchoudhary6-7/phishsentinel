# ✅ PhishSentinel — Task Checklist

> **Living document** — updated as work progresses  
> **Last Updated**: 2026-12-30
> **Reference**: [implementation_plan.md](./implementation_plan.md)

---

## Phase 0 — Project Bootstrap
- [x] Create initial folder structure
- [x] Write `requirements.txt`
- [x] Set up virtual environment
- [x] Write `app/config.py`
- [x] Write `app/__init__.py` (app factory)
- [x] Initialise SQLAlchemy models (3 tables)
- [x] Write `/health` endpoint
- [ ] Download Tranco top-1M list
- [x] Populate `data/brand_list.json`
- [x] Install Playwright + Chromium
- [ ] Set up Redis (Docker)

## Phase 1 — Layer 1: Feature Extraction
- [x] `utils/tranco.py` — Tranco rank lookup
- [x] `utils/whois_client.py` — async WHOIS wrapper
- [x] `layer1_xgboost/async_fetcher.py` — concurrent WHOIS + DNS + redirects boundary
- [x] `layer1_xgboost/feature_extractor.py` — all 22 features
  - [x] Structural F1–F8 (URL string parsing)
  - [x] Security F9–F16 (HTTPS, TLD, WHOIS, brand, redirects, Levenshtein, Tranco inputs)
  - [x] Content F17–F22 (DOM values accepted through page feature inputs)
- [x] `utils/dom_parser.py` — BeautifulSoup DOM parsing
- [x] Unit tests: `tests/test_layer1.py` (feature extraction)
- [x] Adapter tests: `tests/test_layer1_adapters.py`
- [x] External adapter tests: `tests/test_layer1_external_adapters.py`
- [x] Inspectable `POST /features` endpoint

## Phase 2 — Layer 1: Model Training
- [x] Download PhiUSIIL dataset (~235k URLs)
- [x] Download UCIML Phishing Websites dataset
- [x] Add PhiUSIIL URL/label normalization to the 22-feature project schema
- [x] Write `training/train_layer1.py` pipeline
  - [ ] Feature extraction pipeline (multiprocessing)
  - [x] XGBoost training
  - [x] Probability calibration (CalibratedClassifierCV isotonic)
  - [x] SHAP explainer generation
  - [x] Metrics: accuracy, F1, ROC-AUC, FPR
  - [x] Serialise model to `models/xgboost_calibrated.pkl` when a dataset is supplied
- [x] Write `training/evaluate_model.py`
- [x] Write `layer1_xgboost/classifier.py`
- [x] Write `layer1_xgboost/explainer.py`
- [x] Validate: ≥97% accuracy, ≤3% FPR
- [x] Pipeline tests: `tests/test_layer1_model.py`
- [x] Dataset preparation tests: `tests/test_dataset_preparation.py`
- [x] Prepare all 235,795 PhiUSIIL rows
- [x] Train and persist `models/xgboost_calibrated.pkl`
- [x] Validate production model metrics
- [x] Repair and verify prepared dataset row alignment
- [x] Run random-gap and domain-grouped overfitting audit
- [x] Generate `models/layer1_overfitting_audit.json`
- [x] Generate `models/layer1_evaluation.json`

## Phase 3 — Layer 3: Threat Database
- [x] `layer3_db/models.py` — SQLAlchemy ORM (3 tables)
- [x] `layer3_db/repository.py` — lookup, report, hard_override_check, db_score
- [x] `layer3_db/cache.py` — 24h TTL scan cache
- [x] Optional Redis scan-cache front with SQLite durable fallback
- [x] Wire `/report` endpoint
- [x] Wire `/stats` endpoint
- [x] Wire `/history` endpoint
- [x] Unit tests: `tests/test_layer3.py`

## Phase 4 — Layer 2: CNN Visual Similarity
- [x] `layer2_cnn/screenshot.py` — Playwright async capture (1280×720)
- [x] `layer2_cnn/phash_filter.py` — pHash Stage 1
- [x] `layer2_cnn/visual_similarity.py` — EfficientNetB0 embed + cosine distance boundary
- [ ] Finalise reference platform list (50 platforms)
- [x] `training/build_reference_db.py` — capture + embed configured trusted platforms
- [x] Save `models/reference_embeddings.pkl` (9 usable platforms)
- [x] Unit tests: `tests/test_layer2.py` (screenshot/pHash/embedding boundary)
- [x] Reference builder tests: `tests/test_reference_db.py`
- [x] Runtime reference loading and decision-engine wiring
- [x] Runtime wiring tests: `tests/test_layer2_runtime.py`
- [x] TensorFlow runtime status endpoint and dashboard indicator
- [x] Expose Layer 2 visual stage/match metadata in `/scan` and dashboard
- [x] Frontend direct visual-layer test control
- [x] Frontend cache-clear control for clean scan verification

## Phase 5 — Layer 4: CertStream Bot
- [x] `layer4_bot/brand_detector.py` — Levenshtein + keyword check
- [x] `layer4_bot/indicator_scorer.py` — 7-signal multi-score
- [x] `layer4_bot/certstream_listener.py` — event parsing, Certspotter polling, promotion boundary
- [x] Certspotter payload normalization and Layer 4 fallback processing job
- [x] `layer4_bot/certstream_listener.py` — bounded reconnecting WebSocket consumer
- [x] `celery_worker.py` — opt-in Celery app + task definition
- [x] APScheduler 60-min resweep job factory
- [x] `/bot/score` endpoint and dashboard verification control
- [x] `/bot/process` endpoint and dashboard full-pipeline control
- [x] `/bot/event` and `/bot/recent` endpoints
- [x] Dashboard bot activity display
- [x] Worker readiness reflected in `/runtime` and dashboard
- [x] Unit tests: `tests/test_layer4.py`
- [x] Listener tests: `tests/test_certstream_listener.py`

## Phase 6 — Decision Engine
- [x] `engine/decision_engine.py`
  - [x] Cache check step
  - [x] DB hard override step
  - [x] L1 XGBoost execution
  - [x] Confidence gate (skip L2 if L1 ≥ 95 or ≤ 5)
  - [x] L2 injection boundary when gate is open
  - [x] Weighted fusion formula
  - [x] Verdict assignment
  - [x] Result caching + response build
- [x] Wire `/scan` endpoint to Decision Engine
- [x] Integration test: `tests/test_engine.py`

## Phase 7 — Threshold Tuning
- [x] Audit raw/prepared label alignment and sampled training/runtime feature parity
- [x] Run a separate candidate Layer 1 study with domain-disjoint train/calibration/validation/test partitions
- [x] Plot held-out Layer 1 score distributions and record provisional validation-only threshold selection
- [x] Wire verdict/confidence thresholds to configuration and invalidate cache on decision-policy changes
- [x] Document failed candidate acceptance test and retain provisional production 30/70 defaults
- [x] Acquire checksum-verified external archived screenshot/context pilot and prepare provenance/partition manifest
- [x] Replay 82 external pilot pages through gated and forced-visual engine paths in isolated storage (diagnostic only)
- [ ] Diagnose scheme/input sensitivity and forced-visual score dilution with verified evidence before tuning
- [ ] Run full pipeline on held-out test set
- [ ] Plot full-pipeline score distributions (requires independently labeled aligned screenshot/context evidence)
- [ ] Identify final fusion verdict thresholds on validation and assess untouched test data
- [ ] Apply validated `config.py` thresholds (candidate Layer 1-only 4/39 failed test constraints; NOT deployed)
- [ ] Document final thresholds in `system_design.md`

## Phase 8 — Dashboard
- [x] Initial interactive dashboard shell
- [x] Manual URL scan form + 22-signal result panel
- [x] Single-click combined Layer 1 + Layer 2 analysis
- [ ] SHAP waterfall chart (Chart.js)
- [ ] Score gauge component
- [x] Threat DB stats panel
- [x] Recent threat report activity list
- [x] Layer 2 captured screenshot evidence panel
- [x] Compact visual-layer and cache-reset test controls

## Phase 9 — Chrome Extension
- [x] `manifest.json` (Manifest V3)
- [x] `background.js` — service worker, URL surveillance
- [x] Badge colour/text logic
- [x] `popup/popup.html + popup.js` — verdict display
- [x] "Report as Phishing" button
- [x] Local result caching (`chrome.storage.local`)
- [x] Extension structure test: `tests/test_extension.py`
- [x] Extension navigation review gate
- [x] SAFE verdict auto-allows navigation
- [x] Extension requests complete Layer 1 + Layer 2 scan
- [x] Manually validate extension navigation against the running Flask API

## Phase 10 — Testing & Integration
- [x] `tests/test_api.py` — core endpoint contracts
- [x] Rate limiting validation
- [x] Deterministic API scan integration coverage for fusion and cache behavior
- [ ] End-to-end test with validation URL set
- [x] Repeatable scan-latency benchmark (5 cold + 5 cache samples per case)
- [x] Reuse Layer 2 EfficientNet embedder across scans
- [ ] Final documentation pass

## Current Environment Checkpoint — 2026-11-19
- [x] Python 3.14.8 `.venv` recreated and dependencies installed
- [x] TensorFlow 2.22.0-rc0 imports successfully; native Windows CPU-only status confirmed
- [x] Playwright browser runtime installed
- [x] Full suite passing: 83 tests
- [x] Shared-browser regression verification: cached metadata, actual feature inputs, bot consistency, screenshot failure messaging, and truthful runtime labels
- [x] Chrome extension SAFE/SUSPICIOUS/PHISHING/API-unavailable flows manually validated
- [x] Layer 2 unavailable-score fallback repaired and regression-tested
- [x] Dashboard duplicate input markup repaired and browser-verified
