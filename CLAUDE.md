# NutriTray — project context

## What this is
NutriTray (nutritray.co.uk) is a UK school food directory. It assembles free public data per school, checks the caterer's menu against the School Food Standards, and publishes the result free whether or not the school pays. Web-first, England, single operator. Build order and phase scope live in `roadmap.md` — read it before planning any feature.

Ages 0 to 18, four institutional audiences, one deterministic engine.

## Two audiences, two doors
- **Parents — free, forever, no account.** Find a school, see the menu check, get the "Balance tonight" dinner suggestion, subscribe to the Sunday 6pm newsletter.
- **Institutions — paid.** Four of them, on one engine: state primary and secondary, multi-academy trusts, private day nurseries and chains, independent and prep schools. Governor report PDF, embeddable menu widget, trust roll-up, nursery EYFS pack, Open Day brochure. Draft rate card: £199/yr state school; £169/£139/£115 per school for MATs by band; £249 nursery/EYFS; £699 independent; £999 group. **Prices are draft and untested on any real school.** Caterers are never charged — they are the party being assessed.

## The two layers
- **Layer 1 — public menu check. Outside-in, free forever.** Read from a published menu, run against a versioned ruleset (`2014_school_regs`, `2026_school_regs`, `eyfs_2025_guidance`), published whether or not anyone pays.
- **Layer 2 — Verified Kitchen and Provenance Declaration. Inside-out, paid tiers only.** A five-minute structured declaration by the institution (preparation method, bread and dairy specs, oils, meat welfare and fish sourcing, accreditations with expiry, allergen governance), signed off and dated by the head chef, school business manager or nursery manager. Every field renders a FreshnessStamp: declared value, verifier's role, date verified, renewal due. It is the institution's declaration, named as such — never a badge NutriTray awards, and never inspected by NutriTray.
- **Unclaimed fallback, worded exactly like this:** the Layer 1 check in full, plus *"Kitchen and ingredient provenance specs not yet submitted by [name]"*. No absence is ever scored or counted against anyone.
- **Check IDs are permanent and are what a report cites:** `SFS-01`–`SFS-07` for schools (SFS-07 carries the September 2027 additions), `EYFS-01`–`EYFS-07` for early years. The EYFS seven are currently drafted, not read off the statutory framework — verify at source before scoring any nursery.

## Non-negotiable rules
1. **Caterer is the unit of work, school is the unit of search.** One check per caterer menu cycle, inherited by every school on that contract. The canonical check URL is `/caterers/[slug]/menu-check/[term]`.
2. **Two value pieces, never blurred.** *Menu check* is school-facing and menu-level, worded "meets X of 7 menu checks". *Balance tonight* is a family dinner suggestion. They never share a page section, a badge or a sentence.
3. **No health claims, no verdicts, no grades.** Never the words "healthy", "unhealthy", "outdated", "failing", "compliant" or "UPF-free" in the interface. Counts and the standard's own words only. No review or rating structured data — a check is not a review. **No UPF scoring, at either layer.** The Layer 2 field asking whether desserts, sauces and coatings are made in-house from raw ingredients or bought pre-formed is `scratch_cooking_declaration` (settled 9 Dec 2026). The acronym stays out of the schema, the form and the interface.
4. **Every check is version-stamped** with the ruleset it ran against: 2014 regs, 2026 regs (from Sept 2027), the specified secondary set (from Sept 2028), or `eyfs_2025_guidance` for early years. Standards live as versioned data, never in code, and a verdict without a version stamp is worthless.
5. **Layer 1 and Layer 2 never merge into one number.** A declared kitchen spec does not raise or lower a menu check count, and an undeclared one does not lower it either.
6. **Every restated government or council fact carries a FreshnessStamp:** value, source URL, source publication date, date checked, next check due. Quote, date and link a duty — never paraphrase one, and never state one whose commencement has not been read at source.
7. **No login at launch except `/admin`.** Newsletter preferences, unsubscribe and caterer advance sight all work from signed one-time tokens. No parent accounts, ever.
8. **No school page in the sitemap until its caterer has a published check.** Placeholder pages at national scale read as scaled content abuse.
9. **Never pitch the paid tier on a parent-facing surface.** `/for-schools/*` and `/for-caterers/*` are a walled branch with their own dark header; "For schools" is only ever a text link on parent pages.
10. **Separate evidence from judgement** in anything written for Sharan. Say when a figure is a target, a vendor claim, sample data or a guess. Label sample data on every surface that shows it.
11. **Search before stating any current fact** — prices, policy dates, who holds a role. British spelling. Plain, direct answers.

## Design tokens (from the UI/UX vision canvas — do not invent new ones)
Inter only: 600 headings, 400 body. Primary `#15803D`, tint `#F0FDF4`, ink `#09090B`, muted `#71717A`, border `#E4E4E7`, ground `#FAFAFA`, amber `#FEF3C7` (schools/paid), alert `#B91C1C`. Radius 8px controls / 12px cards. 44px touch targets. Icons 24px stroke, always paired with a word. Primitives: Button, Badge, Input, Chip, Card, Alert. Green = parent action, dark = school action. Header is chosen by route prefix, not a flag.

## Key dates
- **14 Dec 2026** — DfE supporting guidance for the revised standards expected.
- **20 Dec 2026, 6pm** — Issue #1 of the Sunday newsletter.
- **Sept 2027** — revised standards (SI 2026/1263) in force; national compliance framework; schools expected to appoint a lead governor for school food and publish food policy and menus.
- **Sept 2028** — specified secondary set (drinks, cheese, pulses).

## Legal flags
`/corrections`, `/privacy` and `/terms` need a solicitor before the first real school is named. UK GDPR/PECR consent for the subscriber list cannot be retro-fitted. There is no commercial text-and-data-mining exception in UK law. ParentPay is ruled out as a data source. Affiliate income must be disclosed and kept separate from any nutrition sign-off. Not a lawyer and not a financial adviser — flag, don't advise.

---

## The guardrail harness (added 13 Dec 2026)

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
