"""The gates themselves, as unit-style checks.

These are deterministic and they BLOCK the merge. They are not evals in Google's
sense — they are correctness checks on published output — but they live beside the
evals so one command runs everything.
"""
from __future__ import annotations

import subprocess
import sys

import pytest

GATES = [
    # (gate, passing input, failing input)
    ("lexicon.py", ["tests/fixtures/pass/school-page.html"], ["tests/fixtures/fail/lexicon.html"]),
    ("england_only.py", ["tests/fixtures/pass/school-page.html"], ["tests/fixtures/fail/england-only.html"]),
    ("no_review_schema.py", ["tests/fixtures/pass/school-page.html"], ["tests/fixtures/fail/review-schema.html"]),
    ("freshness_stamp.py", ["tests/fixtures/pass/facts", "--today", "2026-12-13"],
     ["tests/fixtures/fail/facts", "--today", "2026-12-13"]),
    ("version_stamp.py", ["tests/fixtures/pass/checks"], ["tests/fixtures/fail/checks"]),
]


def run(gate: str, args: list[str], repo) -> int:
    return subprocess.run(
        [sys.executable, f"scripts/gates/{gate}", *args],
        cwd=repo, capture_output=True, text=True,
    ).returncode


@pytest.mark.parametrize("gate,ok_args,bad_args", GATES, ids=[g[0] for g in GATES])
def test_gate_passes_clean_input(gate, ok_args, bad_args, repo):
    assert run(gate, ok_args, repo) == 0, f"{gate} rejected input it should accept"


@pytest.mark.parametrize("gate,ok_args,bad_args", GATES, ids=[g[0] for g in GATES])
def test_gate_fails_dirty_input(gate, ok_args, bad_args, repo):
    # A gate that cannot fail is not a gate.
    assert run(gate, bad_args, repo) == 1, f"{gate} accepted input it should reject"
