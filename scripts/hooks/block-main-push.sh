#!/usr/bin/env bash
# PreToolUse hook: never push to main.
#
# NOTE: this constrains Claude Code only. An ordinary `git push` from a terminal walks
# straight past it, which is why branch protection on GitHub is the real control and
# this is only the inner belt. See docs/branch-protection.md.
input="$(cat)"
if printf '%s' "$input" | grep -Eq 'git +push[^"]*[ :](main|master)([^A-Za-z0-9_-]|$)'; then
  echo "Blocked: pushing to main needs approval and a pull request. Push a branch instead." >&2
  exit 2
fi
exit 0
