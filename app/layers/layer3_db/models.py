from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint

from app import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PhishingURL(db.Model):
    __tablename__ = "phishing_urls"

    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.Text, nullable=False, unique=True)
    domain = db.Column(db.Text, nullable=False, index=True)
    final_score = db.Column(db.Float, nullable=False, default=0)
    verdict = db.Column(db.Text, nullable=False)
    confidence_tier = db.Column(db.Text, nullable=False, default="COMMUNITY", index=True)
    report_count = db.Column(db.Integer, nullable=False, default=1)
    source = db.Column(db.Text)
    ml_score = db.Column(db.Float)
    cnn_score = db.Column(db.Float)
    db_score = db.Column(db.Float)
    reported_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    last_seen = db.Column(db.DateTime, nullable=False, default=utcnow)
    expires_at = db.Column(db.DateTime)


class CommunityReport(db.Model):
    __tablename__ = "community_reports"
    __table_args__ = (UniqueConstraint("url", "reporter_id", name="uq_report_url_reporter"),)

    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.Text, nullable=False, index=True)
    reporter_id = db.Column(db.String(128), nullable=False)
    scan_score = db.Column(db.Float, nullable=False)
    reported_at = db.Column(db.DateTime, nullable=False, default=utcnow)


class ScanCache(db.Model):
    __tablename__ = "scan_cache"

    url_hash = db.Column(db.String(64), primary_key=True)
    url = db.Column(db.Text, nullable=False)
    verdict = db.Column(db.Text, nullable=False)
    final_score = db.Column(db.Float, nullable=False)
    layer_scores = db.Column(db.Text)
    cached_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)


class BotDetection(db.Model):
    __tablename__ = "bot_detections"

    id = db.Column(db.Integer, primary_key=True)
    domain = db.Column(db.Text, nullable=False)
    certificate_cn = db.Column(db.Text)
    indicator_score = db.Column(db.Integer, nullable=False)
    indicators_triggered = db.Column(db.Text)
    levenshtein_match = db.Column(db.Text)
    detected_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    promoted_to_phishing = db.Column(db.Boolean, nullable=False, default=False)