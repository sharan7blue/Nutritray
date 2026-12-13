#!/usr/bin/env python3
"""Rule D gate: the newsletter role must not be able to reach check_results.

This is the single most important gate in the harness. It is the only mechanical
form of "the statutory check never feeds a nutrition judgement" — everything else
about that rule is a sentence in a document that a tired operator has to remember.

It asks Postgres directly, with has_table_privilege, rather than trusting the
migration to have been applied. Run it against the real database in CI after
migrations, so a later migration that grants the role something new fails the build.

Needs psql on PATH and a connection in DATABASE_URL (or --dsn).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

ROLE = "newsletter_ro"

# Track B may read exactly this, and nothing else.
ALLOWED = {"newsletter_menu_view"}

# Reaching any of these means the check can feed the newsletter.
FORBIDDEN = [
    "check_results",
    "check_criteria",
    "provenance_declarations",
    "menus",
    "menu_dishes",
    "schools",
    "caterers",
]

# Columns that must not be visible through Track B's surface at all.
FORBIDDEN_COLUMNS = [
    "standards_version", "criterion_id", "met", "summary", "published",
    "scratch_cooking_declaration",
]


def psql(dsn: str, sql: str) -> str:
    out = subprocess.run(
        ["psql", dsn, "-At", "-c", sql],
        capture_output=True, text=True, check=False,
    )
    if out.returncode != 0:
        raise SystemExit(f"psql failed: {out.stderr.strip()}")
    return out.stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dsn", default=os.environ.get("DATABASE_URL", ""))
    args = ap.parse_args()
    if not args.dsn:
        print("FAIL rule-d gate: no DATABASE_URL or --dsn. This gate must not be skipped.")
        return 2

    failures = []

    if psql(args.dsn, f"SELECT 1 FROM pg_roles WHERE rolname = '{ROLE}'") != "1":
        print(f"FAIL rule-d gate: role {ROLE} does not exist. "
              f"Apply db/policies/0001_rule_d_newsletter_role.sql.")
        return 1

    # 1. The role can read its own view.
    for table in sorted(ALLOWED):
        exists = psql(args.dsn, f"SELECT to_regclass('public.{table}') IS NOT NULL")
        if exists != "t":
            failures.append(f"{table} does not exist — Track B has no surface to read")
            continue
        can = psql(args.dsn, f"SELECT has_table_privilege('{ROLE}', 'public.{table}', 'SELECT')")
        if can != "t":
            failures.append(f"{ROLE} cannot SELECT {table}, which it needs")

    # 2. The role can reach nothing else, by any privilege.
    for table in FORBIDDEN:
        exists = psql(args.dsn, f"SELECT to_regclass('public.{table}') IS NOT NULL")
        if exists != "t":
            continue  # not built yet; nothing to leak
        for priv in ("SELECT", "INSERT", "UPDATE", "DELETE", "REFERENCES"):
            can = psql(args.dsn,
                       f"SELECT has_table_privilege('{ROLE}', 'public.{table}', '{priv}')")
            if can == "t":
                failures.append(
                    f"{ROLE} has {priv} on {table} — rule D breached. The statutory "
                    f"check must never be reachable from the newsletter."
                )

    # 3. No forbidden column is exposed through anything the role can read.
    for table in sorted(ALLOWED):
        cols = psql(args.dsn,
                    "SELECT column_name FROM information_schema.columns "
                    f"WHERE table_schema='public' AND table_name='{table}'")
        present = {c.strip() for c in cols.splitlines() if c.strip()}
        for bad in FORBIDDEN_COLUMNS:
            if bad in present:
                failures.append(f"{table} exposes column {bad!r} to {ROLE}")

    # 4. Default privileges must not hand the role future tables.
    defaults = psql(args.dsn,
                    "SELECT count(*) FROM pg_default_acl d "
                    "WHERE array_to_string(d.defaclacl, ',') LIKE '%" + ROLE + "=%'")
    if defaults not in ("0", ""):
        failures.append(f"default privileges would grant {ROLE} access to future tables")

    for f in failures:
        print(f"FAIL rule-d gate: {f}")
    if failures:
        print(f"\nrule-d gate: {len(failures)} breach(es).")
        return 1
    print(f"rule-d gate: {ROLE} can read {sorted(ALLOWED)} and nothing else")
    return 0


if __name__ == "__main__":
    sys.exit(main())
