from datetime import datetime, timezone

from deshpulse.briefing import build_briefing

NOW = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)


def item(title, url, source="Paper A", published="2026-12-27T10:00:00+00:00"):
    return {"title": title, "url": url, "summary": "The Supreme Court heard a public interest petition.",
        "published_at": published, "source": source, "source_url": "https://example.org/rss",
        "region": "National", "topics": [], "source_weight": 1.0}


def test_profile_ranks_and_explains_a_story():
    profile = {"id": "civic", "name": "Civic", "topics": {"Governance": [{"phrase": "Supreme Court", "weight": 5}]}}
    result = build_briefing([item("Supreme Court hears public interest case", "https://example.org/1")], profile, now=NOW)
    assert result["language"] == "en"
    assert result["items"][0]["topic"] == "Governance"
    assert any("Supreme Court" in reason for reason in result["items"][0]["reasons"])


def test_deduplicates_identical_headlines_from_multiple_sources():
    profile = {"topics": {"Governance": ["Supreme Court"]}}
    rows = [item("Supreme Court hears petition", "https://example.org/one", "Paper A"),
            item("Supreme Court hears petition", "https://example.net/other", "Paper B")]
    result = build_briefing(rows, profile, now=NOW)
    assert len(result["items"]) == 1
    assert "Paper B" in result["items"][0]["also_reported_by"]


def test_window_filters_older_items():
    profile = {"topics": {"Governance": ["Supreme Court"]}}
    old = item("Supreme Court hears petition", "https://example.org/old", published="2026-12-25T00:00:00+00:00")
    assert build_briefing([old], profile, hours=24, now=NOW)["items"] == []
