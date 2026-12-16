import asyncio
from datetime import datetime, timezone

from app.layers.layer1_xgboost.async_fetcher import collect_url_context
from app.utils.tranco import TrancoRankLoader
from app.utils.whois_client import domain_age_from_creation_date, get_domain_age_days


def test_tranco_loader_reads_ranked_domains(tmp_path):
    path = tmp_path / "tranco.csv"
    path.write_text("rank,domain\n1,google.com\n42,example.org.\n", encoding="utf-8")

    loader = TrancoRankLoader(path)

    assert loader.get_rank("google.com") == 1
    assert loader.get_rank("example.org") == 42
    assert loader.get_rank("unknown.test") == 0


def test_whois_age_parses_dates_and_fails_closed():
    now = datetime(2026, 9, 7, tzinfo=timezone.utc)
    assert domain_age_from_creation_date("2026-09-01T00:00:00+00:00", now) == 6

    async def lookup(_domain):
        return {"creation_date": "2026-09-01T00:00:00+00:00"}

    assert asyncio.run(get_domain_age_days("example.test", lookup=lookup, now=now)) == 6
    assert asyncio.run(get_domain_age_days("example.test", lookup=lambda _domain: None, now=now)) == 0


def test_context_includes_tranco_rank():
    async def page_fetcher(_url):
        return {"html": "", "redirect_count": 0, "final_url": _url}

    context = asyncio.run(
        collect_url_context(
            "https://google.com",
            page_fetcher=page_fetcher,
            dns_resolver=lambda _hostname: "203.0.113.1",
            whois_lookup=lambda _hostname: 30,
            tranco_rank_lookup=lambda hostname: 1 if hostname == "google.com" else 0,
        )
    )

    assert context["tranco_rank"] == 1