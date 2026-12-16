# 🛡️ PhishSentinel — Project Introduction

> **Document Type**: Introduction  
> **Source**: User-provided project brief (Section 1.2)  
> **Last Updated**: 2026-09-05  
> **Status**: 🟢 Complete

---

## Overview

**PhishSentinel** is a proposed **four-layer hybrid AI-based phishing detection system** designed to address five critical gaps identified in the literature. It combines:

- Machine Learning (ML)
- Deep Learning (DL / CNN)
- Collaborative Threat Intelligence
- Autonomous Web Crawling

...into a single unified architecture, deployable as a:

| Interface | Technology |
|---|---|
| Backend API | Flask REST API |
| User Interface | Real-time Cybersecurity Dashboard |
| Browser Integration | Chrome Browser Extension |

---

## 🏗️ System Architecture — Four Detection Layers

### Layer 1 — XGBoost URL Classifier
> *Machine Learning · Feature Engineering*

- Extracts **22 engineered features** from the submitted URL
- Uses an **XGBoost gradient-boosted tree** to compute a phishing probability score
- Operates purely on the URL string — fast, low-overhead first pass
- **Weight in Decision Engine: 50%**

---

### Layer 2 — MobileNetV2 CNN Visual Analysis
> *Deep Learning · Computer Vision*

- Captures a **screenshot** of the target website
- Uses a **CNN (MobileNetV2)** to detect visual cloning
- Compares against a **reference database of trusted platform screenshots**
- Catches visually identical spoofed pages that may have clean URLs
- **Weight in Decision Engine: 30%**

---

### Layer 3 — Collaborative Threat Intelligence Database
> *Community Intelligence · SQLite*

- A **shared SQLite database** of confirmed phishing reports
- Any user's confirmed report **immediately protects all other users**
- No fresh ML inference required for known threats — instant lookup
- Acts as a collective memory layer
- **Weight in Decision Engine: 20%**

---

### Layer 4 — Autonomous Web Crawling Bot
> *Proactive Detection · CertStream · SSL Certificate Transparency Logs*

- A **CertStream-based bot** monitoring SSL certificate transparency logs in real time
- Proactively detects **newly registered phishing domains** before users encounter them
- Feeds discoveries into the Threat Intelligence Database (Layer 3)
- Operates as a background daemon — no user trigger needed

> ⚠️ **Note**: Layer 4 feeds *into* Layer 3 rather than contributing a direct score to the Decision Engine. It is a **proactive feeder layer**, not a scoring layer.

---

## ⚖️ Decision Engine

Combines scores from all active scoring layers:

```
Final Score = (ML Score × 0.50) + (CNN Score × 0.30) + (DB Score × 0.20)
```

| Layer | Weight | Source |
|---|---|---|
| Layer 1 — XGBoost | 50% | URL feature analysis |
| Layer 2 — MobileNetV2 | 30% | Visual screenshot analysis |
| Layer 3 — DB Lookup | 20% | Collaborative threat intelligence |

### Verdicts

| Verdict | Meaning |
|---|---|
| ✅ SAFE | Low phishing probability |
| ⚠️ SUSPICIOUS | Ambiguous — caution advised |
| 🚫 PHISHING | High confidence — block recommended |

**Threat Score Range**: `0% → 100%`

---

## 🎯 Problem Statement

PhishSentinel is designed to address **five critical gaps** identified in the literature review *(details to be provided with Objectives)*.

---

## 💡 Agent Observations & Suggestions

### ✅ Strengths Noted
- The **layered hybrid approach** is a strong design — each layer catches different attack vectors
- **Layer 4 (CertStream)** is particularly forward-thinking — proactive detection is rare in academic projects
- **MobileNetV2** is a smart choice for CNN — lightweight, pre-trainable, mobile-friendly
- The **browser extension** gives this real-world usability beyond a research prototype

### 🔍 Open Questions / Suggestions to Consider
1. **Layer 4 → Layer 3 relationship**: The CertStream bot feeds the DB. Should discovered domains be flagged differently (e.g., `suspected` vs `confirmed`) to preserve DB layer accuracy weighting?
2. **CNN Screenshot latency**: Taking a live screenshot per request adds latency. Consider a **caching strategy** for recently visited sites.
3. **DB weight at 20%**: Since DB hits represent *confirmed* phishing (highest confidence), should there be an **override mechanism** — e.g., a DB hit automatically returns `PHISHING` regardless of ML/CNN scores?
4. **5 critical gaps**: Once shared, these should directly map to which layer addresses each gap — useful for the dissertation.
5. **Threshold tuning**: What score boundaries define SAFE / SUSPICIOUS / PHISHING? This will matter significantly for false positive rate.

---

*Next: Awaiting Objectives (Section 1.3 or equivalent)*
