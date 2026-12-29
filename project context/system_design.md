# 🏗️ PhishSentinel — System Design

> **Document Type**: System Design  
> **Version**: 1.1 — Original brief + approved enhancements applied  
> **Last Updated**: 2026-09-05  
> **Status**: 🟢 Active (Authoritative)  
> **Source**: User-provided brief (Section 5.1–5.2.5) + approved proposals

---

## 5.1 System Architecture Overview

PhishSentinel is a **REST API service** that receives URL scan requests and returns structured JSON responses containing the final verdict, threat score, and per-layer scores.

```
┌─────────────────────────────────────────────────────────────────┐
│                        INPUT INTERFACE                          │
│          Chrome Extension  │  Web Dashboard                     │
└────────────────────┬────────────────────────────────────────────┘
                     │ POST /scan { url }
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FLASK REST API                               │
│         Rate Limiting (60 req/min)  │  URL Result Cache (24h)  │
└──┬────────────────────┬─────────────────────┬───────────────────┘
   │                    │                     │
   ▼                    ▼                     ▼
┌──────────┐    ┌───────────────┐    ┌────────────────┐
│ Layer 1  │    │   Layer 2     │    │   Layer 3      │
│ XGBoost  │    │ EfficientNetB0│    │ SQLite Threat  │
│ URL      │    │ CNN Visual    │    │ Intelligence   │
│ Classif. │    │ Analysis      │    │ DB             │
└──────────┘    └───────────────┘    └────────────────┘
        \               |               /
         \              |              /
          ▼             ▼             ▼
     ┌────────────────────────────────────┐
     │         DECISION ENGINE            │
     │  Confidence-Gated Weighted Fusion  │
     │  + DB Hard Override Rule           │
     └────────────────────────────────────┘
                        │
                        ▼
     ┌──────────────────────────────────┐
     │            OUTPUT                │
     │  verdict, score, layer_scores,  │
     │  shap_values, processing_path   │
     └──────────────────────────────────┘

     ┌──────────────────────────────────┐
     │   Layer 4 — Background Daemon   │
     │  CertStream Bot (always-on)     │
     │  → feeds Layer 3 DB             │
     └──────────────────────────────────┘
```

---

## 5.2 Module Descriptions

---

### 5.2.1 Layer 1 — XGBoost URL Classifier

> **Upgrade applied**: Probability calibration (Platt scaling) + SHAP explainability + async WHOIS/DNS

**Pipeline**:
```
URL Input
   │
   ▼
Feature Extraction (22 features, async network calls)
   │
   ▼
XGBoost.predict_proba(feature_vector)
   │
   ▼
CalibratedClassifierCV (isotonic regression)  ← [ENHANCED]
   │
   ▼
SHAP TreeExplainer → per-feature attribution  ← [ENHANCED]
   │
   ▼
ML_Score = calibrated_probability × 100
```

---

#### Feature Set — 22 Features

##### 🔧 Structural Features (8)

| # | Feature | Description |
|---|---|---|
| 1 | `url_length` | Character count of the full URL string |
| 2 | `dot_count` | Total number of dot separators |
| 3 | `hyphen_count` | Hyphen character frequency within the domain label |
| 4 | `subdomain_depth` | Count of subdomain levels in the hierarchical address |
| 5 | `has_ip_address` | Binary: numeric IP address substituted for domain name |
| 6 | `slash_count` | Number of forward-slash path separators |
| 7 | `special_char_count` | Aggregate count of `@`, `%`, `=`, `?` characters |
| 8 | `url_entropy` | Shannon entropy of the URL character distribution |

##### 🔒 Security Features (8)

| # | Feature | Description |
|---|---|---|
| 9 | `has_https` | HTTPS usage (1 = yes, 0 = no) |
| 10 | `suspicious_tld` | Suspicious TLD (`.xyz`, `.tk`, `.pw`, `.ml`) |
| 11 | `domain_age_days` | Domain age in days (from WHOIS — **async**) |
| 12 | `brand_in_subdomain` | Presence of brand keyword in subdomain (paypal, sbi, amazon) |
| 13 | `brand_in_path` | Presence of brand keyword in path |
| 14 | `redirect_count` | Number of redirects detected |
| 15 | `typosquatting_score` | Typosquatting detection — Levenshtein edit distance from known brands |
| 16 | `tranco_rank` | Domain popularity rank from **Tranco list** (replaces deprecated Alexa API) — lower rank = more popular = safer signal |

##### 📄 Content Features (6)

| # | Feature | Description |
|---|---|---|
| 17 | `external_link_count` | Number of external links on the page |
| 18 | `has_login_form` | Presence of a login form |
| 19 | `favicon_external` | Favicon loaded from an external domain |
| 20 | `popup_count` | Number of popups |
| 21 | `has_iframe` | Iframe usage |
| 22 | `right_click_disabled` | Right-click disabled via JavaScript |

---

#### Scoring Formula

```
ML_Score = CalibratedXGBoost.predict_proba(feature_vector)[1] × 100
```

> ⚠️ **Why calibration matters**: Raw XGBoost `predict_proba()` is overconfident. `CalibratedClassifierCV(method='isotonic')` corrects score distribution so the 50% Engine weight is mathematically valid.

#### SHAP Output (per prediction)
```json
{
  "top_features": [
    {"feature": "has_ip_address",    "contribution": +0.42},
    {"feature": "brand_in_subdomain","contribution": +0.31},
    {"feature": "domain_age_days",   "contribution": +0.28},
    {"feature": "url_entropy",       "contribution": +0.19},
    {"feature": "has_https",         "contribution": -0.15}
  ]
}
```

---

### 5.2.2 Layer 2 — Visual Similarity Detector

> **Upgrades applied**: EfficientNetB0 replaces MobileNetV2 · Playwright replaces Selenium · pHash pre-filter added

#### Two-Stage Visual Pipeline

```
URL Input
   │
   ▼
Playwright (headless Chromium)  ← [ENHANCED: was Selenium]
Screenshot: 1280×720 px
   │
   ▼
Stage 1 — pHash Pre-filter (~1ms)  ← [NEW]
   │
   ├── Hamming distance < 10  →  VISUAL CLONE DETECTED
   │   (pixel-near-identical)     CNN_Score = 95, skip Stage 2
   │
   └── Hamming distance ≥ 10  →  Stage 2
              │
              ▼
       Resize to 224×224, normalise to [0,1]
              │
              ▼
       EfficientNetB0 Feature Extractor  ← [ENHANCED: was MobileNetV2]
       Output: 1280-dim embedding vector
              │
              ▼
       Cosine Similarity vs. 50 reference platform embeddings
              │
              ├── similarity > 0.85  →  CNN_Score = similarity × 100
              │   (visual clone of trusted platform)
              │
              └── similarity ≤ 0.85  →  CNN_Score = (1 − similarity) × 30
                  (not matching known trusted visual)
```

#### Why EfficientNetB0 over MobileNetV2

| Model | ImageNet Top-1 | Parameters | Notes |
|---|---|---|---|
| MobileNetV2 *(original)* | 71.8% | 3.4M | Designed for mobile inference |
| **EfficientNetB0** *(adopted)* | **77.1%** | 5.3M | Accuracy-per-parameter optimised |

Better embeddings → more reliable cosine distance scores → fewer false positives.

#### Reference Platform Database
~50 trusted platforms with pre-computed EfficientNetB0 embeddings:  
`PayPal, Google, Apple, Amazon, Microsoft, Netflix, Meta/Facebook, Instagram, Twitter/X, HDFC, SBI, ICICI, Axis Bank, Gmail, Outlook, LinkedIn, Dropbox, GitHub, Zoom, WhatsApp Web, ...`

#### CNN Score Formula
```
if cosine_similarity > 0.85:
    CNN_Score = similarity × 100        # Visual clone — high threat
else:
    CNN_Score = (1 − similarity) × 30  # Not a clone — low CNN contribution
```

---

### 5.2.3 Layer 3 — Collaborative Threat Intelligence Database

> **Upgrades applied**: Trust-tiered entries · DB hard override rule · 24h scan result cache

#### Database Schema

```sql
-- Primary threat intelligence table
CREATE TABLE phishing_urls (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    url              TEXT NOT NULL UNIQUE,
    domain           TEXT NOT NULL,
    final_score      REAL NOT NULL,
    verdict          TEXT NOT NULL,          -- SAFE | SUSPICIOUS | PHISHING
    confidence_tier  TEXT NOT NULL           -- CONFIRMED | COMMUNITY | BOT_DETECTED
                     DEFAULT 'COMMUNITY',
    report_count     INTEGER DEFAULT 1,
    source           TEXT,                   -- 'user_report' | 'crawler_bot' | 'admin'
    ml_score         REAL,
    cnn_score        REAL,
    db_score         REAL,
    reported_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_seen        DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at       DATETIME                -- TTL for domain recycling prevention
);

-- URL scan result cache (24h TTL)
CREATE TABLE scan_cache (
    url_hash    TEXT PRIMARY KEY,            -- SHA-256 of URL
    url         TEXT NOT NULL,
    verdict     TEXT NOT NULL,
    final_score REAL NOT NULL,
    layer_scores TEXT,                       -- JSON: {ml, cnn, db, shap}
    cached_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at  DATETIME NOT NULL
);

-- Layer 4 bot detection log
CREATE TABLE bot_detections (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    domain               TEXT NOT NULL,
    certificate_cn       TEXT,
    indicator_score      INTEGER NOT NULL,
    indicators_triggered TEXT,               -- JSON array of triggered signals
    levenshtein_match    TEXT,               -- matched brand name if applicable
    detected_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    promoted_to_phishing INTEGER DEFAULT 0   -- 1 if escalated to phishing_urls
);

-- Indexes for performance
CREATE INDEX idx_domain ON phishing_urls(domain);
CREATE INDEX idx_tier   ON phishing_urls(confidence_tier);
CREATE INDEX idx_cache_expires ON scan_cache(expires_at);
```

#### Trust Tier Behaviour

| Tier | Source | Decision Engine Behaviour |
|---|---|---|
| `CONFIRMED` | Admin-verified / multi-user reported | **Hard override → PHISHING (100), skip all ML** |
| `COMMUNITY` | Single user confirmed report | Weighted 20% in fusion formula |
| `BOT_DETECTED` | Layer 4 CertStream bot | Weighted 10% (lower — unverified) |

#### API Endpoints

| Method | Endpoint | Action |
|---|---|---|
| `POST` | `/scan` | Submit URL for full analysis |
| `POST` | `/report` | User confirms a phishing URL |
| `GET` | `/stats` | DB statistics and threat feed |
| `GET` | `/history` | Recent scan history |
| `GET` | `/health` | API health check |

---

### 5.2.4 Layer 4 — Autonomous Web Crawling Bot

> **Upgrades applied**: Multi-signal indicator scoring · Levenshtein brand detection · Certspotter fallback

**Role**: Background daemon — proactive feeder into Layer 3. Shifts the system from reactive to pre-emptive threat interception.

#### Bot Workflow

```
CertStream WebSocket  ←→  Certspotter API (fallback)  ← [ENHANCED]
         │
         ▼
Domain Extraction
(from each certificate transparency event)
         │
         ▼
Stage 1 — Quick Pre-filter (rule-based, ~0.1ms)
   Does domain contain brand keyword?
   OR suspicious TLD (.xyz, .tk, .pw, .ml, .ga, .cf, .gq)?
   OR hyphen count > 2?
         │
         ├── NO  →  Discard
         │
         └── YES →  Stage 2
                      │
                      ▼
         Multi-Signal Indicator Scoring  ← [ENHANCED]
         ┌──────────────────────────────────────────┐
         │ Indicator                       Score    │
         │ Levenshtein dist ≤ 2 (brand)   +40      │
         │ Brand keyword in subdomain      +30      │
         │ Hyphen count > 3                +15      │
         │ Domain age < 7 days             +20      │
         │ Punycode / IDN homograph        +40      │
         │ High Shannon entropy            +15      │
         │ Suspicious TLD                  +20      │
         └──────────────────────────────────────────┘
                      │
                      ├── Score < 60  →  Discard (false positive avoidance)
                      │
                      └── Score ≥ 60  →  Stage 3
                                          │
                                          ▼
                              Full PhishSentinel Pipeline
                              (Layers 1 + 2 + 3 analysis)
                                          │
                                          ▼
                              Final Score ≥ 60% (PHISHING)?
                                          │
                                          ├── YES → Write to Layer 3 DB
                                          │         tier = BOT_DETECTED
                                          │         source = 'crawler_bot'
                                          │
                                          └── NO  → Discard
```

#### Levenshtein Detection Examples

```python
brand_list = ["paypal", "google", "apple", "amazon", "microsoft",
              "netflix", "facebook", "instagram", "hdfc", "sbi", ...]

# Flagged examples:
# paypa1.com   → distance("paypa1",  "paypal")    = 1  → +40
# g00gle.com   → distance("g00gle",  "google")    = 2  → +40
# arnazon.com  → distance("arnazon", "amazon")    = 1  → +40
# micosoft.com → distance("micosoft","microsoft") = 1  → +40
```

#### Scheduling & Queue

| Component | Technology | Role |
|---|---|---|
| Bot scheduler | **APScheduler** (every 60 min) | Periodic full rescan sweep |
| Bulk URL queue | **Celery + Redis** | Handles high-volume certificate events asynchronously |
| Real-time feed | CertStream WebSocket (always-on) | Continuous certificate monitoring |

---

### 5.2.5 Decision Engine

> **Upgrades applied**: DB hard override rule · Confidence-gated processing · processing_path transparency

#### Full Decision Flow

```
Incoming URL
     │
     ▼
① Cache Check (scan_cache table)
     │
     ├── Cache HIT (< 24h)  →  Return cached result immediately
     │
     └── Cache MISS  →  Continue
              │
              ▼
② Layer 3 DB Lookup
     │
     ├── tier = CONFIRMED  →  ★ HARD OVERRIDE
     │                         verdict = PHISHING
     │                         score   = 100
     │                         (skip L1 and L2 entirely)
     │
     └── COMMUNITY / BOT_DETECTED / not found  →  Continue
              │
              ▼
③ Layer 1 — XGBoost (always runs if no CONFIRMED hit)
     │
     ├── ML_Score ≥ 95  →  verdict = PHISHING, skip L2 (high confidence)
     ├── ML_Score ≤  5  →  verdict = SAFE,     skip L2 (high confidence)
     │
     └── 5 < ML_Score < 95  →  Run Layer 2
              │
              ▼
④ Layer 2 — EfficientNetB0 (only when L1 is ambiguous)
     Stage 1: pHash (~1ms)
     Stage 2: CNN embedding + cosine distance (if needed)
              │
              ▼
⑤ Weighted Fusion
     Final_Score = (ML_Score × 0.50)
                 + (CNN_Score × 0.30)
                 + (DB_Community_Score × 0.20)
              │
              ▼
⑥ Verdict Assignment
     0  – 30  →  ✅ SAFE
     31 – 69  →  ⚠️ SUSPICIOUS
     70 – 100 →  🚫 PHISHING
              │
              ▼
⑦ Cache Result (24h TTL) + Return Response
```

#### API Response Payload

```json
{
  "url": "http://paypa1.com/login",
  "verdict": "PHISHING",
  "final_score": 94.3,
  "layer_scores": {
    "ml_score": 97.1,
    "cnn_score": 88.5,
    "db_score": 0.0
  },
  "processing_path": ["L3_lookup", "L1_xgboost", "L2_efficientnet"],
  "shap_values": [
    {"feature": "typosquatting_score", "contribution": 0.51},
    {"feature": "brand_in_subdomain",  "contribution": 0.38},
    {"feature": "domain_age_days",     "contribution": 0.27}
  ],
  "cached": false,
  "scan_time_ms": 3241
}
```

---

## 5.3 Deployment Architecture

```
┌─────────────────────────────────────────────────────┐
│                    SERVER                           │
│                                                     │
│  Flask REST API (port 5000)                         │
│  ├── Flask-Limiter (60 req/min/IP)                  │
│  ├── URL Scan Cache (SQLite scan_cache)             │
│  ├── Layer 1: XGBoost + SHAP                        │
│  ├── Layer 2: Playwright + EfficientNetB0           │
│  └── Layer 3: SQLite phishing_urls                  │
│                                                     │
│  Celery Worker                                      │
│  └── Layer 4: CertStream Bot + APScheduler         │
│                                                     │
│  Redis (message broker for Celery)                  │
│                                                     │
│  Dashboard (port 80/443)                            │
└─────────────────────────────────────────────────────┘
        │                          │
        ▼                          ▼
Chrome Extension           Web Dashboard
(background surveillance)  (real-time monitoring)
```

---

## 5.4 Discrepancy Log — Original vs. Enhanced Design

> Every difference between the original brief and the adopted enhancements.

| Component | Original Brief | Adopted Design | Reason |
|---|---|---|---|
| L2 CNN model | MobileNetV2 | **EfficientNetB0** | +5.3% accuracy, similar size |
| L2 screenshot tool | Selenium WebDriver | **Playwright** | Faster, stable, native async |
| L2 pre-filter | None | **pHash (imagehash)** | O(1) clone detection, saves CNN for subtle cases |
| L1 output | Raw XGBoost proba | **Calibrated (isotonic)** | True probabilities for valid weighted fusion |
| L1 explainability | None | **SHAP TreeExplainer** | Dissertation defence + user trust |
| L3 schema | Not defined | **Defined + trust-tiered** | Differentiates confirmed vs bot-detected entries |
| L3 override | None | **DB hard override (CONFIRMED)** | Confirmed hits should dominate — not diluted to 20% |
| L4 pre-filter | 3 simple rules | **7-signal scored system (≥60 threshold)** | Reduces false positives from bot |
| L4 brand detection | Substring match | **Levenshtein distance ≤ 2** | Catches typosquatting (paypa1, g00gle) |
| L4 feed | CertStream only | **CertStream + Certspotter fallback** | Bot resilience during CertStream downtime |
| Engine processing | Always runs L1+L2 | **Confidence-gated** (skip L2 if L1 ≥ 95 or ≤ 5) | Saves 3–8s per clear-cut scan |
| API | No limits / cache | **Rate limiting + 24h cache** | Production-grade, prevents abuse |
| API response | verdict + score | **+ shap_values + processing_path + layer_scores** | Transparency and explainability |

---

## 5.5 Open Items to Resolve

- [ ] **Verdict threshold tuning** — 0–30 / 31–69 / 70–100 boundaries to be validated against test set
- [ ] **Reference platform list** — finalise the 50 platforms for Layer 2 embeddings
- [ ] **Content feature extraction tool** — features 17–22 require page DOM parsing (BeautifulSoup / Playwright DOM)
- [x] **Alexa rank → Tranco list** — ✅ Resolved: `tranco_rank` using Tranco daily CSV (academic, free, updated daily)
- [ ] **WHOIS reliability** — `python-whois` is inconsistent across TLDs; evaluate `whoisit` library

---

*Next: Implementation Plan*

## Phase 7 validation checkpoint — 2026-12-30

Production verdict boundaries remain provisional: SAFE <= 30; SUSPICIOUS when
30 < score < 70; PHISHING >= 70. Layer 1 gates remain <= 5 and >= 95. The engine
now reads `SAFE_THRESHOLD`, `PHISHING_THRESHOLD`, `L1_LOW_CONFIDENCE` and
`L1_HIGH_CONFIDENCE` from application configuration and refreshes cached
decisions after a policy change; confirmed-threat overrides retain priority.

A separate domain-disjoint Layer 1 candidate study proposed 4/39 on validation
but failed its untouched-test false-SAFE constraint (3.50% vs a 3% study limit).
Those values were not deployed and cannot be applied to the fusion score.
Nine prepared context features are constant zero, and aligned labeled visual
snapshots are unavailable, so final full-pipeline thresholds and future-domain
validation remain open. See the [study report](../benchmarks/results/phase7/README.md).
