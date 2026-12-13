#!/usr/bin/env bash
# PreToolUse hook: review and research roles write only under docs/.
# Exit code 2 blocks the call and shows the reason to Claude.
input="$(cat)"
path="$(printf '%s' "$input" | sed -n 's/.*"file_path"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)"
case "$path" in
  "" ) exit 0 ;;
  */docs/*|docs/*|*/.claude/agent-memory/*|.claude/agent-memory/*) exit 0 ;;
esac
echo "Blocked: this role writes only under docs/. Hand code and page changes to the developer through docs/status." >&2
exit 2
