# DeshPulse 🇮🇳

**India, in one thoughtful briefing.** DeshPulse brings your chosen public feeds into a calm, source-linked English digest. It is built for people who want a wider view of India without another endless timeline.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-dashboard-3178C6?logo=typescript&logoColor=white)
![Go](https://img.shields.io/badge/Go-summary%20tool-00ADD8?logo=go&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

[Open the dashboard](https://praveendesk003-debug.github.io/deshpulse/) · [Create a profile](profiles/india-public-interest.json) · [Contribute](CONTRIBUTING.md)

## What it does

- Collects **RSS and Atom** items from feeds you choose.
- Uses editable **JSON profiles** to rank stories by topic, region, and keywords.
- Deduplicates repeat links and near-identical headlines across sources.
- Produces source-linked **JSON and Markdown** briefings in English.
- Includes a TypeScript dashboard for local JSON files, search, region and topic filters, and score explanations.
- Includes a small Go utility for posting a briefing to a GitHub Actions job summary.

```mermaid
flowchart LR
  A[RSS / Atom feeds] --> B[Collect in parallel]
  P[Your JSON profile] --> C[Rank and explain]
  B --> C --> D[Deduplicate and balance topics]
  D --> E[JSON + Markdown]
  E --> F[Browser dashboard]
  E --> G[Go workflow summary]
```

DeshPulse does not fetch full articles, invent summaries, or require an AI provider. It keeps headline snippets and links from the feed, with a transparent score and reasons. Review each publisher’s feed terms before use. The included Indian Express feed notes personal, non-commercial use in its [RSS guidance](https://indianexpress.com/rss/).

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/praveendesk003-debug/deshpulse.git
cd deshpulse
python -m pip install .
deshpulse run --sources data/feeds.india.json --profile profiles/india-public-interest.json --output briefing.json --markdown briefing.md
```

Then open `web/` locally with `npm install && npm run dev`, choose **Load briefing JSON**, and select `briefing.json`. The dashboard reads files in your browser; it does not upload them.

Preview the dashboard before collecting feeds with its clearly marked illustrative sample.

## Customize your radar

`data/feeds.india.json` lists RSS/Atom feeds and their region, topics, and source weight. Add or remove feeds there. `profiles/india-public-interest.json` controls topic keywords, excluded phrases, ranking, and per-topic limits. Both are plain JSON; no source code changes are needed for ordinary setup.

```bash
deshpulse run \
  --sources data/feeds.india.json \
  --profile profiles/india-public-interest.json \
  --hours 36 \
  --limit 40 \
  --output out/briefing.json \
  --markdown out/briefing.md
```

When `--output` is omitted, JSON is written to stdout. Failed feeds are reported to stderr; successful feeds still produce a briefing.

### Source and profile shape

Each source is a feed URL plus editorial context:

```json
{
  "name": "The Indian Express — India",
  "url": "https://indianexpress.com/section/india/feed/",
  "region": "National",
  "topics": ["Governance", "Society"],
  "weight": 1.0
}
```

Profiles contain named topics with weighted keywords, phrases to exclude, a score threshold, and optional item quotas. Results include the matched terms and score explanation so you can tune your own criteria.

## Go workflow summary

After a run writes `briefing.json`, add the Markdown summary to a workflow:

```bash
go run ./cmd/summary -input briefing.json
```

If `GITHUB_STEP_SUMMARY` is set, the helper writes there. Otherwise, it prints Markdown to stdout.

## Privacy and source care

- Only fetches feed URLs you configure; no web search or full-article scraping.
- Uses a short network timeout and an identifiable User-Agent.
- Does not store credentials or send your briefing to a service.
- Publicly generated results contain only feed fields you choose to export; keep your archive local if you need private profiles.
- Respect the license, usage terms, and rate limits of each feed. DeshPulse is an independent project and is not affiliated with the publishers.

## Contributing

Focused improvements are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), review the open issues, and send a pull request. Good first areas include feed parsing edge cases, accessibility, source validation, regional profile examples, and tests.

## License

MIT. See [LICENSE](LICENSE).
