from deshpulse.feeds import canonical_url, parse_feed


def test_parse_atom_feed_and_keep_source_context():
    xml = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>City adds electric buses</title><link href="https://example.org/news/1?utm_source=rss"/><summary>New public transport funding.</summary><updated>2026-12-27T10:00:00Z</updated></entry></feed>'''
    source = {"name": "Example", "url": "https://example.org/feed.xml", "region": "Jaipur", "topics": ["Climate & Cities"], "weight": 1}
    items = parse_feed(xml, source)
    assert len(items) == 1
    assert items[0]["title"] == "City adds electric buses"
    assert items[0]["url"] == "https://example.org/news/1"
    assert items[0]["region"] == "Jaipur"
    assert items[0]["published_at"].endswith("+00:00")


def test_canonical_url_removes_tracking_and_fragment():
    assert canonical_url("https://EXAMPLE.org/story/?utm_campaign=x&ref=home#top") == "https://example.org/story?ref=home"
