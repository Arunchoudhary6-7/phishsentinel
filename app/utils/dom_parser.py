from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup


def parse_page_features(html, page_url):
    """Extract the six content features expected by Layer 1."""
    soup = BeautifulSoup(html or "", "html.parser")
    target_host = (urlparse(page_url).hostname or "").lower()

    external_links = 0
    for link in soup.find_all("a", href=True):
        link_host = (urlparse(urljoin(page_url, link["href"])).hostname or "").lower()
        if link_host and link_host != target_host:
            external_links += 1

    favicon_external = 0
    for icon in soup.find_all("link", href=True):
        rel = {str(value).lower() for value in icon.get("rel", [])}
        if "icon" in rel:
            icon_host = (urlparse(urljoin(page_url, icon["href"])).hostname or "").lower()
            favicon_external = int(bool(icon_host and icon_host != target_host))
            break

    scripts = " ".join(script.get_text(" ", strip=True) for script in soup.find_all("script"))
    inline_handlers = " ".join(
        str(value) for element in soup.find_all() for key, value in element.attrs.items() if key.startswith("on")
    )
    script_text = f"{scripts} {inline_handlers}".lower()

    return {
        "external_link_count": external_links,
        "has_login_form": int(bool(soup.find("form") and soup.find(string=lambda text: text and "login" in text.lower()))),
        "favicon_external": favicon_external,
        "popup_count": len(soup.select("[role='dialog'], .modal, .popup")),
        "has_iframe": int(bool(soup.find("iframe"))),
        "right_click_disabled": int("contextmenu" in script_text and ("preventdefault" in script_text or "return false" in script_text)),
    }