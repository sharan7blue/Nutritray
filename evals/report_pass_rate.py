#!/usr/bin/env python3
"""Aggregate pass rate for the behavioural evals, over time.

Google's guidance: "avoid blocking PRs on single noisy runs" and track aggregate pass
rate over time as a directional signal. So this records each run and prints the trend.
It always exits 0 — it reports, it does not gate.

Source: developers.googleblog.com, "The Anatomy of Harness Engineering".
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

HISTORY = pathlib.Path(__file__).resolve().parent / "pass-rate-history.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--passed", type=int, required=True)
    ap.add_argument("--failed", type=int, required=True)
    ap.add_argument("--ref", default="")
    ap.add_argument("--window", type=int, default=10, help="runs to average over")
    args = ap.parse_args()

    total = args.passed + args.failed
    rate = (args.passed / total) if total else 0.0
    entry = {"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
             "ref": args.ref, "passed": args.passed, "failed": args.failed,
             "rate": round(rate, 4)}
    with HISTORY.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")

    rows = [json.loads(l) for l in HISTORY.read_text(encoding="utf-8").splitlines() if l.strip()]
    recent = rows[-args.window:]
    avg = sum(r["rate"] for r in recent) / len(recent)

    print(f"behavioural evals: {args.passed}/{total} this run ({rate:.0%})")
    print(f"rolling mean over last {len(recent)} run(s): {avg:.0%}")
    if len(rows) >= 2:
        direction = "up" if rows[-1]["rate"] > rows[-2]["rate"] else (
            "down" if rows[-1]["rate"] < rows[-2]["rate"] else "flat")
        print(f"direction since the previous run: {direction}")
    print("\nThis is a trend, not a gate. It never fails the build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
