# Contributing

Thanks for helping make a calmer, more useful briefing from public feeds.

## Good first contributions

- Add local tests for Atom or RSS parsing edge cases.
- Improve screen reader announcements or keyboard focus in the dashboard.
- Add an English profile for a region or topic with clearly explained keywords.
- Improve source error messages or feed configuration docs.

## Development

```bash
python -m pip install -e . pytest
pytest
python -m deshpulse run --sources data/feeds.india.json --profile profiles/india-public-interest.json --output /tmp/briefing.json
```

Dashboard: `cd web && npm install && npm run dev`.

Go helper: `go test ./...`.

Keep the collector read-only, avoid fetching full article pages, preserve publisher attribution, and avoid adding telemetry. Explain user-facing changes and add tests where useful.

## Pull requests

Use the PR template, link related issues, and include screenshots for visual changes. Keep a change focused so a new contributor can understand and review it.
