r"""Repeatable API scan-latency benchmark for the PhishSentinel pipeline.

The benchmark uses an isolated temporary SQLite database so it never changes
the development database. It measures the Flask ``/scan`` endpoint rather than
calling the decision engine directly, which keeps the result representative of
the dashboard and extension integration path.

Examples (PowerShell)::

    .\.venv\Scripts\python.exe benchmarks\scan_latency.py
    .\.venv\Scripts\python.exe benchmarks\scan_latency.py --repeats 5
    .\.venv\Scripts\python.exe benchmarks\scan_latency.py --output benchmarks\results\latest.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Allow ``python benchmarks\scan_latency.py`` from the repository root without
# requiring the project to be installed as a package first.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app, db
from app.config import Config


DEFAULT_CASES = (
    {
        "name": "trusted_allowlist",
        "url": "https://www.google.com",
        "force_visual": False,
    },
    {
        "name": "layer1_confidence_gate",
        "url": "https://paypa1-secure.example.com/login?benchmark=gate",
        "force_visual": False,
    },
    {
        "name": "forced_visual_reserved_page",
        "url": "https://example.com/?benchmark=visual",
        "force_visual": True,
    },
    {
        "name": "forced_visual_suspicious_path",
        "url": "https://secure-login.example.com/account?benchmark=fallback",
        "force_visual": True,
    },
)


class BenchmarkConfig(Config):
    """Production model/reference paths with isolated runtime storage."""

    TESTING = True
    RATELIMIT_DEFAULT = "1000 per minute"


def _stats(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {
            "count": 0,
            "min_ms": None,
            "mean_ms": None,
            "median_ms": None,
            "p95_ms": None,
            "max_ms": None,
        }

    ordered = sorted(values)
    p95_index = min(len(ordered) - 1, max(0, int((len(ordered) * 0.95) - 1)))
    return {
        "count": len(values),
        "min_ms": round(min(values), 2),
        "mean_ms": round(statistics.fmean(values), 2),
        "median_ms": round(statistics.median(values), 2),
        "p95_ms": round(ordered[p95_index], 2),
        "max_ms": round(max(values), 2),
    }


def _scan(client: Any, url: str, force_visual: bool) -> tuple[float, int, dict[str, Any]]:
    started = time.perf_counter()
    response = client.post(
        "/scan",
        json={"url": url, "force_visual": force_visual},
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    body = response.get_json(silent=True) or {"error": response.get_data(as_text=True)}
    return elapsed_ms, response.status_code, body


def _clear_cache(client: Any, url: str) -> None:
    response = client.post("/cache/clear", json={"url": url})
    if response.status_code != 200:
        raise RuntimeError(f"Unable to clear benchmark cache for {url}: {response.status_code}")


def _run_case(client: Any, case: dict[str, Any], repeats: int, cache_repeats: int) -> dict[str, Any]:
    url = str(case["url"])
    force_visual = bool(case["force_visual"])
    cold_samples: list[dict[str, Any]] = []

    for _ in range(repeats):
        _clear_cache(client, url)
        elapsed_ms, status_code, body = _scan(client, url, force_visual)
        cold_samples.append(
            {
                "api_elapsed_ms": round(elapsed_ms, 2),
                "status_code": status_code,
                "scan_time_ms": body.get("scan_time_ms"),
                "cached": body.get("cached"),
                "verdict": body.get("verdict"),
                "final_score": body.get("final_score"),
                "processing_path": body.get("processing_path", []),
                "visual_stage": (body.get("visual_analysis") or {}).get("stage"),
                "error": body.get("error"),
            }
        )

    cache_samples: list[dict[str, Any]] = []
    if cache_repeats > 0 and cold_samples and cold_samples[-1]["status_code"] == 200:
        for _ in range(cache_repeats):
            elapsed_ms, status_code, body = _scan(client, url, force_visual)
            cache_samples.append(
                {
                    "api_elapsed_ms": round(elapsed_ms, 2),
                    "status_code": status_code,
                    "cached": body.get("cached"),
                    "processing_path": body.get("processing_path", []),
                    "error": body.get("error"),
                }
            )

    return {
        "name": case["name"],
        "url": url,
        "force_visual": force_visual,
        "cold": {
            "latency": _stats([sample["api_elapsed_ms"] for sample in cold_samples]),
            "samples": cold_samples,
            "status_codes": dict(Counter(str(sample["status_code"]) for sample in cold_samples)),
            "verdicts": dict(Counter(sample["verdict"] for sample in cold_samples if sample["verdict"])),
            "visual_stages": dict(Counter(sample["visual_stage"] for sample in cold_samples if sample["visual_stage"])),
        },
        "cache_hit": {
            "latency": _stats([sample["api_elapsed_ms"] for sample in cache_samples]),
            "samples": cache_samples,
            "status_codes": dict(Counter(str(sample["status_code"]) for sample in cache_samples)),
            "all_cached": bool(cache_samples) and all(sample["cached"] is True for sample in cache_samples),
        },
    }


def run_benchmark(repeats: int = 3, cache_repeats: int = 3) -> dict[str, Any]:
    if repeats < 1 or cache_repeats < 0:
        raise ValueError("repeats must be >= 1 and cache_repeats must be >= 0")

    with tempfile.TemporaryDirectory(prefix="phishsentinel-benchmark-") as temp_dir:
        database_path = Path(temp_dir) / "benchmark.db"

        class IsolatedBenchmarkConfig(BenchmarkConfig):
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{database_path}"

        app = create_app(IsolatedBenchmarkConfig)
        try:
            with app.test_client() as client:
                runtime = client.get("/runtime").get_json() or {}

                # Load TensorFlow/EfficientNet once before measured samples. This
                # separates model initialization from steady-state request latency.
                warmup_url = "https://example.com/?phishsentinel_benchmark_warmup=1"
                _clear_cache(client, warmup_url)
                warmup_elapsed_ms, warmup_status, warmup_body = _scan(client, warmup_url, True)

                cases = [
                    _run_case(client, case, repeats, cache_repeats)
                    for case in DEFAULT_CASES
                ]
        finally:
            # SQLite keeps the file handle open until the SQLAlchemy engine is
            # disposed; close it before TemporaryDirectory attempts cleanup.
            with app.app_context():
                db.session.remove()
                db.engine.dispose()

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python": runtime.get("python_version"),
        "runtime": runtime,
        "configuration": {
            "repeats": repeats,
            "cache_repeats": cache_repeats,
            "isolated_database": True,
            "warmup": {
                "status_code": warmup_status,
                "api_elapsed_ms": round(warmup_elapsed_ms, 2),
                "scan_time_ms": warmup_body.get("scan_time_ms"),
                "processing_path": warmup_body.get("processing_path", []),
                "visual_stage": (warmup_body.get("visual_analysis") or {}).get("stage"),
            },
        },
        "cases": cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3, help="cold samples per case (default: 3)")
    parser.add_argument("--cache-repeats", type=int, default=3, help="cache-hit samples per case (default: 3)")
    parser.add_argument("--output", type=Path, help="optional JSON output path")
    args = parser.parse_args()

    report = run_benchmark(repeats=args.repeats, cache_repeats=args.cache_repeats)
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
        print(f"Wrote benchmark report to {args.output}")
    else:
        print(encoded)


if __name__ == "__main__":
    main()
