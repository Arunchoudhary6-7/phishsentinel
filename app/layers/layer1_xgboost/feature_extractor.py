import ipaddress
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from app.layers.layer3_db.repository import extract_domain


FEATURE_NAMES = (
    "url_length",
    "dot_count",
    "hyphen_count",
    "subdomain_depth",
    "has_ip_address",
    "slash_count",
    "special_char_count",
    "url_entropy",
    "has_https",
    "suspicious_tld",
    "domain_age_days",
    "brand_in_subdomain",
    "brand_in_path",
    "redirect_count",
    "typosquatting_score",
    "tranco_rank",
    "external_link_count",
    "has_login_form",
    "favicon_external",
    "popup_count",
    "has_iframe",
    "right_click_disabled",
)

SUSPICIOUS_TLDS = {"xyz", "tk", "pw", "ml", "ga", "cf", "gq"}
BRAND_LIST_PATH = Path(__file__).resolve().parents[3] / "data" / "brand_list.json"


@lru_cache(maxsize=1)
def _load_brands():
    try:
        return json.loads(BRAND_LIST_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _entropy(value):
    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def _is_ip_address(hostname):
    try:
        ipaddress.ip_address(hostname)
        return 1
    except ValueError:
        return 0


def _levenshtein(left, right):
    if len(left) < len(right):
        left, right = right, left
    if not right:
        return len(left)
    previous = list(range(len(right) + 1))
    for left_index, left_char in enumerate(left, start=1):
        current = [left_index]
        for right_index, right_char in enumerate(right, start=1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[right_index] + 1,
                    previous[right_index - 1] + (left_char != right_char),
                )
            )
        previous = current
    return previous[-1]


def _typosquatting_score(domain, brands):
    registrable_label = domain.split(".")[-2] if domain.count(".") else domain
    labels = [label for label in re.split(r"[-_]", registrable_label) if label]
    if not labels:
        return 0
    distances = [_levenshtein(label, brand) for label in labels for brand in brands]
    if not distances:
        return 0
    closest = min(distances)
    return max(0, 3 - closest) / 3


def extract_features(
    url,
    *,
    domain_age_days=0,
    redirect_count=0,
    tranco_rank=0,
    page_features=None,
):
    """Return the 22-model-input feature values for a URL.

    ``page_features`` may provide DOM-derived values when a browser fetch is
    available. Missing network or page signals intentionally default to zero.
    """
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url must be a non-empty string")

    normalized_url = url.strip()
    parsed = urlparse(normalized_url if "://" in normalized_url else f"http://{normalized_url}")
    hostname = (parsed.hostname or "").lower()
    domain = extract_domain(normalized_url)
    labels = [label for label in hostname.split(".") if label]
    subdomain = ".".join(labels[:-2]) if len(labels) > 2 else ""
    path_and_query = f"{parsed.path}?{parsed.query}" if parsed.query else parsed.path
    brands = _load_brands()
    page_features = page_features or {}
    tld = labels[-1] if labels else ""

    brand_in_subdomain = int(any(brand in subdomain for brand in brands))
    brand_in_path = int(any(brand in path_and_query.lower() for brand in brands))
    features = {
        "url_length": len(normalized_url),
        "dot_count": normalized_url.count("."),
        "hyphen_count": hostname.count("-"),
        "subdomain_depth": max(0, len(labels) - 2),
        "has_ip_address": _is_ip_address(hostname),
        "slash_count": parsed.path.strip("/").count("/"),
        "special_char_count": sum(normalized_url.count(char) for char in "@%= ?"),
        "url_entropy": _entropy(normalized_url),
        "has_https": int(parsed.scheme.lower() == "https"),
        "suspicious_tld": int(tld in SUSPICIOUS_TLDS),
        "domain_age_days": max(0, domain_age_days),
        "brand_in_subdomain": brand_in_subdomain,
        "brand_in_path": brand_in_path,
        "redirect_count": max(0, redirect_count),
        "typosquatting_score": _typosquatting_score(domain, brands),
        "tranco_rank": max(0, tranco_rank),
        "external_link_count": max(0, page_features.get("external_link_count", 0)),
        "has_login_form": int(bool(page_features.get("has_login_form", False))),
        "favicon_external": int(bool(page_features.get("favicon_external", False))),
        "popup_count": max(0, page_features.get("popup_count", 0)),
        "has_iframe": int(bool(page_features.get("has_iframe", False))),
        "right_click_disabled": int(bool(page_features.get("right_click_disabled", False))),
    }
    return {name: features[name] for name in FEATURE_NAMES}