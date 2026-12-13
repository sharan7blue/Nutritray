#!/usr/bin/env python3
"""Banned-lexicon gate. NutriTray rule 3: no health claims, verdicts or grades.

Scans rendered HTML (pages and email) for words the interface must never use.
Exit 1 on any hit. Run strict in CI: this gate blocks the build.

Only visible text is checked. Script, style and HTML comments are stripped, so a
dependency name or a CSS class cannot fail the build. Words inside a quoted
statutory phrase marked data-statutory-quote are allowed, because the standards'
own words are permitted where they are attributed.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys
from html.parser import HTMLParser

# Rule 3 of roadmap/CLAUDE.md, plus the roadmap's 15 Dec lexicon list.
BANNED = [
    "healthy", "unhealthy", "deficient", "lacking", "low in", "high in",
    "ultra-processed", "ultra processed", "upf", "should eat", "needs more",
    "outdated", "failing", "compliant", "compliance", "approved by", "approved",
    "nutritious", "junk food", "good for you", "bad for you", "balanced diet",
]

# Phrases that legitimately contain a banned substring. Checked before matching.
ALLOWED_PHRASES = [
    "healthy start",          # the statutory NHS scheme name
    "healthy eating in schools",  # a cited document title
]

SKIP_TAGS = {"script", "style", "template", "noscript"}


class VisibleText(HTMLParser):
    """Collect visible text, skipping script/style and attributed statutory quotes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chunks: list[str] = []
        self._skip_depth = 0
        self._quote_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in SKIP_TAGS:
            self._skip_depth += 1
        if any(k == "data-statutory-quote" for k, _ in attrs):
            self._quote_depth += 1
        # Alt text and aria-labels are visible to someone. Check them.
        if self._skip_depth == 0 and self._quote_depth == 0:
            for key, value in attrs:
                if key in ("alt", "aria-label", "title") and value:
                    self.chunks.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        # Closing an element that opened a quote is approximated by depth,
        # which is sufficient because quotes are not nested in practice.
        elif self._quote_depth and tag in ("blockquote", "q", "span", "p", "div"):
            self._quote_depth = max(0, self._quote_depth - 1)

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and self._quote_depth == 0:
            self.chunks.append(data)

    def text(self) -> str:
        return " ".join(self.chunks)


def scan(text: str) -> list[str]:
    """Return the banned terms present in text."""
    lowered = re.sub(r"\s+", " ", text.lower())
    for phrase in ALLOWED_PHRASES:
        lowered = lowered.replace(phrase, " ")
    hits = []
    for term in BANNED:
        # \b on both sides so "upf" does not fire inside "upfront",
        # and "approved" does not fire inside "unapproved" handling below.
        if re.search(rf"\b{re.escape(term)}\b", lowered):
            hits.append(term)
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", help="files or directories to scan")
    ap.add_argument("--ext", default=".html", help="file extension to scan")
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
        parser = VisibleText()
        parser.feed(path.read_text(encoding="utf-8"))
        hits = scan(parser.text())
        if hits:
            failures += 1
            for term in hits:
                print(f"FAIL {path}: banned term {term!r} in visible text")

    checked = len(files)
    if failures:
        print(f"\nlexicon gate: {failures} of {checked} file(s) failed. "
              f"Rule 3 — no health claims, verdicts or grades.")
        return 1
    print(f"lexicon gate: {checked} file(s) clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
