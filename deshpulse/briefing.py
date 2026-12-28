"""Profile scoring, duplicate handling, and briefing serialization."""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any
from urllib.parse import urlsplit


def _normalize(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", value.casefold()).split())


def _age_hours(value: str | None, now: datetime) -> float | None:
    if not value:
        return None
    try:
        then = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    return max(0.0, (now - then).total_seconds() / 3600)


def _match_terms(text: str, terms: list[Any]) -> tuple[int, list[str]]:
    normalized = _normalize(text)
    points, matched = 0, []
    for item in terms:
        phrase = item if isinstance(item, str) else item.get("phrase", "")
        weight = 2 if isinstance(item, str) else int(item.get("weight", 2))
        needle = _normalize(str(phrase))
        if needle and needle in normalized:
            points += weight
            matched.append(str(phrase))
    return points, matched


def rank_item(item: dict[str, Any], profile: dict[str, Any], now: datetime | None = None) -> dict[str, Any] | None:
    now = now or datetime.now(timezone.utc)
    text = f"{item.get('title', '')} {item.get('summary', '')}"
    normalized = _normalize(text)
    for phrase in profile.get("exclude_phrases", []):
        needle = _normalize(str(phrase))
        if needle and needle in normalized:
            return None

    topic_points: list[tuple[int, str, list[str]]] = []
    for name, terms in profile.get("topics", {}).items():
        points, matches = _match_terms(text, terms)
        source_topics = {_normalize(t) for t in item.get("topics", [])}
        if _normalize(name) in source_topics:
            points += 2
            matches.append(name)
        topic_points.append((points, name, matches))
    if topic_points and max(row[0] for row in topic_points) > 0:
        best_points, topic, matches = max(topic_points, key=lambda row: (row[0], row[1]))
    else:
        best_points, topic, matches = 0, "Across India", []

    age = _age_hours(item.get("published_at"), now)
    freshness = 0 if age is None else max(0, int(24 - age / 4))
    source_points = max(0, min(10, round(float(item.get("source_weight", 1.0)) * 5)))
    score = min(100, 20 + min(best_points * 4, 48) + freshness + source_points)
    reasons = []
    if matches:
        reasons.append("Matches " + ", ".join(dict.fromkeys(matches[:4])))
    else:
        reasons.append("Included by your profile; no topic keyword matched")
    if age is not None:
        reasons.append("Published within the last day" if age <= 24 else f"Published about {int(age // 24)} days ago")
    if item.get("region"):
        reasons.append(f"Region: {item['region']}")
    return item | {"topic": topic, "score": score, "reasons": reasons}


def deduplicate(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    chosen: dict[str, dict[str, Any]] = {}
    aliases: dict[str, str] = {}
    for item in sorted(items, key=lambda row: row["score"], reverse=True):
        url_key = item.get("url") or ""
        title_key = "title:" + _normalize(item.get("title", ""))
        key = aliases.get(url_key) or aliases.get(title_key) or url_key or title_key
        if not key:
            continue
        if key not in chosen:
            chosen[key] = item | {"also_reported_by": []}
        elif item.get("source") != chosen[key].get("source"):
            names = chosen[key]["also_reported_by"]
            if item.get("source") not in names:
                names.append(item.get("source"))
        if url_key:
            aliases[url_key] = key
        aliases[title_key] = key
    return list(chosen.values())


def build_briefing(items: list[dict[str, Any]], profile: dict[str, Any], hours: int = 24,
                   limit: int = 30, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    ranked = [rank_item(item, profile, now) for item in items]
    ranked = [item for item in ranked if item is not None and
              (_age_hours(item.get("published_at"), now) is None or _age_hours(item.get("published_at"), now) <= hours)]
    accepted = [item for item in ranked if item["score"] >= int(profile.get("min_score", 0))]
    accepted.sort(key=lambda item: (-item["score"], item.get("published_at") or "", item["title"].casefold()))
    unique = deduplicate(accepted)
    per_topic_limit = int(profile.get("per_topic_limit", limit))
    counts: dict[str, int] = {}
    balanced = []
    for item in unique:
        topic = item["topic"]
        if counts.get(topic, 0) >= per_topic_limit:
            continue
        balanced.append(item)
        counts[topic] = counts.get(topic, 0) + 1
        if len(balanced) >= limit:
            break
    return {"version": 1, "language": "en", "generated_at": now.isoformat(),
            "profile": {"id": profile.get("id", "custom"), "name": profile.get("name", "Custom profile")},
            "window_hours": hours, "items": balanced}


def source_domain(url: str) -> str:
    return urlsplit(url).hostname or "public feed"
