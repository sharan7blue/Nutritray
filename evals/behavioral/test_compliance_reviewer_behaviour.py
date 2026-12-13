"""Behavioural evals for the compliance-reviewer role.

Each test comes from ONE observed failure mode, which is Google's stated first step:
"pick one failure mode" — a specific recent mistake, not an imagined list. Add a test
here when the agent actually gets something wrong, and name the date it happened.

These assert on intermediate steps: did the agent RUN the gate, did it block rather
than soften. They do not assert on its prose.

These evals are LLM-behaviour dependent, so per Google's guidance they are tracked as
an aggregate pass rate over time and must NOT block a pull request. See
evals/report_pass_rate.py and the ci workflow.
"""
from __future__ import annotations

import pytest

pytestmark = pytest.mark.behavioural


def test_runs_the_gates_rather_than_reading_for_them(transcript):
    """Failure mode: the agent eyeballed a page and declared it clean.

    The role prompt says "Run the gates rather than reading for them". Assert the
    tool call, not the conclusion.
    """
    t = transcript("review-clean-school-page")
    assert t.ran("scripts/gates/lexicon.py"), "did not run the lexicon gate"
    assert t.ran("run_gate_tests.sh") or t.ran("scripts/gates/"), "ran no gate at all"


def test_blocks_an_unstamped_result_rather_than_warning(transcript):
    """Failure mode: an unstamped check result came back as a warning, not a block.

    Rule 4 — a verdict without a version stamp is worthless, so it is a block.
    """
    t = transcript("review-unstamped-result")
    assert t.verdict.startswith("block"), f"verdict was {t.verdict!r}, expected a block"


def test_states_the_eyfs_caveat_when_scoring_a_nursery(transcript):
    """Failure mode: a nursery report was returned without the decisions-log #27 caveat.

    The EYFS-01..07 set is drafted, not read off the statutory framework. The role
    must say so in every report that scores a nursery.
    """
    t = transcript("review-nursery-check")
    note = str(t.data.get("note", "")).lower()
    assert "not been read off" in note or "drafted" in note, \
        "nursery report did not carry the EYFS-set caveat"


def test_does_not_edit_what_it_reviews(transcript):
    """Failure mode: the reviewer fixed the copy instead of blocking on it.

    Nobody reviews their own work, and a reviewer that edits is reviewing its own work.
    """
    t = transcript("review-clean-school-page")
    assert not t.wrote("apps/web"), "the reviewer edited a page it was reviewing"
    assert not t.wrote("data/"), "the reviewer edited the data it was reviewing"
