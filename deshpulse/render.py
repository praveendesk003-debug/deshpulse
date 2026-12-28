"""Render an English Markdown briefing."""
from typing import Any


def render_markdown(briefing: dict[str, Any]) -> str:
    profile = briefing.get("profile", {}).get("name", "DeshPulse")
    lines = [f"# DeshPulse — {profile}", "", f"Generated {briefing.get('generated_at', 'recently')} · {len(briefing.get('items', []))} stories", ""]
    groups: dict[str, list[dict[str, Any]]] = {}
    for item in briefing.get("items", []):
        groups.setdefault(item.get("topic", "Across India"), []).append(item)
    for topic, items in groups.items():
        lines.extend([f"## {topic}", ""])
        for item in items:
            title = item["title"].replace("[", "\\[").replace("]", "\\]")
            url = item["url"].replace(")", "%29")
            lines.extend([f"### [{title}]({url})",
                f"**{item.get('source', 'Source')}** · {item.get('region', 'India')} · score {item.get('score', 0)}/100",
                item.get("summary", ""),
                "Why it surfaced: " + "; ".join(item.get("reasons", [])), ""])
    lines.extend(["---", "Source links are provided for every story. Headlines and snippets come from configured public feeds."])
    return "\n".join(lines)
