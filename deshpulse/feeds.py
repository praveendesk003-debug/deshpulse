"""Read-only RSS and Atom collection using only the Python standard library."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import json
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

USER_AGENT = "DeshPulse/0.2 (+https://github.com/praveendesk003-debug/deshpulse)"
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


def plain_summary(value: str | None, limit: int = 320) -> str:
    """Keep a short source-provided summary and replace a few formal phrases."""
    text = plain_text(value, 2000)
    if not text:
        return ""
    text = " ".join(re.split(r"(?<=[.!?])\s+", text)[:2])
    phrases = {
        r"\bin order to\b": "to",
        r"\bprior to\b": "before",
        r"\bsubsequent to\b": "after",
        r"\bapproximately\b": "about",
        r"\bcommenced\b": "started",
        r"\bcommences\b": "starts",
        r"\bcommencing\b": "starting",
        r"\bcommence\b": "start",
        r"\butili[sz]ed\b": "used",
        r"\butili[sz]es\b": "uses",
        r"\butili[sz]ing\b": "using",
        r"\butili[sz]e\b": "use",
        r"\bfacilitated\b": "helped",
        r"\bfacilitates\b": "helps",
        r"\bfacilitating\b": "helping",
        r"\bfacilitate\b": "help",
        r"\bassistance\b": "help",
        r"\bsubsequently\b": "later",
    }
    for pattern, replacement in phrases.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"
    return text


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
            parsed = None
            for pattern in ("%Y%m%d%H%M%S", "%Y%m%dT%H%M%SZ"):
                try:
                    parsed = datetime.strptime(value, pattern).replace(tzinfo=timezone.utc)
                    break
                except (TypeError, ValueError):
                    continue
            if parsed is None:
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
        summary = plain_summary(_child_text(node, {"description", "summary", "content", "encoded"}))
        date_text = _child_text(node, {"pubdate", "published", "updated", "date"})
        labels = [plain_text(child.text, 100) for child in node if _local(child.tag) in {"category", "subject"} and child.text]
        publisher = next((child for child in node if _local(child.tag) == "source" and child.text), None)
        # Google News RSS descriptions repeat headlines instead of providing a story summary.
        if publisher is not None and "news.google.com" in urlsplit(source.get("url", "")).netloc.casefold():
            summary = ""
        publisher_name = plain_text(publisher.text, 100) if publisher is not None else ""
        publisher_url = canonical_url(publisher.attrib.get("url", "")) if publisher is not None else ""
        output.append({
            "title": title, "url": link, "summary": summary,
            "published_at": _published(date_text),
            "source": publisher_name or source["name"],
            "source_url": publisher_url or source["url"],
            "region": source.get("region", "India"),
            "topics": list(source.get("topics", [])) + labels[:4],
            "source_weight": float(source.get("weight", 1.0)),
        })
    return output


def fetch_gdelt(source: dict[str, Any], timeout: float = 20.0) -> list[dict[str, Any]]:
    query = str(source.get("query", "")).strip()
    if not query:
        raise FeedError(f"GDELT source '{source.get('name', 'unnamed')}' needs a query.")
    params = {
        "query": query,
        "mode": "artlist",
        "format": "json",
        "maxrecords": str(max(1, min(250, int(source.get("max_records", 200))))),
        "timespan": str(source.get("timespan", "24h")),
        "sort": "DateDesc",
    }
    request = Request(
        "https://api.gdeltproject.org/api/v2/doc/doc?" + urlencode(params),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    for attempt in range(4):
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = response.read(MAX_FEED_BYTES + 1)
            break
        except HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise FeedError(f"HTTP {exc.code} from GDELT") from exc
            header = exc.headers.get("Retry-After", "") if exc.headers else ""
            delay = min(60, int(header)) if header.isdigit() else 10 * (attempt + 1)
            time.sleep(delay)
        except (URLError, TimeoutError, OSError) as exc:
            raise FeedError(f"Could not fetch GDELT: {exc}") from exc
    if len(payload) > MAX_FEED_BYTES:
        raise FeedError("GDELT response exceeded 5 MB.")
    try:
        document = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise FeedError("GDELT returned an invalid JSON response.") from exc
    articles = document.get("articles", []) if isinstance(document, dict) else None
    if not isinstance(articles, list):
        raise FeedError("GDELT response did not contain an articles list.")

    output = []
    for article in articles:
        if not isinstance(article, dict):
            continue
        link = canonical_url(str(article.get("url", "")))
        title = plain_text(str(article.get("title", "")), 240)
        if not link or not title:
            continue
        domain = str(article.get("domain") or urlsplit(link).hostname or "News publisher")
        output.append({
            "title": title,
            "url": link,
            "summary": "",
            "published_at": _published(str(article.get("seendate", ""))),
            "date_kind": "indexed",
            "source": f"{domain} · GDELT",
            "source_url": "https://www.gdeltproject.org/",
            "region": source.get("region", "Across India"),
            "topics": list(source.get("topics", [])),
            "source_weight": float(source.get("weight", 0.8)),
        })
    return output


def fetch_feed(source: dict[str, Any], timeout: float = 12.0) -> list[dict[str, Any]]:
    if source.get("type") == "gdelt":
        return fetch_gdelt(source, timeout=max(timeout, 20.0))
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
    items = parse_feed(payload, source)
    for item in items:
        item["date_kind"] = "published"
    return items
