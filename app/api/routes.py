from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text
from sqlalchemy import func

from app import db
from app.engine.decision_engine import DecisionEngine
from app.layers.layer1_xgboost.feature_extractor import extract_features
from app.layers.layer3_db import cache
from app.layers.layer3_db.models import BotDetection, CommunityReport, PhishingURL
from app.layers.layer3_db.repository import report, submit_community_report
from app.runtime_status import get_runtime_status
from app.layers.layer4_bot.indicator_scorer import score_domain
from app.layers.layer4_bot.certstream_listener import process_certstream_event, process_domain
from app.layers.layer2_cnn.screenshot import capture_screenshot
import asyncio
import base64


api = Blueprint("api", __name__)
decision_engine = DecisionEngine()


@api.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        database_status = "connected"
        status_code = 200
    except Exception:
        db.session.rollback()
        database_status = "unavailable"
        status_code = 503

    return jsonify({"status": "ok" if status_code == 200 else "error", "db": database_status}), status_code


@api.get("/runtime")
def runtime():
    return jsonify(get_runtime_status(current_app.config))


@api.post("/bot/score")
def bot_score():
    payload = request.get_json(silent=True) or {}
    domain = payload.get("domain")
    if not isinstance(domain, str) or not domain.strip():
        return jsonify({"error": "domain is required"}), 400
    return jsonify(score_domain(domain.strip(), domain_age_days=payload.get("domain_age_days")))


@api.post("/bot/process")
def bot_process():
    payload = request.get_json(silent=True) or {}
    domain = payload.get("domain")
    if not isinstance(domain, str) or not domain.strip():
        return jsonify({"error": "domain is required"}), 400
    try:
        result = process_domain(domain.strip(), scan=decision_engine.scan)
    except RuntimeError as error:
        return jsonify({"error": "MODEL_UNAVAILABLE", "message": str(error)}), 503
    return jsonify(result)


@api.post("/bot/event")
def bot_event():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload.get("data"), dict):
        return jsonify({"error": "CertStream event data is required"}), 400
    try:
        return jsonify({"processed": process_certstream_event(payload, scan=decision_engine.scan)})
    except RuntimeError as error:
        return jsonify({"error": "MODEL_UNAVAILABLE", "message": str(error)}), 503


@api.get("/bot/recent")
def bot_recent():
    detections = BotDetection.query.order_by(BotDetection.detected_at.desc()).limit(25).all()
    return jsonify(
        [
            {
                "domain": detection.domain,
                "indicator_score": detection.indicator_score,
                "promoted": detection.promoted_to_phishing,
                "detected_at": detection.detected_at.isoformat(),
            }
            for detection in detections
        ]
    )


@api.post("/visual/analyze")
def visual_analyze():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "url is required"}), 400
    if decision_engine.visual_analyser is None:
        return jsonify({"error": "VISUAL_MODEL_UNAVAILABLE", "message": "Layer 2 reference analyzer is not loaded"}), 503
    return jsonify(decision_engine._visual_analysis(url.strip()))


@api.post("/visual/screenshot")
def visual_screenshot():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "url is required"}), 400
    screenshot = asyncio.run(capture_screenshot(url.strip()))
    if screenshot is None:
        return jsonify({"error": "SCREENSHOT_UNAVAILABLE", "message": "The page could not be captured"}), 502
    return jsonify({"url": url.strip(), "image": "data:image/png;base64," + base64.b64encode(screenshot).decode("ascii")})


@api.post("/cache/clear")
def clear_cache():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "url is required"}), 400
    return jsonify({"cleared": cache.clear_cached(url)})


@api.post("/report")
def create_report():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "url is required"}), 400

    reporter_id = request.headers.get("X-Device-ID", "").strip()
    scan_result = cache.get_cached(url)
    if scan_result is None:
        return jsonify({"error": "SCAN_REQUIRED", "message": "scan this URL before reporting it"}), 409
    if scan_result.get("verdict") != "PHISHING":
        return jsonify({"error": "SAFE_URL_REPORT_BLOCKED", "message": "only URLs detected as PHISHING can be reported"}), 422
    try:
        entry, promoted, duplicate = submit_community_report(
            url,
            reporter_id,
            scan_result,
            confirmation_reports=current_app.config.get("COMMUNITY_CONFIRMATION_REPORTS", 3),
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    return jsonify({"status": "already_reported" if duplicate else "reported", "tier": entry.confidence_tier, "promoted_to_confirmed": promoted}), 200 if duplicate else 201


@api.get("/stats")
def stats():
    tier_counts = dict(
        db.session.query(PhishingURL.confidence_tier, func.count(PhishingURL.id))
        .group_by(PhishingURL.confidence_tier)
        .all()
    )
    return jsonify(
        {
            "total": sum(tier_counts.values()),
            "confirmed": tier_counts.get("CONFIRMED", 0),
            "community": tier_counts.get("COMMUNITY", 0),
            "bot_detected": tier_counts.get("BOT_DETECTED", 0),
            "bot_detections": BotDetection.query.count(),
            "community_reports": CommunityReport.query.count(),
        }
    )


@api.get("/history")
def history():
    entries = PhishingURL.query.order_by(PhishingURL.last_seen.desc()).limit(50).all()
    return jsonify(
        [
            {
                "url": entry.url,
                "domain": entry.domain,
                "verdict": entry.verdict,
                "confidence_tier": entry.confidence_tier,
                "reported_at": entry.reported_at.isoformat(),
            }
            for entry in entries
        ]
    )


@api.post("/features")
def features():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "url is required"}), 400

    try:
        values = extract_features(url)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    return jsonify({"url": url.strip(), "feature_count": len(values), "features": values})


@api.post("/scan")
def scan():
    payload = request.get_json(silent=True) or {}
    url = payload.get("url")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "url is required"}), 400

    try:
        return jsonify(decision_engine.scan(url, force_visual=bool(payload.get("force_visual", False))))
    except RuntimeError as error:
        return jsonify({"error": "MODEL_UNAVAILABLE", "message": str(error)}), 503
    except ValueError as error:
        return jsonify({"error": str(error)}), 400