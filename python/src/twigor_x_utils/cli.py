"""Command line tool: twigor-x date | id | count | split | parse | extract"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from typing import Dict, List, Optional

from . import (
    MAX_POST_LENGTH, __version__, datetime_to_snowflake, extract_hashtags, extract_mentions, extract_urls,
    parse_post_url, snowflake_to_datetime, split_thread, weighted_length,
)


def _read(path: Optional[str]) -> str:
    if path and path != "-":
        with open(path, encoding="utf-8-sig") as fh:
            return fh.read()
    if sys.stdin.isatty():
        print("Reading from the keyboard. Finish with Ctrl+D (Ctrl+Z then Enter on Windows).", file=sys.stderr)
    return sys.stdin.read()


def _emit(rows: List[Dict[str, object]], fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif fmt == "csv" and rows:
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    elif rows:
        for row in rows:
            print("\t".join("" if v is None else str(v) for v in row.values()))


def _refs(args: argparse.Namespace) -> List[str]:
    return args.values or [ln.strip() for ln in _read(args.file).splitlines() if ln.strip()]


def _date(args: argparse.Namespace) -> int:
    rows, failed = [], False
    for value in _refs(args):
        ref = parse_post_url(value)
        moment = snowflake_to_datetime(ref.id) if ref else None
        failed |= moment is None
        rows.append({
            "input": value,
            "id": ref.id if ref else None,
            "utc": moment.isoformat(timespec="milliseconds").replace("+00:00", "Z") if moment else None,
        })
    _emit(rows, args.format)
    if failed:
        print("Some inputs are not post IDs or links, or predate November 2010.", file=sys.stderr)
    return int(failed)


def _parse(args: argparse.Namespace) -> int:
    refs = [(v, parse_post_url(v)) for v in _refs(args)]
    _emit([{
        "input": v, "id": r.id if r else None, "username": r.username if r else None, "url": r.url if r else None,
    } for v, r in refs], args.format)
    return int(any(r is None for _, r in refs))


def _id(args: argparse.Namespace) -> int:
    print(datetime_to_snowflake(datetime.fromisoformat(args.date.replace("Z", "+00:00"))))
    return 0


def _count(args: argparse.Namespace) -> int:
    text = args.text if args.text is not None else _read(args.file).rstrip("\n")
    used = weighted_length(text)
    print(f"{used}/{args.limit}")
    return int(used > args.limit)


def _split(args: argparse.Namespace) -> int:
    posts = split_thread(_read(args.file), args.limit, args.numbering, args.position)
    print(json.dumps(posts, ensure_ascii=False, indent=2) if args.json else "\n\n---\n\n".join(posts))
    return 0


def _extract(args: argparse.Namespace) -> int:
    find = {"urls": extract_urls, "mentions": extract_mentions, "hashtags": extract_hashtags}[args.kind]
    items = find(_read(args.file))
    for item in dict.fromkeys(items) if args.unique else items:
        print(item)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="twigor-x", description="Offline helpers for X (Twitter) IDs, links and post text.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)

    for name, fn, text in (
        ("date", _date, "post IDs or links to UTC creation time"),
        ("parse", _parse, "post links to ID, username and a clean link"),
    ):
        c = sub.add_parser(name, help=text, description=text)
        c.add_argument("values", nargs="*", metavar="ID_OR_LINK")
        c.add_argument("-f", "--file", help="read one value per line from a file (default: standard input)")
        c.add_argument("--format", choices=("text", "csv", "json"), default="text")
        c.set_defaults(run=fn)

    c = sub.add_parser("id", help="date to the smallest post ID at that moment")
    c.add_argument("date", help="ISO date, for example 2026-01-31 or 2026-01-31T09:30:00+03:00")
    c.set_defaults(run=_id)

    c = sub.add_parser("count", help="length as X counts it; exit code 1 when over the limit")
    c.add_argument("text", nargs="?")
    c.add_argument("-f", "--file")
    c.add_argument("--limit", type=int, default=MAX_POST_LENGTH)
    c.set_defaults(run=_count)

    c = sub.add_parser("split", help="split long text into a numbered thread")
    c.add_argument("file", nargs="?")
    c.add_argument("--limit", type=int, default=MAX_POST_LENGTH)
    c.add_argument("--numbering", choices=("slash", "paren", "open", "none"), default="slash")
    c.add_argument("--position", choices=("start", "end"), default="end")
    c.add_argument("--json", action="store_true")
    c.set_defaults(run=_split)

    c = sub.add_parser("extract", help="list the URLs, mentions or hashtags in a text")
    c.add_argument("kind", choices=("urls", "mentions", "hashtags"))
    c.add_argument("file", nargs="?")
    c.add_argument("--unique", action="store_true")
    c.set_defaults(run=_extract)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return args.run(args)
    except (ValueError, OSError) as err:
        print(f"twigor-x: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
