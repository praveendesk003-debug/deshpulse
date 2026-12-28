# DeshPulse 🇮🇳

**Fresh India news, in plain English.** DeshPulse gathers current public-interest headlines, ranks them with an editable profile, and keeps the original publisher link beside every story.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-dashboard-3178C6?logo=typescript&logoColor=white)
![Go](https://img.shields.io/badge/Go-summary%20tool-00ADD8?logo=go&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

[Open the live briefing](https://praveendesk003-debug.github.io/deshpulse/) · [View the source config](data/feeds.india.json) · [Contribute](CONTRIBUTING.md)

## What it does

- Checks public sources every six hours for stories from the last 24 hours.
- Combines India coverage metadata from GDELT with official Press Information Bureau releases.
- Ranks stories against an editable JSON profile and shows why each one appeared.
- Keeps short source notes concise and swaps a few formal phrases for everyday words. It does not invent story details.
- Publishes current JSON to the dashboard, where each story links to its publisher.
- Includes a Go tool for adding a briefing to a GitHub Actions job summary.

~~~mermaid
flowchart LR
  A[GDELT India metadata] --> C[Collect and deduplicate]
  B[PIB releases] --> C
  P[Editorial profile] --> D[Rank and balance]
  C --> D --> E[Plain English notes + source links]
  E --> F[Live dashboard]
  E --> G[JSON briefing]
  S[6-hour schedule] --> C
~~~

## Automatic updates

GitHub Actions refreshes the public briefing at 00:13, 06:13, 12:13, and 18:13 UTC. The dashboard shows the newest successful update and has a **Refresh latest news** button to load it again. The scheduled collector uses a 24-hour news window, so each update can include up to 80 selected stories.

You can also run the **Refresh public briefing** workflow from the repository’s Actions tab. The workflow commits the generated JSON only when the data changes, then the Pages workflow republishes the dashboard.

## Run it locally

Requires Python 3.10 or newer.

~~~bash
git clone https://github.com/praveendesk003-debug/deshpulse.git
cd deshpulse
python -m pip install .
deshpulse run --sources data/feeds.india.json --profile profiles/india-public-interest.json --hours 24 --limit 80 --output web/public/briefing.json
~~~

To preview the site locally, run **npm install && npm run dev** from web/. The **Refresh latest news** button reads the generated web/public/briefing.json file. The optional **Load a briefing file** control reads a JSON file in your browser and does not upload it.

## Customize the sources and profile

data/feeds.india.json contains the GDELT query and the PIB RSS feed. Add a source only after checking its feed and reuse terms. RSS sources can include name, url, region, topics, and weight. A GDELT source uses type set to gdelt, a query, and optional timespan and max_records.

profiles/india-public-interest.json controls topics, keywords, exclusions, score threshold, and per-topic limits. Edit the profile to change what the briefing highlights.

~~~bash
deshpulse run \
  --sources data/feeds.india.json \
  --profile profiles/india-public-interest.json \
  --hours 24 \
  --limit 80 \
  --output out/briefing.json \
  --markdown out/briefing.md
~~~

GDELT returns article metadata and publisher URLs, not article text. DeshPulse includes a visible GDELT attribution and a link to each original publisher. GDELT permits dataset redistribution when its project is cited and linked in the [GDELT terms](https://www.gdeltproject.org/about.html#termsofuse). PIB's [copyright policy](https://www.pib.gov.in/content/102_2_Copyright-Policy.aspx?lang=1&reg=3+) permits reproduction of material featured on PIB with prominent source acknowledgement, but excludes third-party material. DeshPulse uses the official PIB feed and displays its source name.

## Go workflow summary

After a run writes briefing.json, add the Markdown summary to a workflow:

~~~bash
go run ./cmd/summary -input briefing.json
~~~

If GITHUB_STEP_SUMMARY is set, the helper writes there. Otherwise, it prints Markdown to stdout.

## Privacy and source care

- The collector requests only the feeds and API configured in data/feeds.india.json.
- It does not fetch full publisher articles or store credentials.
- Published briefing JSON is public because it is committed to this repository for GitHub Pages.
- Respect each publisher’s feed terms and rate limits when adding sources. DeshPulse is independent and not affiliated with the listed sources.

## Contributing

Start with [CONTRIBUTING.md](CONTRIBUTING.md). Useful improvements include feed parsing, regional profiles, accessibility, translation, and test coverage.

## License

MIT. See [LICENSE](LICENSE).