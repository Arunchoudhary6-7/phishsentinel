# 🗺️ PhishSentinel — Implementation Plan

> **Document Type**: Implementation Plan  
> **Version**: 1.0  
> **Last Updated**: 2026-09-05  
> **Status**: 🟢 Approved — Ready for Execution  
> **References**: [system_design.md](./system_design.md) · [objectives.md](./objectives.md)

---

## Development Philosophy

> **Principle**: Build bottom-up. Each phase produces a testable, runnable deliverable before the next phase begins. No phase depends on an incomplete prior phase.

**Phase order rationale**:
- Layer 1 first — most self-contained, has public training data, can be trained offline
- Layer 3 before Layer 2/4 — database must exist before anything writes to it
- Layer 2 after Layer 3 — CNN results can be cached in DB
- Layer 4 after Layer 3 — bot feeds the DB
- Decision Engine after all layers — integrates all scored outputs
- Dashboard & Extension last — depends on a complete, stable API

---

## 📁 Project Folder Structure

```
phishsentinel/
│
├── app/                            # Core Flask application
│   ├── __init__.py                 # App factory, extensions init
│   ├── config.py                   # Environment config (dev/prod)
│   │
│   ├── api/                        # REST API layer
│   │   ├── __init__.py
│   │   ├── routes.py               # /scan, /report, /stats, /history, /health
│   │   └── middleware.py           # Rate limiting, request validation
│   │
│   ├── layers/
│   │   ├── layer1_xgboost/
│   │   │   ├── __init__.py
│   │   │   ├── feature_extractor.py    # Extracts all 22 features
│   │   │   ├── async_fetcher.py        # Async WHOIS + DNS + redirect calls
│   │   │   ├── classifier.py           # Loads calibrated XGBoost, runs predict
│   │   │   └── explainer.py            # SHAP TreeExplainer, formats output
│   │   │
│   │   ├── layer2_cnn/
│   │   │   ├── __init__.py
│   │   │   ├── screenshot.py           # Playwright headless capture
│   │   │   ├── phash_filter.py         # pHash pre-filter (Stage 1)
│   │   │   └── visual_similarity.py    # EfficientNetB0 embed + cosine distance
│   │   │
│   │   ├── layer3_db/
│   │   │   ├── __init__.py
│   │   │   ├── models.py               # SQLite table definitions (SQLAlchemy)
│   │   │   ├── repository.py           # DB read/write/override logic
│   │   │   └── cache.py                # Scan result cache (24h TTL)
│   │   │
│   │   └── layer4_bot/
│   │       ├── __init__.py
│   │       ├── certstream_listener.py  # WebSocket feed + Certspotter fallback
│   │       ├── indicator_scorer.py     # 7-signal multi-score phishing detector
│   │       └── brand_detector.py       # Levenshtein + brand list logic
│   │
│   ├── engine/
│   │   ├── __init__.py
│   │   └── decision_engine.py          # Confidence-gated fusion + override rules
│   │
│   └── utils/
│       ├── tranco.py                   # Tranco list loader + rank lookup
│       ├── whois_client.py             # WHOIS wrapper (whoisit library)
│       └── dom_parser.py               # BeautifulSoup DOM feature extraction
│
├── training/                       # Offline model training scripts
│   ├── datasets/                   # Raw training data (gitignored if large)
│   │   ├── phishing_urls.csv       # PhiUSIIL / UCIML dataset
│   │   └── legitimate_urls.csv
│   ├── train_layer1.py             # XGBoost training + calibration + SHAP eval
│   ├── build_reference_db.py       # Capture 50 platform screenshots + embed
│   └── evaluate_model.py           # Metrics: accuracy, F1, ROC-AUC, FPR
│
├── models/                         # Serialised trained models
│   ├── xgboost_calibrated.pkl      # CalibratedClassifierCV(XGBoost)
│   ├── shap_explainer.pkl          # Serialised SHAP TreeExplainer
│   └── reference_embeddings.pkl    # {platform: embedding_vector} dict
│
├── data/
│   ├── tranco_top1m.csv            # Tranco list (downloaded at setup)
│   ├── brand_list.json             # Curated brand list for L1 + L4
│   └── reference_platforms.json    # List of 50 platform URLs for L2 reference DB
│
├── dashboard/                      # Web dashboard frontend
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/
│       └── js/
│
├── extension/                      # Chrome extension
│   ├── manifest.json               # Manifest V3
│   ├── background.js               # Service worker — URL surveillance
│   ├── content.js                  # (optional) page-level badge injection
│   └── popup/
│       ├── popup.html
│       ├── popup.js
│       └── popup.css
│
├── tests/
│   ├── test_layer1.py
│   ├── test_layer2.py
│   ├── test_layer3.py
│   ├── test_layer4.py
│   ├── test_engine.py
│   └── test_api.py
│
├── celery_worker.py                # Celery app + task definitions for Layer 4
├── requirements.txt
├── .env.example
└── run.py                          # Flask dev server entry point
```

---

## 📦 Full Dependency List

```txt
# ── Web Framework ──────────────────────────────────────────
flask==3.0.3
flask-limiter==3.7.0
flask-sqlalchemy==3.1.1
flask-cors==4.0.1

# ── Async & Task Queue ─────────────────────────────────────
celery==5.4.0
redis==5.0.8
apscheduler==3.10.4
aiohttp==3.9.5
aiodns==3.2.0

# ── Layer 1 — XGBoost URL Classifier ───────────────────────
xgboost==2.1.1
scikit-learn==1.5.1
shap==0.45.1
whoisit==2.9.0          # Replaces python-whois (more reliable across TLDs)
python-Levenshtein==0.25.1
tldextract==5.1.2       # Robust TLD/domain parsing
tranco==1.1             # Tranco list loader

# ── Layer 2 — CNN Visual Similarity ────────────────────────
playwright==1.45.0
tensorflow==2.17.0      # EfficientNetB0 via keras.applications
imagehash==4.3.1        # pHash pre-filter
Pillow==10.4.0
numpy==1.26.4

# ── Layer 3 — Database ─────────────────────────────────────
# SQLite built-in to Python stdlib — no extra package needed
sqlalchemy==2.0.32

# ── Layer 4 — CertStream Bot ───────────────────────────────
certstream==1.11        # CertStream WebSocket client
requests==2.32.3        # Certspotter API fallback

# ── Feature Extraction Utilities ───────────────────────────
beautifulsoup4==4.12.3  # DOM parsing for content features (F17–F22)
lxml==5.3.0             # BeautifulSoup parser backend

# ── Dev & Testing ──────────────────────────────────────────
pytest==8.3.2
pytest-asyncio==0.23.8
httpx==0.27.0           # Async test client for Flask
pandas==2.2.2           # Training data manipulation
matplotlib==3.9.2       # Training metric plots
seaborn==0.13.2
joblib==1.4.2           # Model serialisation
```

---

## 🗓️ Development Phases

---

### Phase 0 — Project Bootstrap *(~1 day)*

**Goal**: Working skeleton with config, DB, and runnable Flask server.

#### Tasks
- [ ] Create full folder structure (see above)
- [ ] Set up `requirements.txt` and virtual environment
- [ ] Write `app/config.py` (dev/prod environments, paths, thresholds)
- [ ] Write `app/__init__.py` app factory
- [ ] Initialise SQLAlchemy models — create `phishing_urls`, `scan_cache`, `bot_detections` tables
- [ ] Write basic `/health` endpoint
- [ ] Download Tranco top-1M list → save to `data/tranco_top1m.csv`
- [ ] Populate `data/brand_list.json` (50+ brands)
- [ ] Install and init Playwright: `playwright install chromium`
- [ ] Set up Redis (local Docker or install)

#### Deliverable
```
GET /health → { "status": "ok", "db": "connected" }
```

---

### Phase 1 — Layer 1: Feature Extraction *(~3 days)*

**Goal**: Extract all 22 features from any URL.

#### Tasks
- [ ] **Tranco loader** (`utils/tranco.py`): Load CSV into memory dict at startup, `get_rank(domain) → int`
- [ ] **WHOIS client** (`utils/whois_client.py`): Async wrapper around `whoisit`, returns `domain_age_days`
- [ ] **Async fetcher** (`layer1_xgboost/async_fetcher.py`): `asyncio.gather()` for concurrent WHOIS + DNS + redirect chain resolution
- [ ] **Feature extractor** (`layer1_xgboost/feature_extractor.py`): Implement all 22 features
  - Structural F1–F8: Pure URL string parsing (regex, `tldextract`, entropy calc)
  - Security F9–F16: HTTPS check, TLD check, WHOIS age, brand checks, redirect count, Levenshtein score, Tranco rank
  - Content F17–F22: Playwright DOM fetch + BeautifulSoup parse (login form, iframes, external links, favicons, popups, right-click)
- [ ] Unit tests: `tests/test_layer1.py` — assert each feature extracts correct value from known URLs

#### Deliverable
```python
features = extract_features("http://paypa1-secure.com/login")
# Returns: dict of 22 key-value pairs
```

---

### Phase 2 — Layer 1: Model Training *(~2 days)*

**Goal**: Trained, calibrated XGBoost model with SHAP explainer.

#### Training Datasets
| Dataset | Size | Source |
|---|---|---|
| **PhiUSIIL Phishing URL** | ~235k URLs | Kaggle / UCI repository |
| **UCIML Phishing Websites** | ~11k instances | UCI ML Repository |
| **OpenPhish feed** | Live phishing | openphish.com (supplementary) |
| **Tranco top-1M** | Legitimate URLs | tranco-list.eu |

#### Tasks
- [ ] Download and merge datasets → `training/datasets/`
- [ ] Write `training/train_layer1.py`:
  - Load dataset → extract 22 features for all URLs (multiprocessing)
  - Train/test split (80/20, stratified)
  - Train XGBoost (`XGBClassifier`)
  - Wrap with `CalibratedClassifierCV(method='isotonic')`
  - Evaluate: accuracy, precision, recall, F1, ROC-AUC, false positive rate
  - Generate SHAP summary plot
  - Serialise to `models/xgboost_calibrated.pkl`
- [ ] Write `training/evaluate_model.py` — confusion matrix, calibration curve
- [ ] Write `layer1_xgboost/classifier.py` — loads model, runs `predict_proba`
- [ ] Write `layer1_xgboost/explainer.py` — loads SHAP explainer, returns top-N feature contributions

#### Target Metrics *(to validate against)*
| Metric | Target |
|---|---|
| Accuracy | ≥ 97% |
| F1 Score | ≥ 0.97 |
| False Positive Rate | ≤ 3% |
| ROC-AUC | ≥ 0.99 |

#### Deliverable
```python
result = classifier.predict("http://paypa1-secure.com/login", features)
# { "ml_score": 94.2, "shap_values": [...] }
```

---

### Phase 3 — Layer 3: Threat Database *(~2 days)*

**Goal**: Fully functional SQLite threat repository with trust tiers and API endpoints.

#### Tasks
- [ ] Write `layer3_db/models.py` — SQLAlchemy ORM for all 3 tables
- [ ] Write `layer3_db/repository.py`:
  - `lookup(url)` → returns tier + score or None
  - `report(url, verdict, source, tier)` → write/update entry
  - `get_db_score(url)` → returns weighted score based on tier
  - `hard_override_check(url)` → returns True if CONFIRMED entry exists
- [ ] Write `layer3_db/cache.py`:
  - `get_cached(url_hash)` → returns cached result or None
  - `set_cache(url_hash, result, ttl=86400)` → store with 24h TTL
  - `purge_expired()` → cleanup job
- [ ] Wire `/report` API endpoint — `POST { url, verdict }` → writes COMMUNITY entry
- [ ] Wire `/stats` API endpoint — returns DB counts by tier + recent activity
- [ ] Unit tests: test lookup, report, cache hit/miss, tier upgrade logic

#### Deliverable
```
POST /report { "url": "http://evil.tk", "verdict": "PHISHING" }
→ { "status": "reported", "tier": "COMMUNITY" }

GET /stats
→ { "total": 142, "confirmed": 12, "community": 98, "bot_detected": 32 }
```

---

### Phase 4 — Layer 2: CNN Visual Similarity *(~3 days)*

**Goal**: Two-stage visual pipeline (pHash + EfficientNetB0) with reference embedding database.

#### Tasks
- [ ] **Screenshot module** (`layer2_cnn/screenshot.py`):
  - Async Playwright capture: headless Chromium, 1280×720, 10s timeout
  - Error handling: timeout → return None (Layer 2 skipped)
- [ ] **pHash filter** (`layer2_cnn/phash_filter.py`):
  - Compute pHash of screenshot
  - Compare Hamming distance against all reference pHashes
  - If distance < 10: return `CNN_Score = 95, match = platform_name`
- [ ] **Visual similarity** (`layer2_cnn/visual_similarity.py`):
  - Load EfficientNetB0 (weights='imagenet', include_top=False, pooling='avg')
  - Preprocess image → 224×224, normalise
  - Extract 1280-dim embedding
  - Cosine similarity against reference embeddings
  - Apply CNN score formula
- [ ] **Build reference database** (`training/build_reference_db.py`):
  - For each of 50 platforms: capture screenshot via Playwright
  - Compute pHash + EfficientNetB0 embedding
  - Save to `models/reference_embeddings.pkl` as `{platform: {phash, embedding, url}}`
- [ ] Write `layer2_cnn/__init__.py` — unified `analyse(url)` interface
- [ ] Unit tests: known phishing clone → high score, legit site → low score

#### Reference Platform List (50 platforms)
```
Financial:    PayPal, HDFC, SBI, ICICI, Axis, Citibank, Chase, Wells Fargo, Barclays
Tech:         Google, Apple, Microsoft, Amazon, Meta, Netflix, Twitter/X, LinkedIn, GitHub
Email:        Gmail, Outlook, Yahoo Mail
Social:       Instagram, WhatsApp Web, Snapchat, TikTok, Pinterest
Cloud:        Dropbox, Google Drive, OneDrive, iCloud
Shopping:     eBay, Flipkart, Myntra, Alibaba
Govt/Util:    IRS, HMRC, IRCTC, Aadhaar Portal
Crypto:       Coinbase, Binance, Kraken
Other:        Zoom, Adobe, Spotify, Steam, Epic Games
```

#### Deliverable
```python
result = visual_similarity.analyse("http://paypa1.com")
# { "cnn_score": 91.3, "matched_platform": "PayPal", "stage": "phash" }
```

---

### Phase 5 — Layer 4: CertStream Bot *(~3 days)*

**Goal**: Always-on background daemon detecting phishing domains from SSL certificates.

#### Tasks
- [ ] **Brand detector** (`layer4_bot/brand_detector.py`):
  - Load `data/brand_list.json`
  - `levenshtein_check(domain)` → returns `(brand, distance)` or None
  - `keyword_in_subdomain(domain)` → bool
- [ ] **Indicator scorer** (`layer4_bot/indicator_scorer.py`):
  - Implement 7-signal scoring table
  - `score_domain(domain, cert_data)` → `(total_score, triggered_indicators[])`
- [ ] **CertStream listener** (`layer4_bot/certstream_listener.py`):
  - Connect to `wss://certstream.calidog.io`
  - Auto-reconnect + Certspotter API fallback on disconnect
  - For each certificate: extract domain → stage 1 pre-filter → stage 2 multi-signal scoring
  - Domains scoring ≥ 60: submit to full PhishSentinel pipeline
  - If pipeline verdict = PHISHING: write to Layer 3 DB (tier=BOT_DETECTED)
- [ ] **Celery tasks** (`celery_worker.py`):
  - `task: process_bot_domain(domain)` — runs full pipeline on flagged domain
  - Redis as message broker
- [ ] **APScheduler** — scheduled full resweep every 60 min of recent bot_detections
- [ ] Unit tests: lookalike domains → correct score, legitimate domains → below threshold

#### Deliverable
```
Bot running → detects "paypa1-secure.xyz"
→ Levenshtein match: paypal (distance=1), +40
→ Suspicious TLD .xyz, +20
→ Brand in subdomain, +30
→ Total: 90 → passes threshold
→ Full pipeline → PHISHING (score 94)
→ Written to DB: tier=BOT_DETECTED
```

---

### Phase 6 — Decision Engine *(~2 days)*

**Goal**: Confidence-gated weighted fusion with DB override and transparent processing path.

#### Tasks
- [ ] Write `engine/decision_engine.py`:
  - `scan(url)` — full orchestration function
  - Step 1: Cache check → return immediately if HIT
  - Step 2: DB hard override check → return PHISHING if CONFIRMED
  - Step 3: Layer 1 XGBoost (always)
  - Step 4: Confidence gate — if L1 ≥ 95 or ≤ 5, skip Layer 2
  - Step 5: Layer 2 CNN (if gate open)
  - Step 6: Weighted fusion formula
  - Step 7: Verdict assignment (0–30 SAFE / 31–69 SUSPICIOUS / 70–100 PHISHING)
  - Step 8: Cache result + build response payload
- [ ] Wire `/scan` endpoint to Decision Engine
- [ ] Build full JSON response with `verdict`, `score`, `layer_scores`, `shap_values`, `processing_path`, `scan_time_ms`
- [ ] Integration test: run known phishing URLs through full pipeline end-to-end

#### Deliverable
```json
POST /scan { "url": "http://paypa1.com/login" }
→ {
    "verdict": "PHISHING",
    "final_score": 94.3,
    "layer_scores": { "ml": 97.1, "cnn": 88.5, "db": 0 },
    "processing_path": ["cache_miss","db_miss","L1","L2_phash"],
    "shap_values": [{"feature":"typosquatting_score","value":0.51}],
    "cached": false,
    "scan_time_ms": 1842
  }
```

---

### Phase 7 — Threshold Tuning *(~1 day)*

**Goal**: Empirically validate verdict boundaries (0–30 / 31–69 / 70–100).

#### Tasks
- [ ] Run full pipeline on held-out test set (20% from Phase 2 datasets)
- [ ] Plot score distributions for PHISHING vs SAFE URLs
- [ ] Identify optimal threshold boundaries to minimise false positives while maximising recall
- [ ] Update `config.py` thresholds
- [ ] Document final thresholds in `system_design.md`

---

### Phase 8 — Dashboard *(~3 days)*

**Goal**: Real-time cybersecurity monitoring dashboard.

#### Pages / Components
- [ ] **Live scan feed** — table of recent scans with verdict badges
- [ ] **Scan form** — manual URL submission, shows full result card
- [ ] **Result card**: verdict badge · score gauge · per-layer score bars · SHAP waterfall chart · processing path trace
- [ ] **Threat DB stats** — counts by tier, recent bot detections
- [ ] **Bot activity log** — Layer 4 detections in real-time (WebSocket or polling)
- [ ] **Global stats** — total scans, phishing blocked, active users

#### Tech Stack
- Flask Jinja2 templates + vanilla JS (or lightweight React)
- Chart.js for score gauge + SHAP waterfall
- Server-sent events (SSE) for real-time bot feed

---

### Phase 9 — Chrome Extension *(~3 days)*

**Goal**: Passive background URL surveillance with verdict badge.

#### Files
- [ ] `manifest.json` — Manifest V3, permissions: `tabs`, `webNavigation`, `storage`, `alarms`
- [ ] `background.js` (service worker):
  - Listen on `chrome.webNavigation.onCompleted`
  - Extract URL → POST to `/scan` API
  - Cache result in `chrome.storage.local`
  - Set badge text + colour (🟢 S / 🟡 ? / 🔴 P)
- [ ] `popup/popup.html + popup.js`:
  - Show current tab's verdict + score + layer breakdown
  - "Report as Phishing" button → POST `/report`
  - Link to full dashboard result

#### Badge Colour Mapping
| Verdict | Badge Text | Badge Colour |
|---|---|---|
| SAFE | ✓ | `#22c55e` (green) |
| SUSPICIOUS | ? | `#f59e0b` (amber) |
| PHISHING | ! | `#ef4444` (red) |
| Scanning | … | `#6b7280` (grey) |

---

### Phase 10 — Testing & Integration *(~2 days)*

**Goal**: Full end-to-end validation across all layers.

#### Test Suite
- [ ] `test_layer1.py` — feature extraction + model prediction unit tests
- [ ] `test_layer2.py` — pHash filter + CNN similarity unit tests  
- [ ] `test_layer3.py` — DB CRUD, cache, override, tier logic
- [ ] `test_layer4.py` — bot scoring, Levenshtein detection, pipeline integration
- [ ] `test_engine.py` — end-to-end scan with mock layers
- [ ] `test_api.py` — all Flask endpoints, rate limiting, error handling

#### Validation URL Set
| URL | Expected Verdict |
|---|---|
| `https://google.com` | SAFE |
| `https://paypal.com` | SAFE |
| `http://paypa1-secure.xyz/login` | PHISHING |
| `http://192.168.1.1/login` | PHISHING |
| `http://g00gle-verify.tk` | PHISHING |
| `http://unknown-startup.io` | SUSPICIOUS |

---

## 📊 Phase Summary & Estimated Timeline

| Phase | Component | Est. Duration |
|---|---|---|
| 0 | Project bootstrap | 1 day |
| 1 | Layer 1 — Feature extraction | 3 days |
| 2 | Layer 1 — Model training | 2 days |
| 3 | Layer 3 — Threat database | 2 days |
| 4 | Layer 2 — CNN visual similarity | 3 days |
| 5 | Layer 4 — CertStream bot | 3 days |
| 6 | Decision Engine | 2 days |
| 7 | Threshold tuning | 1 day |
| 8 | Dashboard | 3 days |
| 9 | Chrome Extension | 3 days |
| 10 | Testing & integration | 2 days |
| **Total** | | **~25 working days** |

---

## ⚡ Quick-Start Sequence (first session)

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install Playwright browser
playwright install chromium

# 4. Start Redis (Docker)
docker run -d -p 6379:6379 redis:alpine

# 5. Initialise DB
python -c "from app import create_app; create_app().app_context().push(); from app.layers.layer3_db.models import db; db.create_all()"

# 6. Download Tranco list
python -c "from app.utils.tranco import download_tranco; download_tranco()"

# 7. Run Flask dev server
python run.py

# 8. Run Celery worker (separate terminal)
celery -A celery_worker worker --loglevel=info
```

---

*Implementation plan approved. Next: Phase 0 execution.*
