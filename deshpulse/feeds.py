"""Read-only RSS and Atom collection using only the Python standard library."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

USER_AGENT = "DeshPulse/0.1 (+https://github.com/praveendesk003-debug/deshpulse)"
MAX_FEED_BYTES = 5_000_000
TRACKING_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}


class FeedError(RuntimeError):
    """A feed could not be read or did not contain valid RSS/Atom XML."""


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def plain_text(value: str | None, limit: int = 500) -> str:
    extractor = _TextExtractor()
    extractor.feed(value or "")
    cleaned = re.sub(r"\s+", " ", " ".join(extractor.parts)).strip()
    return cleaned[:limit].rstrip()


def canonical_url(value: str) -> str:
    parts = urlsplit(value.strip())
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return ""
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
             if not key.casefold().startswith("utm_") and key.casefold() not in TRACKING_KEYS]
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), parts.path.rstrip("/") or "/", urlencode(query), ""))


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].casefold()


def _child_text(node: ET.Element, names: set[str]) -> str:
    for child in node:
        if _local(child.tag) in names:
            if _local(child.tag) == "link":
                href = child.attrib.get("href")
                if href:
                    return href
            if child.text:
                return child.text.strip()
    return ""


def _published(value: str) -> str | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def parse_feed(xml_bytes: bytes, source: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise FeedError(f"Invalid feed XML: {exc}") from exc
    entries = [node for node in root.iter() if _local(node.tag) in {"item", "entry"}]
    output = []
    for node in entries:
        title = plain_text(_child_text(node, {"title"}), 240)
        link = canonical_url(_child_text(node, {"link"}))
        if not title or not link:
            continue
        summary = plain_text(_child_text(node, {"description", "summary", "content", "encoded"}))
        date_text = _child_text(node, {"pubdate", "published", "updated", "date"})
        labels = [plain_text(child.text, 100) for child in node if _local(child.tag) in {"category", "subject"} and child.text]
        output.append({
            "title": title, "url": link, "summary": summary,
            "published_at": _published(date_text),
            "source": source["name"], "source_url": source["url"],
            "region": source.get("region", "India"),
            "topics": list(source.get("topics", [])) + labels[:4],
            "source_weight": float(source.get("weight", 1.0)),
        })
    return output


def fetch_feed(source: dict[str, Any], timeout: float = 12.0) -> list[dict[str, Any]]:
    url = source.get("url", "")
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.netloc or parts.username or parts.password:
        raise FeedError(f"Source '{source.get('name', 'unnamed')}' must use a public HTTP(S) URL.")
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/atom+xml, application/rss+xml, application/xml, text/xml"})
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = response.read(MAX_FEED_BYTES + 1)
    except HTTPError as exc:
        raise FeedError(f"HTTP {exc.code} from {source.get('name', url)}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise FeedError(f"Could not fetch {source.get('name', url)}: {exc}") from exc
    if len(payload) > MAX_FEED_BYTES:
        raise FeedError(f"Feed from {source.get('name', url)} exceeded 5 MB.")
    return parse_feed(payload, source)
