# 🎯 PhishSentinel — Project Objectives (v2 — Enhanced)

> **Document Type**: Objectives  
> **Version**: 2.0 — Incorporates approved agent proposals  
> **Last Updated**: 2026-09-05  
> **Status**: 🟢 Active (Authoritative)  
> **Change Log**: Agent proposals approved 2026-09-05 → see [proposals.md](./proposals.md)

---

## Objectives at a Glance

| # | Objective | Layer | Gap Addressed |
|---|---|---|---|
| O1 | XGBoost URL Classifier + SHAP + Calibration | Layer 1 | URL obfuscation attacks |
| O2 | EfficientNetB0 Visual Detector + pHash + Playwright | Layer 2 | Visual-cloning blind spot |
| O3 | SQLite Threat Repository + Trust Tiers + Override | Layer 3 | User isolation problem |
| O4 | CertStream Bot + Levenshtein + Multi-Signal Scoring | Layer 4 | Reactive-only posture |
| O5 | Confidence-Gated Weighted Fusion Decision Engine | Engine | Single-signal imprecision |
| O6 | Flask API + Caching + Rate Limiting + Dashboard + Extension | Deployment | Expert-only accessibility |

---

## Detailed Objectives

---

### Objective 1 — XGBoost URL Classifier *(Layer 1)*

**Statement**:  
Design and train a Layer 1 XGBoost URL classifier that extracts **twenty-two engineered features** spanning structural, security, and content dimensions, outputs a **calibrated phishing probability score**, and produces **per-prediction SHAP explanations** for interpretability.

**Gap Addressed**: URL obfuscation attacks — machine learning on address-level signals

**Key Technical Specifications**:
- Feature count: **22 features** across structural / security / content dimensions
- Model: **XGBoost gradient-boosted tree**
- Output: **Calibrated probability score** via `CalibratedClassifierCV(method='isotonic')` — Platt scaling applied post-training to ensure scores are true probabilities usable by the Decision Engine
- Explainability: **SHAP (SHapley Additive exPlanations)** via `TreeExplainer` — per-prediction feature importance exposed on the dashboard and API response
- Network calls (WHOIS, DNS): **Async via `asyncio` + `aiodns`** to minimise latency from sequential lookups
- Decision Engine weight: **50%**

**Why calibration matters**: Raw XGBoost `predict_proba()` is overconfident. Without isotonic calibration, the 50% Engine weight is applied to a distorted score — calibration makes the fusion mathematically sound.

**Why SHAP matters**: Transforms Layer 1 from a black box into an explainable system — critical for dissertation defence and user trust.

---

### Objective 2 — Visual Similarity Detector *(Layer 2)*

**Statement**:  
Design a Layer 2 visual similarity detector using **EfficientNetB0** (upgraded from MobileNetV2) with a **perceptual hash (pHash) pre-filter** that captures webpage screenshots via **Playwright** and measures cosine distance against reference visual fingerprints of authentic platforms.

**Gap Addressed**: Visual-cloning blind spot — defeats URL-only classifiers

**Key Technical Specifications**:

**Screenshot capture**:
- Tool: **Playwright** (replaces Selenium) — faster init (~0.5s vs ~3s), native async, no driver version management
- Mode: Headless Chromium

**Two-stage similarity pipeline**:

```
Screenshot captured
       │
       ▼
Stage 1 — pHash Pre-filter (~1ms, CPU-only)
       │
       ├── pHash distance < threshold  →  CLONE DETECTED
       │   (pixel-near-identical copy)     skip CNN, return high score
       │
       └── pHash distance ≥ threshold  →  Stage 2
                                           │
                                           ▼
                               EfficientNetB0 Embedding
                               + Cosine Distance Search
                               against reference fingerprint DB
```

**CNN Feature Extractor**:
- Model: **EfficientNetB0** (upgraded from MobileNetV2)
  - ImageNet Top-1: 77.1% vs MobileNetV2's 71.8% (+5.3%)
  - Parameters: 5.3M — still lightweight
  - Available via `tensorflow.keras.applications.EfficientNetB0`
- Similarity metric: **Cosine distance** on extracted embedding vectors
- Reference store: Embedding vectors of ~50–200 trusted platforms (PayPal, Google, Apple, Amazon, Microsoft, etc.)

**Decision Engine weight**: **30%**

---

### Objective 3 — Collaborative Threat Repository *(Layer 3)*

**Statement**:  
Implement a Layer 3 **trust-tiered** shared SQLite collaborative threat repository with a **hard override rule** — updated by any user's confirmed report, populated by the Layer 4 bot, and queried for every new scan with full override authority for confirmed entries.

**Gap Addressed**: User isolation — individual discoveries converted to platform-wide protection

**Key Technical Specifications**:

**Trust Tier Schema**:

| Tier | Source | Engine Behaviour |
|---|---|---|
| `CONFIRMED` | Admin-verified / cross-reported by multiple users | **Hard override → PHISHING (100%)** |
| `COMMUNITY` | Single user report | Weighted 20% in Decision Engine |
| `BOT_DETECTED` | Layer 4 CertStream bot | Weighted ~10% (lower confidence, unverified) |

**Hard Override Rule**:
```
IF DB lookup → tier = CONFIRMED:
    Return verdict = PHISHING, score = 100
    Skip Layer 1 and Layer 2 inference entirely
ELSE:
    Proceed with weighted fusion
```

**Caching**: URL scan results cached with **24-hour TTL** to eliminate redundant lookups for recently scanned sites.

**Write path**: User confirms phishing → written to DB as `COMMUNITY` → immediately active  
**Read path**: Every scan queries DB before ML inference; `CONFIRMED` entries short-circuit the engine

---

### Objective 4 — Autonomous Domain Surveillance Bot *(Layer 4)*

**Statement**:  
Design a Layer 4 autonomous domain surveillance bot subscribing to **CertStream** (with **Certspotter API** as fallback) that applies **Levenshtein brand-lookalike detection** and a **multi-signal phishing indicator scoring system** to screen newly issued certificates, feeding confirmed suspicious domains into Layer 3.

**Gap Addressed**: Reactive-only posture → proactive threat interception

**Key Technical Specifications**:

**Feed**: CertStream WebSocket (`certstream-python`) with automatic failover to Certspotter API on disconnect

**Multi-Signal Phishing Indicator Scoring**:

| Indicator | Score |
|---|---|
| Brand lookalike — Levenshtein distance ≤ 2 from brand list | +40 |
| Brand keyword present in subdomain | +30 |
| Hyphen count > 3 in domain | +15 |
| Domain registered < 7 days ago | +20 |
| Punycode / homograph (IDN) characters detected | +40 |
| High Shannon entropy in domain name | +15 |
| Suspicious TLD (`.tk`, `.ml`, `.ga`, `.cf`, `.gq`) | +20 |

**Threshold**: Combined score ≥ 60 → flagged as `BOT_DETECTED`, written to Layer 3 DB  
**Brand list**: Curated list of top targeted brands (PayPal, Google, Apple, Amazon, Microsoft, Netflix, Meta, etc.)

**Levenshtein detection example**:
```
paypa1.com     →  distance("paypa1", "paypal") = 1  →  FLAGGED (+40)
g00gle.com     →  distance("g00gle", "google") = 2  →  FLAGGED (+40)
arnazon.com    →  distance("arnazon", "amazon") = 1 →  FLAGGED (+40)
```

**Role in architecture**: Background daemon — no user trigger. Proactive feeder into Layer 3.

---

### Objective 5 — Confidence-Gated Weighted Fusion Decision Engine

**Statement**:  
Implement a **confidence-gated** weighted fusion Decision Engine that short-circuits high-confidence Layer 1 results to skip the expensive Layer 2 CNN step, combining ML, CNN, and database scores at 50%, 30%, and 20% respectively, with a **DB hard override** for confirmed threats.

**Gap Addressed**: Single-signal imprecision — synthesises complementary detection signals

**Processing Flow**:

```
Incoming URL
     │
     ▼
 Layer 3 DB lookup (instant)
     │
     ├── CONFIRMED hit → verdict: PHISHING (100) ← Hard Override, stop
     │
     └── No confirmed hit
              │
              ▼
         Layer 1 — XGBoost
              │
              ├── Score ≥ 0.95 → verdict: PHISHING, skip L2
              ├── Score ≤ 0.05 → verdict: SAFE, skip L2
              │
              └── 0.05 < score < 0.95 → Run Layer 2
                        │
                        ▼
               Stage 1: pHash (~1ms)
                        │
                        └── Stage 2: EfficientNetB0 (if needed)
                                  │
                                  ▼
                    Weighted Fusion:
                    Score = (L1 × 0.50) + (L2 × 0.30) + (L3_community × 0.20)
```

**Verdict Thresholds** *(to be empirically tuned on validation set)*:

| Verdict | Score Range |
|---|---|
| ✅ SAFE | 0 – 30 |
| ⚠️ SUSPICIOUS | 31 – 69 |
| 🚫 PHISHING | 70 – 100 |

**API Response includes**:
- `verdict` — SAFE / SUSPICIOUS / PHISHING
- `score` — 0–100
- `layer_scores` — individual L1, L2, L3 contributions
- `shap_values` — top features that drove the L1 score
- `processing_path` — which layers were invoked (for transparency)

---

### Objective 6 — Deployment: Flask API + Dashboard + Chrome Extension

**Statement**:  
Deploy all components as a **Flask REST API** with **URL result caching**, **rate limiting**, wired to a real-time monitoring dashboard and a Chrome extension for continuous background URL surveillance.

**Gap Addressed**: Expert-only accessibility — makes system usable by non-expert end-users

**Key Technical Specifications**:

**Flask REST API**:
- Result caching: URL hash → (verdict, score, timestamp) with **24-hour TTL**
- Rate limiting: **Flask-Limiter** — 60 requests/minute per IP
- Async layer coordination via `asyncio`
- Endpoints: `/scan`, `/report`, `/stats`, `/history`

**Real-time Dashboard**:
- Live threat feed (recent scans + verdicts)
- Layer score breakdown per scan
- SHAP feature contribution visualisation (from L1)
- Layer 4 bot activity log (new domains flagged)
- DB statistics (total entries, tier breakdown)

**Chrome Extension**:
- Passive background URL surveillance (monitors every navigation event)
- Inline badge showing verdict (🟢 / 🟡 / 🔴)
- Non-blocking — user experience unaffected
- On-click popup: full verdict, score, layer breakdown

---

## 🗺️ Gap → Objective Mapping

| Critical Gap | Addressed By |
|---|---|
| Gap 1 — URL obfuscation attacks | O1 (XGBoost + SHAP + Calibration) |
| Gap 2 — Visual-cloning blind spot | O2 (EfficientNetB0 + pHash + Playwright) |
| Gap 3 — User isolation | O3 (SQLite + Trust Tiers + Override) |
| Gap 4 — Reactive-only detection | O4 (CertStream + Levenshtein + Multi-Signal) |
| Gap 5 — Single-signal imprecision | O5 (Confidence-Gated Fusion Engine) |

---

## 📦 Technology Stack Summary

| Component | Technology |
|---|---|
| Layer 1 Model | XGBoost + `CalibratedClassifierCV` + SHAP |
| Layer 1 Async | `asyncio` + `aiodns` |
| Layer 2 Screenshot | **Playwright** (headless Chromium) |
| Layer 2 Pre-filter | `imagehash` (pHash) |
| Layer 2 CNN | **EfficientNetB0** (TensorFlow/Keras) |
| Layer 3 Database | SQLite |
| Layer 3 Cache | 24-hour in-memory TTL cache |
| Layer 4 Feed | `certstream-python` + Certspotter fallback |
| Layer 4 Detection | `python-Levenshtein` + Shannon entropy |
| Backend API | Flask + Flask-Limiter |
| Frontend | Real-time Dashboard (TBD) + Chrome Extension |

---

*v1 objectives archived in git history. This document is the authoritative version.*  
*Next: System Design*
