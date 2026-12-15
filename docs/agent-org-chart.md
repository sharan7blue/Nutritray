# The agent org chart

Written 15 December 2026. Designed against Anthropic's published guidance on building
effective agents and on Claude Code subagents, not against a human company's org chart.

## The principle this is built on

Anthropic's guidance is explicit: workflows are LLMs orchestrated through **predefined code
paths**; agents are LLMs that **direct their own process**. Find the simplest thing that
works and add complexity only when it demonstrably improves the outcome. Use an agent for
open-ended problems where the steps cannot be predicted in advance. Use code everywhere
else.

Applied here, that means most of NutriTray is not agents at all, and the roles that look
most important — the statutory check, the dietary safety filter — are the ones that must
never be an LLM.

## The chart

```
                        SHARAN  (one person, not two)
                        sends, merges, spends, signs
                                    |
        ------------------------------------------------------------
        |                           |                              |
  DETERMINISTIC CORE          SUBAGENTS                      SCHEDULED TRIGGERS
  (no LLM, ever)              (Claude Code, .claude/agents/) (the only thing with a clock)
        |                           |                              |
  rules engine                delivery-auditor               daily delivery check
  SFS-01..07 / EYFS-01..07    menu-extractor                 Sunday send reminder
  8 gates in scripts/gates/   newsletter-editor              policy watch (Sept 2027)
  CI, CodeQL, gitleaks        qa-tester
  axe, Lighthouse             corrections-triage
                              compliance-reviewer
```

## What must never be an agent

| Job | Why it is code | Where it lives |
|---|---|---|
| The menu check itself | A statutory result must be reproducible and identical on every run. An LLM is neither. | Rules engine, versioned data |
| Pork, beef, shellfish and vegetarian exclusion | A filter. Regex and a field, not a judgement. | Card schema + gate |
| Banned wording | A word list either appears or it does not. | `scripts/gates/lexicon.py` |
| Track A / Track B separation | Enforced at the database, so forgetting is impossible. | `scripts/gates/rule_d.py` |
| Layer 1 / Layer 2 separation | Same reason. | `scripts/gates/layer_separation.py` |
| Version and freshness stamps | Field presence and a date comparison. | `version_stamp.py`, `freshness_stamp.py` |

Putting an LLM in front of any of these would add latency and cost and make the output less
reliable, not more. They are already built and already proved in both directions by
`tests/run_gate_tests.sh`.

## The six subagents, and why each one earns its place

Anthropic's test for defining a custom subagent: the side task would flood the main
conversation with output nobody will read again, and you keep spawning the same worker with
the same instructions. Each of these passes that test. Each has one responsibility, a
restricted tool list, and a stated limit on its own authority.

| Agent | Model | Why a subagent | Hard stop |
|---|---|---|---|
| `delivery-auditor` | sonnet | Reads the roadmap against the tree; long output, read once | No Write tool. Reports, never builds |
| `menu-extractor` | sonnet | One PDF at a time, high volume, context-heavy | Emits `DRAFT` only. Never scores a menu |
| `newsletter-editor` | opus | Self-contained draft, returns a summary | Never sends. Selects card IDs, never writes a recipe |
| `qa-tester` | sonnet | Runs everything, returns pass or block | Cannot edit what it reviews |
| `corrections-triage` | haiku | Small, narrow, repeated many times | Never applies a patch |
| `compliance-reviewer` | opus | Independent review before publication | Cannot edit or publish |

Two rules hold the set together: **nobody reviews their own work**, and **drafting is
automatic, sending is Sharan's**.

## There is no builder agent, deliberately

Building the site is iterative back-and-forth work. Anthropic's guidance puts that in the
main conversation and keeps subagents for self-contained work that returns a summary. A
"builder" subagent would hand back a wall of diff nobody reads.

## There is no CEO and no CTO

NutriTray is one person. A chart with two human principals double-counts the only reviewer
there is, and every row that says "CTO approves" resolves to Sharan at eleven at night. One
human column, honestly sized, is the constraint the rest has to fit.

## Autonomy, by action rather than by agent

| Action | Autonomy |
|---|---|
| Draft anything | Automatic |
| Extract a menu | Automatic to `DRAFT`; human compares JSON with PDF before publishing |
| Publish a school, caterer or check page | `compliance-reviewer` passes, then Sharan |
| Send the Sunday newsletter | Sharan. Permanently |
| Send a B2B email | Sharan. Permanently |
| Change a statutory rule file | Sharan. Permanently |
| Merge to `main`, DNS, billing | Sharan. Permanently |

The four permanent gates never graduate, whatever any agent's measured accuracy turns out
to be.

## What a subagent cannot do, stated plainly

**A subagent has no clock.** It runs when something runs it. Nothing in `.claude/agents/`
would have noticed on its own that the sign-up page was never built. The thing that notices
is a scheduled trigger, and that is a decision for Sharan, not a promise a markdown file can
make.

**Graduated autonomy needs runs.** Promoting a role once it exceeds some percentage of
zero-edit approvals is sound and cannot start yet: no menu has ever been extracted, so
there is no measurement and anyone quoting one is quoting a guess.

## Sources

- Anthropic, *Building effective agents* — https://www.anthropic.com/research/building-effective-agents
- Claude Code docs, *Create custom subagents* — https://code.claude.com/docs/en/sub-agents
