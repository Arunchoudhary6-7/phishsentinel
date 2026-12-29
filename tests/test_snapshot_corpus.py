import hashlib
import json
import zipfile
from io import BytesIO

import pytest
from PIL import Image

from training.phase7 import sha256
from training.snapshot_corpus import (
    archived_html, contained_file, convert_archive, load_records, partition_for, prepare, snapshot_features, summarize_samples,
)


def source_row(url, label, image="capture.png"):
    return {"URL": url, "label": label, "screenshot": image, "date": 1554521357.0,
            "HTML": '<html><form>login<input type="password"></form><iframe></iframe></html>',
            "redirects": 2, "status_code": 200,
            "whois_info": {"creation_date": "2018-04-06T00:00:00+00:00"}, "rank": "42"}


def make_archive(path, groups):
    with zipfile.ZipFile(path, "w") as archive:
        for member, rows in groups.items():
            archive.writestr(member, json.dumps(rows))
            for index, row in enumerate(rows):
                image = BytesIO()
                Image.new("RGB", (10, 10), (index * 20, 90, 120)).save(image, format="PNG")
                prefix = member.rsplit("/", 1)[0]
                archive.writestr(prefix + "/screenshots/" + row["screenshot"], image.getvalue())


def test_import_preserves_provenance_excludes_training_domains_and_does_not_extract_html(tmp_path):
    path = tmp_path / "sample.zip"
    rows = [source_row("known.example.com", "ben", "known.png"),
            source_row("unseen.example.org", "ben", "new.png")]
    member = "snippet/legit/group/group.json"
    make_archive(path, {member: rows})
    output = tmp_path / "corpus"
    with zipfile.ZipFile(path) as archive:
        records, exclusions, labels = convert_archive(archive, output, {"example.com"})
    assert labels == {"0": 2}
    assert exclusions[0]["reason"] == "known_training_or_reference_domain"
    record = records[0]
    assert record["source_url_value"] == "unseen.example.org"
    assert record["scheme_assumed_http"] is True
    assert record["label_verified_at"] is None
    assert record["captured_at"].startswith("2019-")
    assert not list(output.rglob("*.html"))
    features = snapshot_features(record, output, {member: rows})
    assert features["redirect_count"] == 2
    assert features["has_iframe"] == 1
    assert features["domain_age_days"] == 365
    assert features["tranco_rank"] == 0  # Never silently substitute Alexa.


def test_asset_hash_tampering_is_rejected(tmp_path):
    path = tmp_path / "sample.zip"
    make_archive(path, {"snippet/phishing/feed/feed.json": [source_row("https://unseen.example.org", "mal")]})
    output = tmp_path / "corpus"
    with zipfile.ZipFile(path) as archive:
        records, _, _ = convert_archive(archive, output, set())
    manifest = output / "manifest.jsonl"
    manifest.write_text(json.dumps(records[0]) + "\n", encoding="utf-8")
    (output / "provenance.json").write_text(json.dumps({"manifest_sha256": sha256(manifest)}), encoding="utf-8")
    assert len(load_records(output)[0]) == 1
    image_path = output / records[0]["assets"]["screenshot.png"]["path"]
    image_path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="asset checksum"):
        load_records(output)


def test_label_conflict_and_path_traversal_are_rejected(tmp_path):
    path = tmp_path / "conflict.zip"
    make_archive(path, {"snippet/legit/group/group.json": [source_row("https://example.org", "mal")]})
    with zipfile.ZipFile(path) as archive, pytest.raises(ValueError, match="conflicts"):
        convert_archive(archive, tmp_path / "corpus", set())
    with pytest.raises(ValueError, match="escapes"):
        contained_file(tmp_path, "../outside.html")


def test_partition_and_html_identity_do_not_depend_on_labels_or_scores():
    assert partition_for("example.org") == partition_for("example.org")
    text = "archived html"
    record = {"html_reference": {"member": "data.json", "row_index": 0,
                                 "sha256": hashlib.sha256(text.encode()).hexdigest()}}
    assert archived_html(record, {"data.json": [{"HTML": text}]}) == text
    with pytest.raises(ValueError, match="HTML checksum"):
        archived_html(record, {"data.json": [{"HTML": "changed"}]})


def test_unverified_archive_is_rejected_before_import(tmp_path):
    path = tmp_path / "unverified.zip"
    path.write_bytes(b"not the publisher archive")
    with pytest.raises(ValueError, match="checksum"):
        prepare(path, tmp_path / "out", tmp_path / "raw.csv", tmp_path / "references.json")


def test_archive_image_duplicate_is_not_split_into_validation_and_test(tmp_path):
    path = tmp_path / "duplicates.zip"
    # Both groups intentionally use the identical generated PNG.
    make_archive(path, {
        "snippet/legit/a/a.json": [source_row("https://example.org", "ben")],
        "snippet/phishing/b/b.json": [source_row("https://example.net", "mal")],
    })
    with zipfile.ZipFile(path) as archive:
        records, exclusions, _ = convert_archive(archive, tmp_path / "corpus", set())
    assert len(records) == 1
    assert exclusions[0]["reason"] == "duplicate_screenshot"


def test_assumed_schemes_are_not_misrepresented_as_complete_case_accuracy():
    rows = [{"label": label, "mode": "forced_visual", "partition": "validation", "final_score": 50,
             "scheme_assumed_http": label == 0, "processing_path": ["L2_visual_forced"], "visual_stage": "cnn"}
            for label in (0, 1)]
    summary = summarize_samples(rows)["forced_visual/validation"]
    assert summary["diagnostic_metrics_with_scheme_assumptions"]["suspicious_rate"] == 1
    assert summary["known_scheme_only"]["metrics"] is None
    assert summary["known_scheme_only"]["labels"] == {"1": 1}
    assert summary["scheme_assumed_samples"] == 1
