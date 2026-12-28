"""DeshPulse command-line runner."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys

from .briefing import build_briefing
from .feeds import FeedError, fetch_feed
from .render import render_markdown


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read {path}: {exc}") from exc


def run(args: argparse.Namespace) -> int:
    try:
        source_data = _read_json(args.sources)
        profile = _read_json(args.profile)
    except ValueError as exc:
        print(f"deshpulse: {exc}", file=sys.stderr)
        return 2
    sources = source_data.get("sources", []) if isinstance(source_data, dict) else source_data
    if not isinstance(sources, list) or not sources:
        print("deshpulse: sources file needs a non-empty 'sources' array.", file=sys.stderr)
        return 2
    items, errors = [], []
    with ThreadPoolExecutor(max_workers=min(8, len(sources))) as pool:
        futures = {pool.submit(fetch_feed, source): source for source in sources}
        for future in as_completed(futures):
            source = futures[future]
            try:
                items.extend(future.result())
            except FeedError as exc:
                errors.append(str(exc))
                print(f"deshpulse: warning: {exc}", file=sys.stderr)
    if not items and errors:
        return 1
    briefing = build_briefing(items, profile, hours=args.hours, limit=args.limit)
    payload = json.dumps(briefing, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(render_markdown(briefing) + "\n", encoding="utf-8")
    if errors:
        print(f"deshpulse: {len(errors)} feed(s) failed; briefing includes successful feeds only.", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="deshpulse", description="Create an English briefing from public RSS and Atom feeds.")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("run", help="collect, rank, and render a profile-driven briefing")
    command.add_argument("--sources", type=Path, required=True)
    command.add_argument("--profile", type=Path, required=True)
    command.add_argument("--hours", type=int, default=24)
    command.add_argument("--limit", type=int, default=30)
    command.add_argument("--output", type=Path, help="JSON destination; stdout when omitted")
    command.add_argument("--markdown", type=Path, help="optional Markdown destination")
    args = parser.parse_args(argv)
    if args.hours < 1 or args.limit < 1:
        parser.error("--hours and --limit must be positive")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
