# 💡 PhishSentinel — Proposed Improvements

> **Document Type**: Agent Proposals (Approved ADOPT/CONSIDER Scope)
> **Last Updated**: 2026-12-28
> **Status**: Approved for implementation (ADOPT and CONSIDER items)
>
> **Approval update — 2026-12-28**: The user approved every proposal tagged
> **ADOPT** or **CONSIDER**. Items tagged **OPTIONAL** remain deferred, and
> **KEEP AS-IS** items require no change.

---

## How to Read This Document

Each proposal is categorized by **impact vs. effort** for a final-year project scope:

| Tag | Meaning |
|---|---|
| 🟢 **ADOPT** | High impact, low effort — recommend unconditionally |
| 🟡 **CONSIDER** | High impact, moderate effort — strongly suggest |
| 🔵 **OPTIONAL** | Nice-to-have — only if time permits |
| ❌ **KEEP AS-IS** | Original method is optimal — no change needed |

---

## Layer 1 — XGBoost URL Classifier

### ❌ XGBoost — Keep as-is
XGBoost remains a top performer on tabular, engineered-feature datasets. No replacement needed.

---

### 🟢 ADOPT — Add SHAP Explainability
**Problem**: XGBoost is a black box — the dissertation cannot explain *why* a URL was flagged.  
**Proposal**: Integrate `shap` library to produce per-prediction feature importance explanations.  
**Advantage**: 
- Makes the classifier academically defensible
- Dashboard can show users *which features* triggered the flag (e.g., "URL contains IP address", "Domain registered < 7 days ago")
- Adds a novel explainable-AI (XAI) dimension to the project — strong for a dissertation

**Implementation**: 2–3 lines of code, no architecture change.
```python
import shap
explainer = shap.TreeExplainer(xgb_model)
shap_values = explainer.shap_values(X)
```

---

### 🟢 ADOPT — Probability Calibration (Platt Scaling)
**Problem**: Raw XGBoost `predict_proba()` outputs are not true calibrated probabilities — they tend to be overconfident.  
**Proposal**: Wrap the XGBoost model with `CalibratedClassifierCV(method='isotonic')` from scikit-learn.  
**Advantage**: The Decision Engine relies on a *calibrated* probability. Without calibration, the 50% weight assigned to Layer 1 can dominate incorrectly.  
**Note**: Objective 1 already mentions "calibrated score" — this makes the implementation explicitly correct.

---

### 🟡 CONSIDER — Async WHOIS/DNS Lookups
**Problem**: Some of the 22 features require WHOIS and DNS lookups — these are network calls that add 200–800ms latency per request.  
**Proposal**: Use `asyncio` + `aiodns` to run DNS/WHOIS lookups concurrently rather than sequentially.  
**Advantage**: Significantly reduces Layer 1 response time, keeping the API snappy.

---

## Layer 2 — MobileNetV2 Visual Similarity Detector

### 🟡 CONSIDER — EfficientNetB0 over MobileNetV2
**Problem**: MobileNetV2 was designed for on-device mobile inference. EfficientNetB0 was specifically designed to maximise accuracy-per-parameter and consistently outperforms MobileNetV2 on visual tasks.  

| Model | Top-1 Accuracy (ImageNet) | Parameters | Inference Speed |
|---|---|---|---|
| MobileNetV2 | 71.8% | 3.4M | Very fast |
| **EfficientNetB0** | **77.1%** | 5.3M | Fast |
| EfficientNetB3 | 81.6% | 12M | Moderate |

**Proposal**: Replace MobileNetV2 with **EfficientNetB0** as the feature extractor.  
**Advantage**: +5.3% representational accuracy with only 1.9M extra parameters — still lightweight. Better visual embeddings = more reliable cosine distance scores.  
**Risk**: Minimal. Both are available in `tensorflow.keras.applications`. Same training pipeline.

---

### 🟢 ADOPT — Perceptual Hash (pHash) Pre-Filter
**Problem**: Running a full CNN embedding + cosine similarity search for every scan is expensive and slow.  
**Proposal**: Add a **perceptual hash pre-filter** using `imagehash` library as a fast O(1) first pass before CNN inference.  

```
Incoming screenshot
    │
    ▼
pHash computed (~1ms)
    │
    ├── pHash distance < threshold → CLONE DETECTED (skip CNN) → High score
    │
    └── pHash distance ≥ threshold → Run CNN embedding + cosine distance
```

**Advantage**:
- Catches pixel-near-identical clones in ~1ms — no GPU needed
- CNN is reserved for subtler visual similarities
- Dramatically reduces average Layer 2 latency

---

### 🟢 ADOPT — Playwright over Selenium for Screenshots
**Problem**: Selenium is heavy, slow to initialize, and notoriously flaky. It requires a browser driver binary that must be version-matched to the installed browser.  
**Proposal**: Replace Selenium with **Playwright** (`playwright` Python library) for headless screenshot capture.  

| | Selenium | Playwright |
|---|---|---|
| Init time | ~2–4s | ~0.5–1s |
| Stability | Flaky | Reliable |
| Async support | Poor | Native (`async/await`) |
| Installation | Driver matching required | `playwright install` |
| Headless quality | Good | Excellent |

**Advantage**: Faster, more reliable screenshots. Native async support fits the Flask async model.

---

### 🔵 OPTIONAL — FAISS for Embedding Similarity Search
**Problem**: As the reference visual database grows, linear cosine distance scan becomes slow (O(n)).  
**Proposal**: Use **FAISS** (Facebook AI Similarity Search) for approximate nearest-neighbour search on embeddings.  
**Advantage**: Sub-millisecond search even at millions of embeddings.  
**Recommendation**: Not needed for the project's reference database size (~50–200 trusted platforms), but worth mentioning in the dissertation as a scalability path.

---

## Layer 3 — SQLite Collaborative Threat Repository

### 🟢 ADOPT — DB Hard Override Rule
**Problem**: A confirmed phishing entry in the DB (100% certainty) still only contributes 20% to the final score. A clean ML+CNN score (e.g., 0.3 + 0.0) could produce a non-PHISHING verdict for a known phishing site.  
**Proposal**: Add a **hard override rule** in the Decision Engine:

```
IF DB lookup → confirmed PHISHING match:
    RETURN verdict = PHISHING, score = 100, skip ML+CNN
ELSE:
    Proceed with weighted fusion
```

**Advantage**: Eliminates false negatives for *known* threats. DB hits are ground truth — they should dominate.

---

### 🟢 ADOPT — Trust-Tiered Reporting
**Problem**: Not all user reports are equal — a user could accidentally (or maliciously) report a legitimate site as phishing.  
**Proposal**: Add a `confidence_tier` field to DB entries:

| Tier | Source | DB Weight |
|---|---|---|
| `CONFIRMED` | Verified by admin / cross-reported | Full override |
| `COMMUNITY` | Single user report | Weighted (current 20%) |
| `BOT_DETECTED` | Layer 4 CertStream bot | Weighted (lower, ~10%) |

**Advantage**: Prevents DB poisoning. Bot-detected entries (unconfirmed) don't carry the same weight as human-confirmed reports.

---

### 🟡 CONSIDER — Redis Cache in Front of SQLite
**Problem**: Every scan queries SQLite — under load this creates I/O bottlenecks.  
**Proposal**: Add a **Redis** in-memory cache for the most recently seen / most frequently queried URLs.  

```
Scan request → Redis cache check (~0.1ms)
    │
    ├── Cache HIT → return cached verdict instantly
    │
    └── Cache MISS → query SQLite → cache result → return verdict
```

**Advantage**: Near-zero latency for repeat lookups. Natural fit for a threat intelligence layer.  
**Consideration**: Adds Redis as a dependency. Only adopt if deployment target has Redis available.

---

## Layer 4 — CertStream Domain Surveillance Bot

### 🟢 ADOPT — Levenshtein Distance for Brand Lookalike Detection
**Problem**: The current design mentions screening for "phishing indicators" but doesn't specify the detection logic.  
**Proposal**: Use **Levenshtein edit distance** against a curated brand list to flag lookalike domains.

```python
from Levenshtein import distance
brand_list = ["paypal", "google", "apple", "amazon", "microsoft", ...]
# Flag if edit distance ≤ 2 from any brand name
```

**Examples caught**: `paypa1.com` (distance=1), `g00gle.com` (distance=2), `arnazon.com` (distance=1)  
**Advantage**: Precise, fast, well-understood algorithm. Easy to tune the distance threshold.

---

### 🟢 ADOPT — Multi-Signal Phishing Indicator Scoring for Bot
**Problem**: Single-indicator flagging produces false positives (e.g., `payroll-solutions.com` contains "paypal"-ish substring).  
**Proposal**: Score each new certificate against multiple indicators:

| Indicator | Score |
|---|---|
| Brand lookalike (Levenshtein ≤ 2) | +40 |
| Brand keyword in subdomain | +30 |
| Hyphen count > 3 in domain | +15 |
| Domain registered < 7 days ago | +20 |
| Punycode / homograph characters | +40 |
| High Shannon entropy | +15 |
| TLD is `.tk`, `.ml`, `.ga`, `.cf` | +20 |

Only add to DB if combined score exceeds a threshold.  
**Advantage**: Dramatically reduces false positives from the bot. Mirrors how the real PhishTank/SURBL pipelines work.

---

### 🟡 CONSIDER — Certspotter as CertStream Fallback
**Problem**: The public CertStream WebSocket (`wss://certstream.calidog.io`) is a community-run service that experiences downtime.  
**Proposal**: Implement **Certspotter API** (sslmate.com/certspotter) as an automatic fallback when CertStream is unreachable.  
**Advantage**: Bot resilience — Layer 4 doesn't go blind during CertStream outages.

---

## Decision Engine

### 🟢 ADOPT — Layer Confidence-Gated Processing
**Problem**: Layer 2 (screenshot + CNN) always runs regardless of Layer 1's result — wasteful when L1 is highly confident.  
**Proposal**: Implement **confidence-gated sequential processing**:

```
L1 Score ≥ 0.95  →  Return PHISHING immediately (skip L2, very high confidence)
L1 Score ≤ 0.05  →  Return SAFE immediately (skip L2, very high confidence)
0.05 < L1 < 0.95 →  Run L2 (CNN) for disambiguation
```

**Advantage**: Dramatically reduces average response latency. L2 (screenshot + CNN) is the slowest step (~3–8s). This skips it in clear-cut cases.

---

### 🔵 OPTIONAL — Dempster-Shafer Fusion
**Problem**: Simple weighted average assumes layers are independent — they may correlate.  
**Proposal**: Replace weighted average with **Dempster-Shafer Theory of Evidence** for fusion.  
**Advantage**: Theoretically more rigorous score combination that handles uncertainty and non-independence.  
**Recommendation**: Mention in dissertation as a future improvement. Implement only if time allows — adds complexity.

---

## Deployment (Layer 6)

### 🟢 ADOPT — URL Result Caching
**Problem**: The same URLs will be scanned repeatedly (e.g., google.com, facebook.com). Running the full pipeline every time is wasteful.  
**Proposal**: Cache scan results (URL hash → verdict + score + timestamp) with a **TTL of 24 hours**.  
**Advantage**: Near-zero cost for repeated lookups of trusted/known sites.

---

### 🟢 ADOPT — API Rate Limiting
**Problem**: No rate limiting means the API is vulnerable to flooding and abuse.  
**Proposal**: Implement **Flask-Limiter** (e.g., 60 requests/minute per IP).  
**Advantage**: Protects the system. Essential for any production-grade Flask API.

---

## Summary — Proposed Changes

| Proposal | Layer | Tag | Effort |
|---|---|---|---|
| SHAP Explainability | L1 | 🟢 ADOPT | Low |
| Platt Scaling / Calibration | L1 | 🟢 ADOPT | Low |
| Async WHOIS/DNS | L1 | 🟡 CONSIDER | Medium |
| EfficientNetB0 over MobileNetV2 | L2 | 🟡 CONSIDER | Low |
| pHash Pre-filter | L2 | 🟢 ADOPT | Low |
| Playwright over Selenium | L2 | 🟢 ADOPT | Low |
| FAISS for embedding search | L2 | 🔵 OPTIONAL | Medium |
| DB Hard Override Rule | L3 | 🟢 ADOPT | Low |
| Trust-Tiered Reporting | L3 | 🟢 ADOPT | Low |
| Redis Cache | L3 | 🟡 CONSIDER | Medium |
| Levenshtein Brand Detection | L4 | 🟢 ADOPT | Low |
| Multi-Signal Bot Scoring | L4 | 🟢 ADOPT | Low |
| Certspotter Fallback | L4 | 🟡 CONSIDER | Low |
| Confidence-Gated Processing | Engine | 🟢 ADOPT | Low |
| Dempster-Shafer Fusion | Engine | 🔵 OPTIONAL | High |
| URL Result Caching | Deploy | 🟢 ADOPT | Low |
| API Rate Limiting | Deploy | 🟢 ADOPT | Low |

---

> **Awaiting user approval. Once approved, objectives.md and system_design.md will be updated to reflect accepted changes.**
