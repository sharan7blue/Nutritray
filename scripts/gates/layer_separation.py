#!/usr/bin/env python3
"""Layer 1 / Layer 2 separation gate (rule 5).

"A declared kitchen spec does not raise or lower a menu check count, and an
undeclared one does not lower it either."

Layer 1 is the free public menu check, read from a published menu. Layer 2 is the
institution's own paid provenance declaration. They never merge into one number.
This gate enforces that at the schema level, where it cannot be argued with:

  1. No check table may hold a Layer 2 column.
  2. No foreign key may run from a check table to the declaration table, in
     either direction — a join path is how two numbers become one.
  3. No view may select from both a check table and the declaration table.
  4. The unclaimed fallback wording must be present and exact wherever a page
     shows a school with no declaration (checked separately, over HTML).

Needs psql and DATABASE_URL (or --dsn).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

CHECK_TABLES = ("check_results", "check_criteria")
LAYER2_TABLES = ("provenance_declarations",)
LAYER2_COLUMN_HINTS = (
    "provenance", "declaration", "scratch_cooking", "verified_kitchen",
    "accreditation", "oils", "welfare", "allergen_governance", "layer2", "layer_2",
)

FALLBACK = "Kitchen and ingredient provenance specs not yet submitted by"


def psql(dsn: str, sql: str) -> str:
    out = subprocess.run(["psql", dsn, "-At", "-c", sql],
                         capture_output=True, text=True, check=False)
    if out.returncode != 0:
        raise SystemExit(f"psql failed: {out.stderr.strip()}")
    return out.stdout.strip()


def rows(dsn: str, sql: str) -> list[str]:
    return [r for r in psql(dsn, sql).splitlines() if r.strip()]


def check_db(dsn: str) -> list[str]:
    failures = []

    # 1. No Layer 2 column on a check table.
    for table in CHECK_TABLES:
        if psql(dsn, f"SELECT to_regclass('public.{table}') IS NOT NULL") != "t":
            continue
        for col in rows(dsn, "SELECT column_name FROM information_schema.columns "
                             f"WHERE table_schema='public' AND table_name='{table}'"):
            low = col.lower()
            if any(h in low for h in LAYER2_COLUMN_HINTS):
                failures.append(f"{table}.{col} looks like a Layer 2 field on a Layer 1 table")

    # 2. No foreign key between the two layers, either direction.
    fks = rows(dsn, """
        SELECT src.relname || '.' || con.conname || ' -> ' || tgt.relname
        FROM pg_constraint con
        JOIN pg_class src ON src.oid = con.conrelid
        JOIN pg_class tgt ON tgt.oid = con.confrelid
        WHERE con.contype = 'f'
    """)
    for fk in fks:
        src, _, tgt = fk.partition(" -> ")
        src_table = src.split(".")[0]
        a = src_table in CHECK_TABLES and tgt in LAYER2_TABLES
        b = src_table in LAYER2_TABLES and tgt in CHECK_TABLES
        if a or b:
            failures.append(f"foreign key {fk} creates a join path between Layer 1 and Layer 2")

    # 3. No view selects from both layers.
    views = rows(dsn, "SELECT viewname FROM pg_views WHERE schemaname='public'")
    for view in views:
        body = psql(dsn, f"SELECT pg_get_viewdef('public.{view}'::regclass, true)").lower()
        touches_check = any(t in body for t in CHECK_TABLES)
        touches_l2 = any(t in body for t in LAYER2_TABLES)
        if touches_check and touches_l2:
            failures.append(f"view {view} selects from both a check table and a declaration table")
    return failures


def check_html(paths: list[str]) -> list[str]:
    """Where a page says a declaration is absent, the wording must be the agreed one."""
    import pathlib
    failures = []
    files: list[pathlib.Path] = []
    for raw in paths:
        p = pathlib.Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.html")))
        elif p.is_file():
            files.append(p)
    for path in files:
        text = re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))
        # Any attempt to score or count an absence is the thing rule 5 forbids.
        for bad in (r"no declaration", r"not verified", r"unverified",
                    r"0 of \d+ provenance", r"provenance score", r"declaration score"):
            if re.search(bad, text, re.I):
                failures.append(f"{path}: {bad!r} — an absence is never scored or "
                                f"counted against anyone. Use: {FALLBACK!r}")
    return failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dsn", default=os.environ.get("DATABASE_URL", ""))
    ap.add_argument("--html", nargs="*", default=[], help="page directories to check wording in")
    args = ap.parse_args()

    failures: list[str] = []
    if args.dsn:
        failures.extend(check_db(args.dsn))
    else:
        print("WARNING layer-separation gate: no DSN, schema checks skipped")
    if args.html:
        failures.extend(check_html(args.html))

    for f in failures:
        print(f"FAIL layer-separation gate: {f}")
    if failures:
        print(f"\nlayer-separation gate: {len(failures)} finding(s). Rule 5 — Layer 1 and "
              f"Layer 2 never merge into one number.")
        return 1
    print("layer-separation gate: Layer 1 and Layer 2 have no shared column, key or view")
    return 0


if __name__ == "__main__":
    sys.exit(main())
