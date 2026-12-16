from urllib.parse import urlparse


TRUSTED_DOMAINS = {
    "google.com",
    "www.google.com",
    "youtube.com",
    "www.youtube.com",
    "paypal.com",
    "www.paypal.com",
    "microsoft.com",
    "www.microsoft.com",
    "apple.com",
    "www.apple.com",
    "amazon.com",
    "www.amazon.com",
    "github.com",
    "www.github.com",
}


def is_trusted_root_url(url):
    parsed = urlparse(url if "://" in url else f"https://{url}")
    hostname = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/")
    return hostname in TRUSTED_DOMAINS and path == "" and not parsed.query and not parsed.fragment