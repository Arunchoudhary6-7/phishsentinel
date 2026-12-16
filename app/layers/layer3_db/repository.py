from urllib.parse import urlparse

from app import db
from app.layers.layer3_db.models import CommunityReport, PhishingURL


TIER_WEIGHTS = {
    "COMMUNITY": 20.0,
    "BOT_DETECTED": 10.0,
    "CONFIRMED": 100.0,
}
TIER_PRIORITY = {"COMMUNITY": 1, "BOT_DETECTED": 2, "CONFIRMED": 3}


def normalize_url(url):
    return url.strip()


def extract_domain(url):
    parsed = urlparse(normalize_url(url))
    return (parsed.hostname or parsed.path.split("/")[0]).lower()


def lookup(url):
    return PhishingURL.query.filter_by(url=normalize_url(url)).first()


def report(
    url,
    verdict="PHISHING",
    source="user_report",
    tier="COMMUNITY",
    final_score=100.0,
    ml_score=None,
    cnn_score=None,
    db_score=None,
):
    if tier not in TIER_WEIGHTS:
        raise ValueError(f"Unsupported confidence tier: {tier}")

    normalized_url = normalize_url(url)
    entry = lookup(normalized_url)
    if entry is None:
        entry = PhishingURL(
            url=normalized_url,
            domain=extract_domain(normalized_url),
            final_score=final_score,
            verdict=verdict,
            confidence_tier=tier,
            source=source,
            ml_score=ml_score,
            cnn_score=cnn_score,
            db_score=db_score,
        )
        db.session.add(entry)
    else:
        entry.report_count += 1
        if TIER_PRIORITY[tier] > TIER_PRIORITY[entry.confidence_tier]:
            entry.confidence_tier = tier
        entry.verdict = verdict
        entry.final_score = final_score
        entry.source = source
        entry.ml_score = ml_score
        entry.cnn_score = cnn_score
        entry.db_score = db_score

    db.session.commit()
    return entry


def hard_override_check(url):
    entry = lookup(url)
    return entry is not None and entry.confidence_tier == "CONFIRMED"


def get_db_score(url):
    entry = lookup(url)
    if entry is None:
        return 0.0
    return TIER_WEIGHTS[entry.confidence_tier]


def submit_community_report(url, reporter_id, scan_result, confirmation_reports=3):
    """Accept one report per device only after a server-side PHISHING scan."""
    if scan_result.get("verdict") != "PHISHING":
        raise ValueError("only URLs detected as PHISHING can be reported")
    if not reporter_id or len(reporter_id) > 128:
        raise ValueError("a valid reporter identity is required")

    normalized_url = normalize_url(url)
    existing_report = CommunityReport.query.filter_by(
        url=normalized_url, reporter_id=reporter_id
    ).first()
    if existing_report:
        return lookup(normalized_url), False, True

    db.session.add(
        CommunityReport(
            url=normalized_url,
            reporter_id=reporter_id,
            scan_score=float(scan_result.get("final_score", 100.0)),
        )
    )
    entry = lookup(normalized_url)
    if entry is None:
        entry = report(
            normalized_url,
            verdict="PHISHING",
            source="community_report",
            tier="COMMUNITY",
            final_score=float(scan_result.get("final_score", 100.0)),
        )

    distinct_reports = CommunityReport.query.filter_by(url=normalized_url).count()
    entry.report_count = distinct_reports
    promoted = distinct_reports >= confirmation_reports
    if promoted:
        entry.confidence_tier = "CONFIRMED"
        entry.final_score = 100.0
        entry.verdict = "PHISHING"
        entry.source = "community_consensus"
    db.session.commit()
    return entry, promoted, False