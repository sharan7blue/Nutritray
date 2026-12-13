#!/usr/bin/env python3
"""England-only wording gate.

The School Food Standards are England-only. Saying "UK" of them is wrong and
would be a factual error on a page whose whole value is being right about the rules.

Fails where UK-wide wording sits next to a standards/regulation term. Allows "UK"
where it is genuinely UK-wide (UK GDPR, the UK government, a UK-wide benefit).
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

# Terms that are England-only in this product's domain.
ENGLAND_ONLY_TERMS = [
    "school food standards", "menu check", "menu checks", "si 2026/1263",
    "the standards", "free school meals", "eyfs", "early years foundation stage",
    "ofsted", "gias", "academy trust", "multi-academy trust",
]

# "UK" uses that are correct and must not fail.
ALLOWED_UK = [
    "uk gdpr", "uk government", "uk law", "uk-wide", "uk wide",
    "across the uk", "the uk as a whole", "nutritray.co.uk", "news.nutritray.co.uk",
    ".co.uk",
]

UK_PATTERN = re.compile(r"\b(uk|united kingdom|britain|british isles|nationwide)\b")
# Sentence split that tolerates abbreviations well enough for a lint.
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n{2,}|</p>|</li>|</h[1-6]>")


def strip_tags(html: str) -> str:
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return html


def scan(html: str) -> list[tuple[str, str]]:
    """Return (uk_term, sentence) for every sentence mixing UK wording with an England-only term."""
    text = strip_tags(html)
    findings = []
    for raw in SENTENCE.split(text):
        if not raw:
            continue
        sentence = re.sub(r"<[^>]+>", " ", raw)
        sentence = re.sub(r"\s+", " ", sentence).strip()
        if not sentence:
            continue
        lowered = sentence.lower()
        for allowed in ALLOWED_UK:
            lowered = lowered.replace(allowed, " ")
        uk = UK_PATTERN.search(lowered)
        if not uk:
            continue
        if any(term in lowered for term in ENGLAND_ONLY_TERMS):
            findings.append((uk.group(0), sentence[:160]))
    return findings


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
        for term, sentence in scan(path.read_text(encoding="utf-8")):
            failures += 1
            print(f"FAIL {path}: {term!r} used of an England-only rule -> {sentence!r}")
    if failures:
        print(f"\nengland-only gate: {failures} finding(s). "
              f"The School Food Standards apply to England, not the UK.")
        return 1
    print(f"england-only gate: {len(files)} file(s) clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
