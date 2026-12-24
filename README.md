# PhishSentinel

**Hybrid phishing detection system | In active development**

## About the project

PhishSentinel is a research-based cybersecurity project that aims to identify potentially fraudulent websites and warn users before they interact with them. It combines URL analysis, visual comparison of webpages, shared threat intelligence and proactive domain monitoring to assess phishing risk.

The system uses Python, Flask, XGBoost, EfficientNetB0 and SQLite, with a web dashboard and a Chrome extension. Its goal is to make phishing detection more comprehensive, explainable and accessible.

## System Architecture Overview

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
#
# AI-assisted development practices

This project is also an exploration of how AI coding agents can be used to develop a complex software system efficiently. Much of the implementation is generated and refined using GitHub Copilot in VS Code, with an emphasis on minimizing token consumption and maintaining consistent project context.

My role involves defining the problem, developing research-based objectives, reviewing architectural proposals, approving implementation plans and guiding the AI-assisted development process.

The development workflow follows these practices:

- **Research-driven design:** Translate findings from existing phishing detection research into project goals, requirements and a system architecture.
- **Context management:** Maintain structured project documentation so coding agents can understand previous decisions, completed work and remaining tasks across sessions.
- **Human-guided implementation:** Review AI-generated proposals, evaluate trade-offs and approve changes before implementation.
- **Token-efficient prompting:** Use focused prompts, reusable project context and smaller development tasks to reduce unnecessary token usage.
- **Iterative development:** Break the system into manageable milestones, implement individual components and integrate them progressively.
- **Testing and debugging:** Validate functionality through automated tests, API checks and manual testing. Investigate failures and use regression tests to prevent issues from recurring.
- **Continuous documentation:** Track design decisions, implementation progress, technical challenges and improvements throughout development.

## Project documentation

The [project context](project%20context/) directory documents the development journey and serves as a shared context for both the developer and AI coding agents.

| Document | Purpose |
| --- | --- |
| [Objectives](project%20context/objectives.md) | Research goals and intended functionality |
| [System design](project%20context/system_design.md) | Architecture and component design |
| [Proposals](project%20context/proposals.md) | AI-generated suggestions and design considerations |
| [Implementation plan](project%20context/implementation_plan.md) | Development phases and milestones |
| [Progress log](project%20context/progress_log.md) | Decisions, debugging, testing and completed work |
| [Task checklist](project%20context/task.md) | Current progress and remaining work |

Detailed setup and execution instructions are available in [instruction.md](instruction.md).

## Current status

The core detection pipeline and application interfaces are implemented. Further testing, performance benchmarking, threshold tuning and optimization are ongoing. PhishSentinel remains a research prototype and is not intended as a production security solution.

**Developer:** [Arunkumar Choudhary](https://github.com/Arunchoudhary6-7)
