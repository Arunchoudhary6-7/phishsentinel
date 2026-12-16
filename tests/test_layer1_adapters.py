import asyncio

from app.layers.layer1_xgboost.async_fetcher import collect_url_context, extract_features_with_context
from app.utils.dom_parser import parse_page_features


def test_dom_parser_extracts_content_signals():
    html = """
    <html><body><form><label>Login email</label></form>
    <a href='https://outside.test'>external</a><iframe src='/frame'></iframe>
    <link rel='icon' href='https://cdn.test/icon.ico'>
    <script>document.oncontextmenu = function(e) { e.preventDefault(); }</script>
    </body></html>
    """
    values = parse_page_features(html, "https://target.test/login")

    assert values == {
        "external_link_count": 1,
        "has_login_form": 1,
        "favicon_external": 1,
        "popup_count": 0,
        "has_iframe": 1,
        "right_click_disabled": 1,
    }


def test_async_context_collects_independent_signals():
    async def page_fetcher(_url):
        return {"html": "<form>Login</form>", "redirect_count": 2, "final_url": "https://final.test"}

    async def dns_resolver(_hostname):
        return "203.0.113.10"

    async def whois_lookup(_hostname):
        return 14

    context = asyncio.run(
        collect_url_context(
            "https://target.test/login",
            page_fetcher=page_fetcher,
            dns_resolver=dns_resolver,
            whois_lookup=whois_lookup,
        )
    )

    assert context["domain_age_days"] == 14
    assert context["redirect_count"] == 2
    assert context["dns_address"] == "203.0.113.10"
    assert context["page_features"]["has_login_form"] == 1


def test_enriched_extraction_fails_closed_when_dependency_fails():
    async def failing_fetcher(_url):
        raise RuntimeError("network unavailable")

    async def failing_lookup(_hostname):
        raise RuntimeError("whois unavailable")

    features = asyncio.run(
        extract_features_with_context(
            "https://example.test",
            page_fetcher=failing_fetcher,
            dns_resolver=failing_lookup,
            whois_lookup=failing_lookup,
        )
    )

    assert len(features) == 22
    assert features["domain_age_days"] == 0
    assert features["redirect_count"] == 0