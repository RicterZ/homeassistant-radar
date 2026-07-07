"""Parse China Weather radar product pages."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import html
import re
from urllib.parse import urljoin, urlparse


_OPTION_RE = re.compile(
    r"<option\b(?P<attrs>[^>]*)>(?P<label>.*?)</option>",
    re.IGNORECASE | re.DOTALL,
)
_ATTR_RE = re.compile(
    r"""(?:value|bigPic|src)\s*=\s*(?P<quote>["'])(?P<url>.*?\.png(?:\?.*?)?)(?P=quote)""",
    re.IGNORECASE,
)
_URL_RE = re.compile(
    r"""(?P<url>(?:https?:)?//[^\s"'<>]+?\.png(?:\?[^\s"'<>]*)?)""",
    re.IGNORECASE,
)
_PATH_RE = re.compile(
    r"""(?P<url>/(?:[^\s"'<>]+/)*[^\s"'<>]+?\.png(?:\?[^\s"'<>]*)?)""",
    re.IGNORECASE,
)
_RADAR_TIMESTAMP_RE = re.compile(r"z_rada_[^/]*?_(?P<ts>\d{14})_", re.IGNORECASE)
_GENERIC_TIMESTAMP_RE = re.compile(r"(?P<ts>\d{14})")


@dataclass(frozen=True, slots=True)
class RadarImage:
    """A radar image discovered on a product page."""

    url: str
    name: str
    timestamp: datetime | None
    label: str | None = None


def normalize_radar_url(url: str) -> str:
    """Normalize user-entered radar page URLs."""
    url = url.strip()
    if not url:
        return url
    if not urlparse(url).scheme:
        url = f"https://{url}"
    return url


def extract_radar_images(page_html: str, page_url: str) -> list[RadarImage]:
    """Extract radar images from a China Weather product page."""
    page_html = html.unescape(page_html)
    images: dict[str, RadarImage] = {}

    def add_url(raw_url: str, label: str | None = None) -> None:
        raw_url = raw_url.strip()
        if raw_url.startswith("//"):
            raw_url = f"https:{raw_url}"
        url = urljoin(page_url, raw_url)
        parsed = urlparse(url)
        name = parsed.path.rsplit("/", 1)[-1]
        timestamp = _extract_timestamp(name)

        # The product page contains UI icons. Prefer actual radar products, but
        # still allow timestamped custom image names from compatible pages.
        lowered = name.lower()
        if "z_rada" not in lowered and timestamp is None:
            return

        current = images.get(url)
        if current is None or (label and not current.label):
            images[url] = RadarImage(url=url, name=name, timestamp=timestamp, label=label)

    for option_match in _OPTION_RE.finditer(page_html):
        attrs = option_match.group("attrs")
        label = _clean_label(option_match.group("label"))
        for attr_match in _ATTR_RE.finditer(attrs):
            add_url(attr_match.group("url"), label)

    for attr_match in _ATTR_RE.finditer(page_html):
        add_url(attr_match.group("url"))

    for url_match in _URL_RE.finditer(page_html):
        add_url(url_match.group("url"))

    for path_match in _PATH_RE.finditer(page_html):
        add_url(path_match.group("url"))

    return sorted(
        images.values(),
        key=lambda image: (image.timestamp or datetime.min, image.url),
    )


def extract_latest_radar_image(page_html: str, page_url: str) -> RadarImage | None:
    """Return the latest radar image from a China Weather product page."""
    images = extract_radar_images(page_html, page_url)
    if not images:
        return None
    return images[-1]


def _extract_timestamp(name: str) -> datetime | None:
    match = _RADAR_TIMESTAMP_RE.search(name) or _GENERIC_TIMESTAMP_RE.search(name)
    if not match:
        return None
    try:
        return datetime.strptime(match.group("ts"), "%Y%m%d%H%M%S")
    except ValueError:
        return None


def _clean_label(label: str) -> str | None:
    label = re.sub(r"<[^>]+>", "", label)
    label = " ".join(label.split())
    return label or None
