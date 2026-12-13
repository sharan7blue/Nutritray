#!/usr/bin/env python3
"""FreshnessStamp completeness gate (rule 6).

Every restated government or council fact must carry all five of:
  value, source_url, source_published, checked_on, next_check_due

The roadmap's test of this: "if a page cannot render the stamp, the fact behind it
was not recorded properly."

Also fails on a stamp that is past its next_check_due, and on a source_url that is
not a government, council, legislation or named-body domain, because a restated
duty cited to a blog is not a cited duty.

ASSUMED CONTRACT (set here because no schema existed when this was written):
facts live as JSON under data/facts/, each file either one object or a list of them.
Change the path, not the five required keys.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from urllib.parse import urlparse

REQUIRED = ("value", "source_url", "source_published", "checked_on", "next_check_due")
DATE_FIELDS = ("source_published", "checked_on", "next_check_due")

# A restated duty must cite an authoritative publisher.
TRUSTED_SUFFIXES = (
    ".gov.uk", ".legislation.gov.uk", ".nhs.uk", ".parliament.uk",
    ".ac.uk", ".org.uk",
)


def parse_date(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def check_fact(fact: dict, where: str, today: dt.date) -> list[str]:
    problems = []
    fact_id = fact.get("id") or fact.get("slug") or "<no id>"
    prefix = f"{where} [{fact_id}]"

    for key in REQUIRED:
        if key not in fact or fact[key] in (None, "", []):
            problems.append(f"{prefix}: missing {key}")

    for key in DATE_FIELDS:
        if key in fact and fact[key] not in (None, ""):
            if parse_date(fact[key]) is None:
                problems.append(f"{prefix}: {key}={fact[key]!r} is not an ISO date (YYYY-MM-DD)")

    checked = parse_date(fact.get("checked_on", ""))
    due = parse_date(fact.get("next_check_due", ""))
    published = parse_date(fact.get("source_published", ""))

    if checked and checked > today:
        problems.append(f"{prefix}: checked_on {checked} is in the future")
    if published and published > today:
        problems.append(f"{prefix}: source_published {published} is in the future")
    if checked and due and due <= checked:
        problems.append(f"{prefix}: next_check_due {due} is not after checked_on {checked}")
    if due and due < today:
        problems.append(f"{prefix}: STALE — next_check_due {due} has passed (today {today})")

    url = str(fact.get("source_url", ""))
    if url:
        host = (urlparse(url).hostname or "").lower()
        if not host:
            problems.append(f"{prefix}: source_url {url!r} has no host")
        elif not any(host == s.lstrip(".") or host.endswith(s) for s in TRUSTED_SUFFIXES):
            problems.append(
                f"{prefix}: source_url host {host!r} is not a government, council, "
                f"NHS, parliament or named-body domain"
            )
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", default=["data/facts"])
    ap.add_argument("--today", help="override today, for tests (YYYY-MM-DD)")
    ap.add_argument("--allow-empty", action="store_true",
                    help="pass when no fact files exist yet (use before the data layer lands)")
    args = ap.parse_args()

    today = parse_date(args.today) if args.today else dt.date.today()
    if today is None:
        print(f"--today={args.today!r} is not an ISO date")
        return 2

    files: list[pathlib.Path] = []
    for raw in args.paths:
        p = pathlib.Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.json")))
        elif p.is_file():
            files.append(p)

    if not files:
        msg = "freshness-stamp gate: no fact files found"
        if args.allow_empty:
            print(f"{msg} — passing because --allow-empty is set")
            return 0
        print(f"FAIL {msg}. Pass --allow-empty only until the data layer exists.")
        return 1

    problems: list[str] = []
    count = 0
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path}: invalid JSON ({exc})")
            continue
        facts = data if isinstance(data, list) else [data]
        for i, fact in enumerate(facts):
            if not isinstance(fact, dict):
                problems.append(f"{path}[{i}]: not an object")
                continue
            count += 1
            problems.extend(check_fact(fact, f"{path}[{i}]", today))

    for p in problems:
        print(f"FAIL {p}")
    if problems:
        print(f"\nfreshness-stamp gate: {len(problems)} problem(s) across {count} fact(s). "
              f"Rule 6 — value, source URL, source date, date checked, next check due.")
        return 1
    print(f"freshness-stamp gate: {count} fact(s) complete and in date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
