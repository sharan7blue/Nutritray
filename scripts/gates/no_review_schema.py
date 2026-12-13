#!/usr/bin/env python3
"""No review/rating structured data on a menu-check page.

A menu check is not a review and NutriTray awards no rating (rule 3). Review or
AggregateRating JSON-LD would ask Google to render stars against a statutory
check, which is both wrong and the kind of thing added by accident while chasing
rich results.

Also fails on starRating, ratingValue and reviewRating anywhere in JSON-LD.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

BANNED_TYPES = {"review", "aggregaterating", "rating", "userreview", "criticreview"}
BANNED_KEYS = {"ratingvalue", "reviewrating", "starrating", "aggregaterating",
               "reviewcount", "ratingcount", "bestrating", "worstrating"}

SCRIPT = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.S | re.I,
)


def walk(node: object, path: str, out: list[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            k = str(key).lower().lstrip("@")
            if k == "type":
                types = value if isinstance(value, list) else [value]
                for t in types:
                    if str(t).lower() in BANNED_TYPES:
                        out.append(f'{path}: @type "{t}"')
            elif k in BANNED_KEYS:
                out.append(f"{path}: key {key!r}")
            walk(value, f"{path}.{key}", out)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            walk(item, f"{path}[{i}]", out)


def scan(html: str) -> list[str]:
    out: list[str] = []
    for i, block in enumerate(SCRIPT.findall(html)):
        try:
            data = json.loads(block)
        except json.JSONDecodeError as exc:
            out.append(f"ld+json block {i}: invalid JSON ({exc})")
            continue
        walk(data, f"ld+json[{i}]", out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--ext", default=".html")
    args = ap.parse_args()

    files: list[pathlib.Path] = []
    for raw in args.paths:
        p = pathlib.Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob(f"*{args.ext}")))
        elif p.is_file():
            files.append(p)

    failures = 0
    for path in files:
        for finding in scan(path.read_text(encoding="utf-8")):
            failures += 1
            print(f"FAIL {path}: {finding}")
    if failures:
        print(f"\nno-review-schema gate: {failures} finding(s). A check is not a review.")
        return 1
    print(f"no-review-schema gate: {len(files)} file(s) clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
