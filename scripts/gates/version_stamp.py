#!/usr/bin/env python3
"""Version-stamp and criterion-ID gate (rule 4).

"A verdict without a version stamp is worthless." Every check result must record
the ruleset version it ran against, and every criterion it cites must use a
permanent ID and carry a citation to the regulation or named guidance paragraph.

Also enforces rule 3's wording: the published summary must be of the form
"meets X of 7 menu checks" and must not contain a grade or verdict.

ASSUMED CONTRACT: check results live as JSON under data/checks/.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

VALID_VERSIONS = {"2014_school_regs", "2026_school_regs", "eyfs_2025_guidance",
                  "2028_secondary_set"}
SFS = re.compile(r"^SFS-0[1-7]$")
EYFS = re.compile(r"^EYFS-0[1-7]$")
SUMMARY = re.compile(r"^meets [0-7] of 7 menu checks$", re.I)
CITATION_HOSTS = ("legislation.gov.uk", "gov.uk")


def check_result(result: dict, where: str) -> list[str]:
    problems = []
    rid = result.get("id") or result.get("caterer_slug") or "<no id>"
    prefix = f"{where} [{rid}]"

    version = result.get("standards_version")
    if not version:
        problems.append(f"{prefix}: missing standards_version — rule 4, a verdict "
                        f"without a version stamp is worthless")
    elif version not in VALID_VERSIONS:
        problems.append(f"{prefix}: standards_version {version!r} is not one of "
                        f"{sorted(VALID_VERSIONS)}")

    if not result.get("assessed_on"):
        problems.append(f"{prefix}: missing assessed_on")
    if not result.get("menu_source_url"):
        problems.append(f"{prefix}: missing menu_source_url — the check must cite the menu it read")
    if not result.get("menu_sha256"):
        problems.append(f"{prefix}: missing menu_sha256 — the audit trail for what was assessed")

    # Right of reply (the competitor practice adopted as a gate).
    if not result.get("right_of_reply_opened_on"):
        problems.append(f"{prefix}: missing right_of_reply_opened_on — no caterer check "
                        f"publishes before the reply window has opened and is dated")

    criteria = result.get("criteria")
    if not isinstance(criteria, list) or not criteria:
        problems.append(f"{prefix}: criteria must be a non-empty list")
        return problems

    expected = EYFS if version == "eyfs_2025_guidance" else SFS
    label = "EYFS-01..07" if expected is EYFS else "SFS-01..07"
    seen = set()
    for i, crit in enumerate(criteria):
        cp = f"{prefix}.criteria[{i}]"
        if not isinstance(crit, dict):
            problems.append(f"{cp}: not an object")
            continue
        cid = str(crit.get("id", ""))
        if not expected.match(cid):
            problems.append(f"{cp}: id {cid!r} is not a permanent {label} ID")
        elif cid in seen:
            problems.append(f"{cp}: duplicate criterion {cid}")
        else:
            seen.add(cid)
        if crit.get("met") not in (True, False):
            problems.append(f"{cp}: met must be true or false, not {crit.get('met')!r}")
        citation = str(crit.get("citation_url", ""))
        if not citation:
            problems.append(f"{cp}: missing citation_url — each criterion cites its "
                            f"regulation or guidance paragraph")
        elif not any(h in citation for h in CITATION_HOSTS):
            problems.append(f"{cp}: citation_url {citation!r} is not on legislation.gov.uk or gov.uk")

    if len(seen) != 7:
        problems.append(f"{prefix}: {len(seen)} distinct criteria, expected all 7 of {label}")

    summary = str(result.get("summary", ""))
    if not summary:
        problems.append(f"{prefix}: missing summary")
    elif not SUMMARY.match(summary.strip()):
        problems.append(f"{prefix}: summary {summary!r} must read exactly "
                        f'"meets X of 7 menu checks" — rule 3, no grades or verdicts')
    else:
        met = sum(1 for c in criteria if isinstance(c, dict) and c.get("met") is True)
        stated = int(re.search(r"\d", summary).group(0))
        if met != stated:
            problems.append(f"{prefix}: summary says {stated} but {met} criteria are met")

    # Rule 5: a Layer 2 declaration must not appear inside a Layer 1 result.
    for forbidden in ("layer2", "layer_2", "provenance", "declaration",
                      "scratch_cooking_declaration", "verified_kitchen"):
        if forbidden in result:
            problems.append(f"{prefix}: contains {forbidden!r} — rule 5, Layer 1 and "
                            f"Layer 2 never merge into one number")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", default=["data/checks"])
    ap.add_argument("--allow-empty", action="store_true")
    args = ap.parse_args()

    files: list[pathlib.Path] = []
    for raw in args.paths:
        p = pathlib.Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.json")))
        elif p.is_file():
            files.append(p)

    if not files:
        if args.allow_empty:
            print("version-stamp gate: no check results yet — passing (--allow-empty)")
            return 0
        print("FAIL version-stamp gate: no check results found.")
        return 1

    problems: list[str] = []
    count = 0
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path}: invalid JSON ({exc})")
            continue
        results = data if isinstance(data, list) else [data]
        for i, result in enumerate(results):
            if not isinstance(result, dict):
                problems.append(f"{path}[{i}]: not an object")
                continue
            count += 1
            problems.extend(check_result(result, f"{path}[{i}]"))

    for p in problems:
        print(f"FAIL {p}")
    if problems:
        print(f"\nversion-stamp gate: {len(problems)} problem(s) across {count} result(s).")
        return 1
    print(f"version-stamp gate: {count} check result(s) properly stamped and cited")
    return 0


if __name__ == "__main__":
    sys.exit(main())
