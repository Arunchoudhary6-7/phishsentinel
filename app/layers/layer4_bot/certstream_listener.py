import asyncio
import json

import aiohttp

from app import db
from app.layers.layer3_db.models import BotDetection
from app.layers.layer3_db.repository import report
from app.layers.layer4_bot.indicator_scorer import score_domain


def domains_from_certstream_event(event):
    leaf_certificate = event.get("data", {}).get("leaf_cert", {})
    domains = leaf_certificate.get("all_domains", [])
    return [domain.lower().lstrip("*.") for domain in domains if isinstance(domain, str) and domain.strip()]


def persist_bot_detection(domain, scoring, scan_result=None, certificate_cn=None):
    promoted = bool(scan_result and scan_result.get("verdict") == "PHISHING")
    detection = BotDetection(
        domain=domain,
        certificate_cn=certificate_cn,
        indicator_score=scoring["score"],
        indicators_triggered=json.dumps(scoring["indicators"]),
        levenshtein_match=(scoring["indicators"][0].get("detail", {}).get("brand") if scoring["indicators"] else None),
        promoted_to_phishing=promoted,
    )
    db.session.add(detection)
    if promoted:
        report(
            f"https://{domain}",
            verdict="PHISHING",
            source="crawler_bot",
            tier="BOT_DETECTED",
            final_score=float(scan_result.get("final_score", 100.0)),
        )
    else:
        db.session.commit()
    return detection


def process_domain(domain, *, scan=None, domain_age_days=None, brands=None, certificate_cn=None):
    scoring = score_domain(domain, domain_age_days=domain_age_days, brands=brands)
    if not scoring["flagged"]:
        return {"domain": scoring["domain"], "flagged": False, "promoted": False, "scoring": scoring}
    scan_result = scan(f"https://{scoring['domain']}") if scan else None
    detection = persist_bot_detection(scoring["domain"], scoring, scan_result, certificate_cn)
    return {
        "domain": scoring["domain"],
        "flagged": True,
        "promoted": detection.promoted_to_phishing,
        "scoring": scoring,
    }


async def poll_certspotter(url, *, session=None):
    owns_session = session is None
    session = session or aiohttp.ClientSession()
    try:
        async with session.get(url, timeout=15) as response:
            response.raise_for_status()
            return await response.json()
    finally:
        if owns_session:
            await session.close()


def process_certstream_event(event, *, scan=None, domain_age_days=None, brands=None):
    results = []
    for domain in domains_from_certstream_event(event):
        results.append(process_domain(domain, scan=scan, domain_age_days=domain_age_days, brands=brands))
    return results


async def consume_certstream(
    ws_url,
    event_handler,
    *,
    session=None,
    reconnect_delay=2,
    max_reconnects=3,
    max_events=None,
):
    """Consume CertStream JSON events with bounded reconnects.

    The caller owns lifecycle and can supply an application-context-aware
    handler. This function never starts implicitly with the Flask app.
    """
    owns_session = session is None
    session = session or aiohttp.ClientSession()
    reconnects = 0
    events_seen = 0
    try:
        while reconnects <= max_reconnects and (max_events is None or events_seen < max_events):
            try:
                async with session.ws_connect(ws_url, heartbeat=30) as websocket:
                    reconnects = 0
                    async for message in websocket:
                        if message.type != aiohttp.WSMsgType.TEXT:
                            continue
                        event = json.loads(message.data)
                        result = event_handler(event)
                        if asyncio.iscoroutine(result):
                            await result
                        events_seen += 1
                        if max_events is not None and events_seen >= max_events:
                            break
            except (aiohttp.ClientError, asyncio.TimeoutError, json.JSONDecodeError):
                reconnects += 1
                if reconnects <= max_reconnects:
                    await asyncio.sleep(reconnect_delay)
    finally:
        if owns_session:
            await session.close()
    return events_seen