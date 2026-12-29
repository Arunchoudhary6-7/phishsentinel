"""Prepare and replay the checksum-pinned LNU-Phish archived pilot sample.

No live target sites are visited. Archived HTML is parsed, never executed.
Pilot results are diagnostics, not a final test or production threshold search.
"""

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from app import create_app, db
from app.config import Config
from app.engine.decision_engine import DecisionEngine
from app.layers.layer1_xgboost.classifier import URLClassifier
from app.layers.layer1_xgboost.feature_extractor import extract_features
from app.layers.layer2_cnn.visual_similarity import EfficientNetEmbedder, analyse_screenshot, load_references
from app.layers.layer3_db import cache
from app.utils.dom_parser import parse_page_features
from app.utils.whois_client import domain_age_from_creation_date
from training.phase7 import registered_domains, sha256, triage_metrics


SOURCE = "https://lnu-phish.github.io/"
ARCHIVE_URL = SOURCE + "resources/LNU-Phish_snippet.zip"
ARCHIVE_SHA256 = "9228db6d8ce2ffb9870ba3425003c8d79392b1ee416295bea1122709311986b0"
MAX_BYTES = 64 * 1024 * 1024


def download_archive(path):
    path = Path(path)
    if path.exists():
        if sha256(path) != ARCHIVE_SHA256:
            raise ValueError("Existing archive checksum mismatch; not overwriting it")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".download")
    digest = hashlib.sha256()
    total = 0
    with urlopen(Request(ARCHIVE_URL, headers={"User-Agent": "PhishSentinel-research/1.0"}), timeout=60) as response:
        with temporary.open("xb") as handle:
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ValueError("Archive exceeds the expected bounded download size")
                digest.update(chunk)
                handle.write(chunk)
    if digest.hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Downloaded archive does not match publisher SHA-256")
    temporary.rename(path)


def partition_for(domain):
    # Stable, pre-score split. Never balance or reassign after seeing results.
    return "validation" if int(hashlib.sha256(("lnu-pilot-v1:" + domain).encode()).hexdigest(), 16) % 2 else "pilot_test"


def contained_file(root, relative):
    path = (Path(root) / relative).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError("Snapshot path escapes the corpus directory")
    return path


def convert_archive(archive, output, excluded_domains):
    """JSON/PNG-only import; never blindly extracts archive paths."""
    output = Path(output)
    excluded_domains = set(excluded_domains)
    records, exclusions = [], []
    seen_urls, seen_images = set(), set()
    source_labels = Counter()
    for member in sorted(archive.namelist()):
        if not member.endswith(".json") or member.endswith("_features.json"):
            continue
        rows = json.loads(archive.read(member))
        if not isinstance(rows, list):
            raise ValueError("Expected a list of archived page records")
        for row_index, row in enumerate(rows):
            label = {"ben": 0, "mal": 1}.get(row.get("label"))
            if label is None:
                raise ValueError("Unknown source label; refusing to infer a label")
            expected_label = 0 if "/legit/" in member else 1 if "/phishing/" in member else None
            if expected_label != label:
                raise ValueError("Source label conflicts with the archive directory")
            source_labels[str(label)] += 1
            original_url = row["URL"].strip()
            assumed = "://" not in original_url
            url = "http://" + original_url if assumed else original_url
            if urlsplit(url).scheme not in {"http", "https"} or not urlsplit(url).hostname:
                raise ValueError("Invalid archived target URL")
            domain = registered_domains([url])[0]
            image_name = row["screenshot"]
            if PurePosixPath(image_name).name != image_name or "\\" in image_name:
                raise ValueError("Invalid screenshot basename")
            image_member = str(PurePosixPath(member).parent / "screenshots" / image_name)
            item_id = hashlib.sha256((member + ":" + image_name + ":" + url).encode()).hexdigest()[:24]
            reason = "known_training_or_reference_domain" if domain in excluded_domains else None
            if url in seen_urls:
                reason = "duplicate_url"
            screenshot = archive.read(image_member)
            image_hash = hashlib.sha256(screenshot).hexdigest()
            if image_hash in seen_images:
                reason = "duplicate_screenshot"
            if reason:
                exclusions.append({"sample_id": item_id, "label": label, "reason": reason})
                continue
            from PIL import Image
            from io import BytesIO
            with Image.open(BytesIO(screenshot)) as image:
                image.verify()
            captured = datetime.fromtimestamp(float(row["date"]), timezone.utc)
            html = row["HTML"]
            if not isinstance(html, str):
                raise ValueError("Missing archived HTML")
            context = {
                "whois_info": row.get("whois_info") or {},
                "redirect_count": row.get("redirects", 0),
                "http_status": row.get("status_code"),
                "source_rank_not_tranco": row.get("rank"),
                "tranco_rank": None,
            }
            directory = output / "pages" / item_id
            directory.mkdir(parents=True, exist_ok=False)
            (directory / "screenshot.png").write_bytes(screenshot)
            (directory / "context.json").write_text(json.dumps(context, indent=2), encoding="utf-8")
            assets = {}
            for name in ("screenshot.png", "context.json"):
                assets[name] = {"path": (directory / name).relative_to(output).as_posix(), "sha256": sha256(directory / name)}
            records.append({
                "sample_id": item_id, "url": url, "source_url_value": original_url,
                "scheme_assumed_http": assumed, "domain": domain, "label": label,
                "label_scope": "publisher_label_at_archived_capture_not_current_live_page",
                "label_source": SOURCE, "label_verified_at": None,
                "captured_at": captured.isoformat(), "timestamp_source": "publisher date epoch",
                "source_member": member, "source_feed": row.get("websource"),
                "html_reference": {"member": member, "row_index": row_index,
                                   "sha256": hashlib.sha256(html.encode("utf-8")).hexdigest()},
                "partition": partition_for(domain), "assets": assets,
            })
            seen_urls.add(url)
            seen_images.add(image_hash)
    return records, exclusions, dict(source_labels)


def prepare(archive_path, output, training_raw, references):
    if sha256(archive_path) != ARCHIVE_SHA256:
        raise ValueError("Publisher archive checksum mismatch")
    import pyzipper
    output = Path(output)
    if output.exists():
        raise ValueError("Use a new output directory; immutable snapshot corpus will not be overwritten")
    with Path(training_raw).open(encoding="utf-8-sig", newline="") as handle:
        training_urls = [row["URL"] for row in csv.DictReader(handle)]
    reference_urls = [row["url"] for row in json.loads(Path(references).read_text(encoding="utf-8"))]
    excluded_domains = set(registered_domains(training_urls + reference_urls))
    with pyzipper.AESZipFile(archive_path) as archive:
        archive.setpassword(b"dsail")  # Password explicitly published by the dataset authors.
        records, exclusions, counts = convert_archive(archive, output, excluded_domains)
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "manifest.jsonl"
    manifest.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
    summary = {
        "purpose": "Historical external pilot; NOT a fresh future-domain or final acceptance test",
        "source": SOURCE, "archive_sha256": sha256(archive_path),
        "archive_path": str(Path(archive_path).resolve()),
        "training_raw_sha256": sha256(training_raw), "reference_list_sha256": sha256(references),
        "manifest_sha256": sha256(manifest),
        "source_records": sum(counts.values()), "source_labels": counts,
        "retained": len(records), "retained_labels": dict(Counter(str(row["label"]) for row in records)),
        "partition_labels": {split: dict(Counter(str(row["label"]) for row in records if row["partition"] == split))
                             for split in ("validation", "pilot_test")},
        "scheme_assumed_count": sum(row["scheme_assumed_http"] for row in records),
        "exclusion_counts": dict(Counter(row["reason"] for row in exclusions)), "exclusions": exclusions,
        "limitations": ["Historical 2019 capture, not temporal holdout", "Labels are publisher annotations, not independently re-verified",
                        "Missing URL schemes are explicitly assumed HTTP", "Tranco is missing; Alexa rank is NOT mapped to Tranco",
                        "Small sample; pilot_test is inspected diagnostics and must not be recycled as final holdout"],
    }
    (output / "provenance.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def load_records(corpus):
    corpus = Path(corpus)
    provenance = json.loads((corpus / "provenance.json").read_text(encoding="utf-8"))
    if sha256(corpus / "manifest.jsonl") != provenance["manifest_sha256"]:
        raise ValueError("Corpus manifest checksum mismatch")
    records = [json.loads(line) for line in (corpus / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if line]
    domain_splits, image_splits = {}, {}
    for row in records:
        if row["label"] not in (0, 1) or row["partition"] not in {"validation", "pilot_test"}:
            raise ValueError("Invalid label or partition")
        if registered_domains([row["url"]])[0] != row["domain"]:
            raise ValueError("URL/domain identity mismatch")
        for asset in row["assets"].values():
            if sha256(contained_file(corpus, asset["path"])) != asset["sha256"]:
                raise ValueError("Snapshot asset checksum mismatch")
        for mapping, key in ((domain_splits, row["domain"]), (image_splits, row["assets"]["screenshot.png"]["sha256"])):
            if key in mapping and mapping[key] != row["partition"]:
                raise ValueError("Cross-partition domain or screenshot leakage")
            mapping[key] = row["partition"]
    return records, provenance


def archived_html(row, source_rows):
    reference = row["html_reference"]
    html = source_rows[reference["member"]][reference["row_index"]]["HTML"]
    if hashlib.sha256(html.encode("utf-8")).hexdigest() != reference["sha256"]:
        raise ValueError("Archived HTML checksum mismatch")
    return html


def snapshot_features(row, corpus, source_rows):
    html = archived_html(row, source_rows)
    context = json.loads(contained_file(corpus, row["assets"]["context.json"]["path"]).read_text(encoding="utf-8"))
    created = context["whois_info"].get("creation_date")
    if isinstance(created, list):
        created = created[0] if created else None
    age = domain_age_from_creation_date(created, now=datetime.fromisoformat(row["captured_at"]))
    return extract_features(row["url"], domain_age_days=age, redirect_count=context["redirect_count"],
                            tranco_rank=0, page_features=parse_page_features(html, row["url"]))


def summarize_samples(rows):
    summaries = {}
    for mode in ("gated", "forced_visual"):
        for split in ("validation", "pilot_test"):
            subset = [row for row in rows if row["mode"] == mode and row["partition"] == split]

            def metrics(samples):
                if set(row["label"] for row in samples) != {0, 1}:
                    return None
                return triage_metrics([row["label"] for row in samples], [row["final_score"] for row in samples],
                                       Config.SAFE_THRESHOLD, Config.PHISHING_THRESHOLD)

            known = [row for row in subset if not row["scheme_assumed_http"]]
            summaries[f"{mode}/{split}"] = {
                "diagnostic_metrics_with_scheme_assumptions": metrics(subset), "samples": len(subset),
                "scheme_assumed_samples": len(subset) - len(known),
                "known_scheme_only": {"samples": len(known), "labels": dict(Counter(str(row["label"]) for row in known)),
                                      "metrics": metrics(known),
                                      "note": "Both classes with recorded URL schemes are required for accuracy claims"},
                "processing_paths": dict(Counter(" > ".join(row["processing_path"]) for row in subset)),
                "visual_stages": dict(Counter(row["visual_stage"] for row in subset)),
            }
    return summaries


def plot_pilot(rows, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for axis, mode in zip(axes, ("gated", "forced_visual")):
        for label, name, color in ((0, "Publisher benign (scheme assumed)", "#2874a6"), (1, "Publisher phishing", "#c0392b")):
            scores = [row["final_score"] for row in rows if row["mode"] == mode and row["label"] == label]
            axis.hist(scores, bins=list(range(0, 106, 5)), alpha=0.5, color=color, label=name)
        for threshold in (Config.SAFE_THRESHOLD, Config.PHISHING_THRESHOLD):
            axis.axvline(threshold, color="#444444", linestyle="--")
        axis.set(title=mode.replace("_", " "), xlabel="Final score / 100")
    axes[0].set_ylabel("Pilot pages (not accuracy validation)")
    axes[1].legend(fontsize=7)
    count = len({row["sample_id"] for row in rows})
    fig.suptitle(f"{count} archived external pages: diagnostic pilot, NOT final held-out evaluation", fontsize=10)
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)


def replay(corpus, output, model_path=Config.L1_MODEL_PATH, reference_path=Config.L2_REFERENCE_PATH):
    import pyzipper

    records, provenance = load_records(corpus)
    if not records:
        raise ValueError("No retained snapshots to replay")
    if sha256(provenance["archive_path"]) != provenance["archive_sha256"]:
        raise ValueError("Source archive checksum mismatch")
    source_rows = {}
    with pyzipper.AESZipFile(provenance["archive_path"]) as archive:
        archive.setpassword(b"dsail")
        for member in {row["html_reference"]["member"] for row in records}:
            source_rows[member] = json.loads(archive.read(member))

    class ReplayConfig:
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        L1_MODEL_PATH = None
        L2_REFERENCE_PATH = None
        REDIS_URL = None

    app = create_app(ReplayConfig)
    classifier = URLClassifier.load(model_path)
    refs = load_references(reference_path)
    embedder = EfficientNetEmbedder()
    rows = []
    try:
        with app.app_context():
            for index, record in enumerate(records):
                features = snapshot_features(record, corpus, source_rows)
                screenshot = contained_file(corpus, record["assets"]["screenshot.png"]["path"]).read_bytes()
                visual_cache = []

                def visual(_url):
                    if not visual_cache:
                        visual_cache.append(analyse_screenshot(screenshot, refs, embedder=embedder))
                    return visual_cache[0]

                engine = DecisionEngine(classifier, visual_analyser=visual, feature_loader=lambda _url: features)
                for mode, forced in (("gated", False), ("forced_visual", True)):
                    cache.clear_cached(record["url"])
                    result = engine.scan(record["url"], force_visual=forced)
                    rows.append({"sample_id": record["sample_id"], "label": record["label"],
                                 "partition": record["partition"], "mode": mode,
                                 "scheme_assumed_http": record["scheme_assumed_http"],
                                 "verdict": result["verdict"], "final_score": result["final_score"],
                                 "layer_scores": result["layer_scores"], "processing_path": result["processing_path"],
                                 "visual_stage": result["visual_analysis"]["stage"]})
                print(f"Replayed {index + 1}/{len(records)}", flush=True)
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
    summaries = summarize_samples(rows)
    report = {"purpose": "Offline snapshot pilot, not final acceptance or threshold tuning",
              "source": SOURCE, "provenance": provenance, "model_sha256": sha256(model_path),
              "reference_sha256": sha256(reference_path), "thresholds_unchanged": [Config.SAFE_THRESHOLD, Config.PHISHING_THRESHOLD],
              "decision_policy": DecisionEngine.decision_policy(),
              "production_rollout_approved": False, "summaries": summaries, "samples": rows}
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    plot_pilot(rows, Path(output).with_suffix(".png"))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--archive", type=Path, default=Path("training/datasets/lnu_phish/LNU-Phish_snippet.zip"))
    prepare_parser.add_argument("--corpus", type=Path, default=Path("training/datasets/lnu_phish/corpus-v2"))
    prepare_parser.add_argument("--training-raw", type=Path, default=Path("training/datasets/PhiUSIIL_Phishing_URL_Dataset.csv"))
    prepare_parser.add_argument("--references", type=Path, default=Path("data/reference_platforms.json"))
    replay_parser = sub.add_parser("replay")
    replay_parser.add_argument("--corpus", type=Path, default=Path("training/datasets/lnu_phish/corpus-v2"))
    replay_parser.add_argument("--output", type=Path, default=Path("benchmarks/results/phase7/snapshot_pilot.json"))
    args = parser.parse_args()
    if args.command == "prepare":
        download_archive(args.archive)
        report = prepare(args.archive, args.corpus, args.training_raw, args.references)
        print(json.dumps({key: value for key, value in report.items() if key != "exclusions"}, indent=2))
    else:
        report = replay(args.corpus, args.output)
        print(json.dumps(report["summaries"], indent=2))


if __name__ == "__main__":
    main()
