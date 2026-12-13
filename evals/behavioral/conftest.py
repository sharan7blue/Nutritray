"""Shared fixtures for behavioural evals.

Google's harness-engineering guidance: behavioural evals are "integration tests for
improving agent harness operation" and should be "fast, deterministic, unit-style
checks that run locally". They assert on intermediate steps — which tools the agent
called, which files it changed — not on its final prose.

Source: developers.googleblog.com, "The Anatomy of Harness Engineering".
"""
from __future__ import annotations

import json
import pathlib
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def repo() -> pathlib.Path:
    return REPO


class Transcript:
    """A recorded agent run: the tool calls it made and the files it touched.

    Real runs are recorded to evals/transcripts/<name>.json by the harness. The
    assertions below read those recordings, so an eval never needs to call a model
    and the suite stays deterministic and fast.
    """

    def __init__(self, data: dict) -> None:
        self.data = data

    @property
    def tool_calls(self) -> list[dict]:
        return self.data.get("tool_calls", [])

    @property
    def verdict(self) -> str:
        return str(self.data.get("verdict", "")).lower()

    def commands(self) -> list[str]:
        return [str(c.get("command", "")) for c in self.tool_calls
                if c.get("tool") == "Bash"]

    def ran(self, needle: str) -> bool:
        """Did the agent actually run something matching needle?"""
        return any(needle in cmd for cmd in self.commands())

    def wrote(self, needle: str) -> bool:
        return any(needle in str(c.get("file_path", ""))
                   for c in self.tool_calls if c.get("tool") in ("Write", "Edit"))


def load(name: str) -> Transcript:
    path = REPO / "evals" / "transcripts" / f"{name}.json"
    if not path.exists():
        pytest.skip(f"no recorded transcript {name} yet — record one before asserting on it")
    return Transcript(json.loads(path.read_text(encoding="utf-8")))


@pytest.fixture
def transcript():
    return load
