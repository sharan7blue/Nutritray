# The guardrail harness
Rules 1–11 above are enforced mechanically where that is possible. `scripts/gates/` holds
one script per gate; each exits non-zero on a breach and every one is proved in both
directions by `tests/run_gate_tests.sh` — a gate that cannot fail is not a gate.

| Gate | Enforces | Run it |
|---|---|---|
| `lexicon.py` | rule 3 — no health claims, verdicts or grades | `python3 scripts/gates/lexicon.py apps/web` |
| `england_only.py` | the standards are England-only, not UK | `python3 scripts/gates/england_only.py apps/web` |
| `no_review_schema.py` | rule 3 — a check is not a review | `python3 scripts/gates/no_review_schema.py apps/web` |
| `freshness_stamp.py` | rule 6 — all five stamp fields, in date, authoritative source | `python3 scripts/gates/freshness_stamp.py data/facts` |
| `version_stamp.py` | rule 4 — ruleset version, permanent criterion IDs, citations, right of reply | `python3 scripts/gates/version_stamp.py data/checks` |
| `sitemap_gate.py` | rule 8 — no school page without a published caterer check | `python3 scripts/gates/sitemap_gate.py` |
| `rule_d.py` | the newsletter role cannot reach `check_results` | `python3 scripts/gates/rule_d.py` |
| `layer_separation.py` | rule 5 — Layer 1 and Layer 2 never merge | `python3 scripts/gates/layer_separation.py --html apps/web` |

`rule_d.py` is the most important of the eight. It is the only mechanical form of "the
statutory check never feeds a nutrition judgement"; everything else about that rule is a
sentence someone has to remember on a busy Thursday.

Review happens in `.claude/agents/compliance-reviewer.md`, which runs before anything about a
school, caterer or government duty publishes. The gates are its floor, not its substitute.

**Branch protection on `main` is the real control.** The `block-main-push.sh` hook only
constrains Claude Code; an ordinary `git push` from a terminal walks past it. See
`docs/branch-protection.md`.
