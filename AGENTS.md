# Agents

A short map. Follow the links rather than inlining their content here — always-on
instructions stay short, and the deeper files load when they are relevant.

## Where things are

| What | Where |
|---|---|
| The eleven non-negotiable product rules | [`CLAUDE.md`](CLAUDE.md) |
| What each gate enforces and how to run it | [`GATES.md`](GATES.md) |
| What blocks a merge, what only reports | [`TESTING.md`](TESTING.md) |
| Repository settings only Sharan can apply | [`docs/branch-protection.md`](docs/branch-protection.md) |
| Roles | `.claude/agents/` |
| Why the roles are split this way | [`docs/agent-org-chart.md`](docs/agent-org-chart.md) |
| Guardrails: sandbox, static rules, classifier | `.claude/settings.json`, `scripts/hooks/` |

## The rules that apply to every role

- UK English, plain words, no emoji.
- Every fact, price or claim links to its source with an as-of date. No invented numbers,
  schools, customers or testimonials.
- Separate evidence from judgement. Say when a figure is a target, a vendor claim, sample
  data or a guess, and label sample data on every surface that shows it.
- Search before stating any current fact — prices, policy dates, who holds a role.
- Nobody reviews their own work. Code and copy go to `qa-tester`; anything about a school,
  caterer, check or government duty goes to `compliance-reviewer` before it publishes.
- Drafting is automatic, sending is Sharan's. No agent sends the newsletter, sends a B2B
  email, changes a statutory rule file or merges to `main`, whatever its accuracy.
- A statutory check, an allergen filter or a banned word is deterministic code, never an
  LLM. If you are about to add an agent in front of one, read
  [`docs/agent-org-chart.md`](docs/agent-org-chart.md) first.
- Never put client data, secrets or personal prospect data in this repository.
- Hand work over through `docs/status/<date>-<role>.md`. Never edit another role's output.
- If a task has no done-when, stop and say so rather than guessing.

## Founder approval is always required for

Merging to `main`; DNS, email or billing changes; sending or posting anything to anyone;
spending money; accessing a client's Search Console data. Drafting is automatic; sending is
Sharan's.

## Guardrails, in the order they fire

1. **Sandbox.** Writes limited to the workspace and `/tmp`; network off; `.env`, `~/.ssh`
   and cloud credential paths blocked.
2. **Static rules**, evaluated deny, then ask, then allow — in `.claude/settings.json`.
3. **Classifier** — `scripts/hooks/safety_gate.py`, for what a pattern cannot settle:
   whether a command is reaching production, a live send, or a real person. It errs
   towards blocking.

A hook deny blocks even an allow-listed command. A static deny still wins over both.
