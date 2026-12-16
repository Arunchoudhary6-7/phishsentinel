import csv

from training.prepare_phiusiil import prepare_phiusiil


def test_prepare_phiusiil_converts_labels_and_features(tmp_path):
    source = tmp_path / "PhiUSIIL_Phishing_URL_Dataset.csv"
    output = tmp_path / "layer1_features.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["URL", "label", "Domain"])
        writer.writeheader()
        writer.writerow({"URL": "https://google.com", "label": "1", "Domain": "google.com"})
        writer.writerow({"URL": "http://paypa1-secure.xyz", "label": "0", "Domain": "paypa1-secure.xyz"})

    assert prepare_phiusiil(source, output) == 2
    with output.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    assert rows[0]["label"] == "0"
    assert rows[1]["label"] == "1"
    assert set(rows[0]) == {"label", "url_length", "dot_count", "hyphen_count", "subdomain_depth", "has_ip_address", "slash_count", "special_char_count", "url_entropy", "has_https", "suspicious_tld", "domain_age_days", "brand_in_subdomain", "brand_in_path", "redirect_count", "typosquatting_score", "tranco_rank", "external_link_count", "has_login_form", "favicon_external", "popup_count", "has_iframe", "right_click_disabled"}