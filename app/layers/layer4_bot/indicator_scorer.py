import math
import re
from urllib.parse import urlparse

from app.layers.layer4_bot.brand_detector import detect_brand_lookalike


SUSPICIOUS_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "pw"}


def _entropy(value):
    if not value:
        return 0.0
    counts = {char: value.count(char) for char in set(value)}
    return -sum((count / len(value)) * math.log2(count / len(value)) for count in counts.values())


def score_domain(domain, *, domain_age_days=None, brands=None):
    parsed = urlparse(domain if "://" in domain else f"https://{domain}")
    hostname = (parsed.hostname or domain).lower().rstrip(".")
    labels = hostname.split(".")
    registrable = labels[-2] if len(labels) >= 2 else hostname
    subdomain = ".".join(labels[:-2])
    score = 0
    indicators = []
    match = detect_brand_lookalike(hostname, brands=brands)
    if match:
        score += 40
        indicators.append({"name": "brand_lookalike", "points": 40, "detail": match})
    if any(brand in subdomain for brand in (brands or [])):
        score += 30
        indicators.append({"name": "brand_in_subdomain", "points": 30})
    if hostname.count("-") > 3:
        score += 15
        indicators.append({"name": "excessive_hyphens", "points": 15})
    if domain_age_days is not None and domain_age_days < 7:
        score += 20
        indicators.append({"name": "new_domain", "points": 20})
    if "xn--" in hostname or any(ord(char) > 127 for char in hostname):
        score += 40
        indicators.append({"name": "idn_homograph", "points": 40})
    if _entropy(registrable) > 3.5:
        score += 15
        indicators.append({"name": "high_entropy", "points": 15})
    if labels and labels[-1] in SUSPICIOUS_TLDS:
        score += 20
        indicators.append({"name": "suspicious_tld", "points": 20})
    return {"domain": hostname, "score": score, "threshold": 60, "flagged": score >= 60, "indicators": indicators}