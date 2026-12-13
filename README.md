# NutriTray

A school food directory for England. Free for parents, paid for institutions.
`nutritray.co.uk`

Product context, the eleven non-negotiable rules and the design tokens are in
[`CLAUDE.md`](CLAUDE.md). Phased build order lives with the roadmap.

## What is in this repository right now

The **guardrail harness** only. There is no site or app yet; this is the layer that stops
the site and app getting the things wrong that would be expensive or embarrassing to
get wrong.

```
.github/workflows/ci.yml     every gate, run on push and pull request
.github/workflows/codeql.yml CodeQL, weekly and on pull request
scripts/gates/               one script per rule, each exits non-zero on a breach
db/policies/                 the Rule D read-only newsletter role
tests/run_gate_tests.sh      proves each gate passes clean input AND fails dirty input
docs/branch-protection.md    the repository settings only Sharan can apply
.claude/agents/              the compliance reviewer
```

## Running the gates locally

```bash
bash tests/run_gate_tests.sh          # 16 assertions, no database needed for 14 of them
```

The two schema gates need Postgres:

```bash
export DATABASE_URL=postgresql://localhost/nutritray_dev
psql "$DATABASE_URL" -f db/policies/0001_rule_d_newsletter_role.sql
python3 scripts/gates/rule_d.py
python3 scripts/gates/layer_separation.py --dsn "$DATABASE_URL"
```

## The two gates worth understanding before you change anything

**`rule_d.py`** asserts that the newsletter's Postgres role can read one view — school slug,
day and dish name — and nothing else. It cannot reach `check_results`, `check_criteria` or
any standards version. This is the only mechanical form of the rule that the statutory menu
check never feeds a nutrition judgement.

**`layer_separation.py`** asserts that no column, foreign key or view joins the free public
menu check (Layer 1) to the institution's paid provenance declaration (Layer 2), and that no
absence of a declaration is ever scored against anyone.

Both are cheap now and expensive later, which is why they exist before the schema they guard.
