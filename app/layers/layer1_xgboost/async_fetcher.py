import asyncio
import socket
from urllib.parse import urlparse

from app.utils.dom_parser import parse_page_features
from app.utils.whois_client import get_domain_age_days


async def _resolve_dns(hostname):
    if not hostname:
        return None
    try:
        return await asyncio.to_thread(socket.gethostbyname, hostname)
    except (OSError, socket.gaierror):
        return None


async def _fetch_page(url, timeout_seconds=10):
    try:
        import aiohttp

        timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, allow_redirects=True) as response:
                return {
                    "html": await response.text(errors="replace"),
                    "redirect_count": len(response.history),
                    "final_url": str(response.url),
                }
    except Exception:
        return {"html": "", "redirect_count": 0, "final_url": url}


async def collect_url_context(
    url,
    *,
    page_fetcher=None,
    dns_resolver=None,
    whois_lookup=None,
    tranco_rank_lookup=None,
):
    """Collect optional network signals concurrently and fail closed per signal.

    I/O functions are injectable so tests and offline training do not require
    external services. Each function may be synchronous or asynchronous.
    """
    parsed = urlparse(url if "://" in url else f"http://{url}")
    hostname = parsed.hostname or ""
    page_fetcher = page_fetcher or _fetch_page
    dns_resolver = dns_resolver or _resolve_dns
    whois_lookup = whois_lookup or get_domain_age_days

    async def run(function, argument):
        try:
            value = function(argument)
            return await value if asyncio.iscoroutine(value) else value
        except Exception:
            return None

    page_result, dns_result, domain_age = await asyncio.gather(
        run(page_fetcher, url),
        run(dns_resolver, hostname),
        run(whois_lookup, hostname),
    )
    page_result = page_result or {"html": "", "redirect_count": 0, "final_url": url}
    html = page_result.get("html", "")
    return {
        "domain_age_days": max(0, domain_age or 0),
        "tranco_rank": tranco_rank_lookup(hostname) if tranco_rank_lookup else 0,
        "redirect_count": max(0, page_result.get("redirect_count", 0)),
        "dns_address": dns_result,
        "final_url": page_result.get("final_url", url),
        "page_features": parse_page_features(html, url),
    }


async def extract_features_with_context(url, **dependencies):
    from app.layers.layer1_xgboost.feature_extractor import extract_features

    context = await collect_url_context(url, **dependencies)
    return extract_features(
        url,
        domain_age_days=context["domain_age_days"],
        redirect_count=context["redirect_count"],
        tranco_rank=context["tranco_rank"],
        page_features=context["page_features"],
    )