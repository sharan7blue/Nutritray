# Branch protection on `main`

The hook in `scripts/hooks/block-main-push.sh` stops Claude Code pushing to `main`. It does
**not** stop an ordinary `git push` from a terminal, a merge in the GitHub UI, or anyone else.
Branch protection is the control that actually holds. These are repository settings, so only
Sharan can apply them.

## Settings to apply

**Settings → Branches → Add branch ruleset**, target `main`:

- Restrict deletions
- Block force pushes
- Require linear history
- Require a pull request before merging
  - Required approvals: 0 (solo founder — the point is the checks, not a second pair of eyes)
  - Dismiss stale approvals on new commits
- **Require status checks to pass** — this is the part that matters. Add:
  - `NutriTray rules`
  - `HTML and links`
  - `Accessibility (WCAG 2.2 AA)`
  - `Lighthouse budgets`
  - `Secret scan`
  - Require branches to be up to date before merging

## Also enable

**Settings → Code security**:

- Dependency graph, Dependabot alerts, Dependabot security updates
- Secret scanning **and push protection** — this is the one that stops the Resend API key
  and the Supabase service-role key reaching GitHub in the first place
- CodeQL default setup off; this repo uses the workflow at `.github/workflows/codeql.yml`

## A note on what a required check cannot do

A required status check can only block a merge once the check exists and has run. Until
`apps/web/` contains pages, the accessibility and Lighthouse jobs have nothing to measure, so
add those two as required checks when the Phase 0 pages land rather than now. `NutriTray
rules` and `Secret scan` are useful from the first commit.
