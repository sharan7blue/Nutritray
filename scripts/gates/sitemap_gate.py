#!/usr/bin/env python3
"""Sitemap gate (rule 8).

"No school page in the sitemap until its caterer has a published check."
Placeholder pages at national scale read as scaled content abuse, which is the
one SEO mistake that would cost the whole programmatic strategy.

Cross-references sitemap.xml against the published check results and the
school->caterer map. A /schools/<slug> URL may only appear if that school's
caterer has a check result present and published.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
SCHOOL_URL = re.compile(r"/schools/([^/?#]+)/?$")


def load_json(path: pathlib.Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sitemap", default="apps/web/sitemap.xml")
    ap.add_argument("--schools", default="data/schools.json",
                    help="list of {slug, caterer_slug}")
    ap.add_argument("--checks", default="data/checks",
                    help="directory of check results, each with caterer_slug and published")
    ap.add_argument("--allow-missing", action="store_true",
                    help="pass when the sitemap does not exist yet")
    args = ap.parse_args()

    sitemap = pathlib.Path(args.sitemap)
    if not sitemap.exists():
        if args.allow_missing:
            print(f"sitemap gate: {sitemap} does not exist yet — passing (--allow-missing)")
            return 0
        print(f"FAIL sitemap gate: {sitemap} not found")
        return 1

    try:
        root = ET.parse(sitemap).getroot()
    except ET.ParseError as exc:
        print(f"FAIL sitemap gate: {sitemap} is not valid XML ({exc})")
        return 1

    urls = [el.text.strip() for el in root.findall(".//sm:url/sm:loc", NS) if el.text]
    school_urls = {m.group(1): u for u in urls for m in [SCHOOL_URL.search(u)] if m}

    if not school_urls:
        print(f"sitemap gate: {len(urls)} URL(s), no school pages — nothing to gate")
        return 0

    schools_path = pathlib.Path(args.schools)
    if not schools_path.exists():
        print(f"FAIL sitemap gate: {len(school_urls)} school page(s) in the sitemap but "
              f"{schools_path} does not exist, so no school can be shown to have a check")
        return 1

    school_to_caterer = {}
    data = load_json(schools_path)
    for row in (data if isinstance(data, list) else [data]):
        if isinstance(row, dict) and row.get("slug"):
            school_to_caterer[row["slug"]] = row.get("caterer_slug")

    published_caterers = set()
    checks_dir = pathlib.Path(args.checks)
    if checks_dir.exists():
        for path in sorted(checks_dir.rglob("*.json")):
            try:
                cdata = load_json(path)
            except json.JSONDecodeError:
                continue
            for result in (cdata if isinstance(cdata, list) else [cdata]):
                if not isinstance(result, dict):
                    continue
                if result.get("published") is True and result.get("caterer_slug"):
                    published_caterers.add(result["caterer_slug"])

    failures = 0
    for slug, url in sorted(school_urls.items()):
        caterer = school_to_caterer.get(slug)
        if slug not in school_to_caterer:
            print(f"FAIL {url}: school {slug!r} is not in {schools_path}")
            failures += 1
        elif not caterer:
            print(f"FAIL {url}: school {slug!r} has no caterer mapped, so it cannot have a check")
            failures += 1
        elif caterer not in published_caterers:
            print(f"FAIL {url}: caterer {caterer!r} has no published check — rule 8")
            failures += 1

    if failures:
        print(f"\nsitemap gate: {failures} of {len(school_urls)} school page(s) are in the "
              f"sitemap without a published check. This is the scaled-content-abuse guard.")
        return 1
    print(f"sitemap gate: all {len(school_urls)} school page(s) have a published caterer check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
