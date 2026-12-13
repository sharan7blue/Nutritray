#!/usr/bin/env python3
"""PreToolUse classifier hook: the ambiguous cases a regex cannot express.

Google's codelab layers guardrails in this order: sandbox the blast radius first,
then per-tool-call static allow/ask/deny rules, then a classifier for what is left.
Its stated reason for the third layer is that some rules are hard for a regex — the
example given is whether a force push is intended.

For NutriTray the ambiguous cases are all about hitting something real: a production
database, a live send, a client's Search Console. This hook judges intent from the
whole command rather than matching a pattern, and errs towards asking.

Exit 0 allow, exit 2 block. Reads the tool call as JSON on stdin.
Source: codelabs.developers.google.com/harness-engineering-antigravity
"""
from __future__ import annotations

import json
import re
import sys

# Anything that reaches a real person, a real payment or production data.
# These are not style rules; each one is in CLAUDE.md's "founder approval" list.
IRREVERSIBLE = [
    (r"resend\.com/(emails|broadcasts)", "sending an email to real subscribers"),
    (r"\bapi\.resend\.com\b", "the Resend API"),
    (r"broadcasts?/[A-Za-z0-9_-]+/send", "sending a broadcast"),
    (r"(prod|production|live)[-_.]?(db|database|postgres|supabase)", "a production database"),
    (r"psql[^|;&]*\b(prod|production)\b", "psql against production"),
    (r"\bdrop\s+(table|database|schema)\b", "dropping a table, database or schema"),
    (r"\btruncate\s+table\b", "truncating a table"),
    (r"delete\s+from\s+\w+\s*(;|$)", "an unfiltered DELETE"),
    (r"update\s+\w+\s+set\b(?![^;]*\bwhere\b)", "an UPDATE with no WHERE clause"),
    (r"searchconsole|webmasters/v3", "a client's Search Console data"),
    (r"\bgh\s+api[^|]*-X\s*(POST|PATCH|PUT|DELETE)[^|]*\b(hooks|keys|secrets)\b",
     "repository secrets, keys or webhooks"),
    (r"(stripe|billing|invoice)[^|]*-X\s*POST", "a billing or payment call"),
    (r"\bdig\b.*\bns\b|\bnsupdate\b|route53|cloudflare[^|]*dns", "a DNS change"),
]

# Force-push intent: the codelab's own example of what a regex cannot settle.
FORCE_PUSH = re.compile(r"git\s+push\b[^|;&]*(--force\b(?!-with-lease)|(?<!\w)-f(?!\w))")


def classify(command: str) -> tuple[bool, str]:
    """Return (block, reason)."""
    low = " ".join(command.lower().split())

    for pattern, what in IRREVERSIBLE:
        if re.search(pattern, low):
            return True, (
                f"This looks like {what}, which needs the founder's approval and "
                f"cannot be undone once done. Ask before running it."
            )

    if FORCE_PUSH.search(low):
        # A force push to a shared branch rewrites someone else's history. With
        # --force-with-lease it is safe, which is why only the bare form is blocked.
        return True, (
            "A bare force push rewrites history others may have. Use "
            "--force-with-lease, or push a new branch."
        )

    return False, ""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # Never block on a malformed payload; the static rules still apply.

    command = str(payload.get("command") or payload.get("tool_input", {}).get("command") or "")
    if not command:
        return 0

    block, reason = classify(command)
    if block:
        print(f"Blocked by safety_gate: {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
