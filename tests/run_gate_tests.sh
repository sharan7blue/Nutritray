#!/usr/bin/env bash
# Proves every gate does two things: passes clean input, and FAILS dirty input.
# A gate that cannot fail is not a gate, so both directions are asserted.
set -uo pipefail
cd "$(dirname "$0")/.."
PASS=0; FAIL=0

expect() {  # expect <wanted-exit> <label> <command...>
  local want="$1" label="$2"; shift 2
  local out; out="$("$@" 2>&1)"; local got=$?
  if [ "$got" = "$want" ]; then
    echo "  ok   $label (exit $got)"; PASS=$((PASS+1))
  else
    echo "  FAIL $label — wanted exit $want, got $got"; echo "$out" | sed 's/^/       /'
    FAIL=$((FAIL+1))
  fi
}

echo "lexicon gate"
expect 0 "clean page passes"        python3 scripts/gates/lexicon.py tests/fixtures/pass/school-page.html
expect 1 "health claims fail"       python3 scripts/gates/lexicon.py tests/fixtures/fail/lexicon.html

echo "england-only gate"
expect 0 "clean page passes"        python3 scripts/gates/england_only.py tests/fixtures/pass/school-page.html
expect 1 "UK-wide wording fails"    python3 scripts/gates/england_only.py tests/fixtures/fail/england-only.html

echo "no-review-schema gate"
expect 0 "School JSON-LD passes"    python3 scripts/gates/no_review_schema.py tests/fixtures/pass/school-page.html
expect 1 "AggregateRating fails"    python3 scripts/gates/no_review_schema.py tests/fixtures/fail/review-schema.html

echo "freshness-stamp gate"
expect 0 "complete stamp passes"    python3 scripts/gates/freshness_stamp.py tests/fixtures/pass/facts --today 2026-12-13
expect 1 "stale + missing fails"    python3 scripts/gates/freshness_stamp.py tests/fixtures/fail/facts --today 2026-12-13

echo "version-stamp gate"
expect 0 "stamped result passes"    python3 scripts/gates/version_stamp.py tests/fixtures/pass/checks
expect 1 "unstamped result fails"   python3 scripts/gates/version_stamp.py tests/fixtures/fail/checks

echo "sitemap gate"
expect 0 "school with check passes" python3 scripts/gates/sitemap_gate.py \
            --sitemap tests/fixtures/pass/sitemap.xml --schools tests/fixtures/pass/schools.json \
            --checks tests/fixtures/pass/checks
expect 1 "school without check fails" python3 scripts/gates/sitemap_gate.py \
            --sitemap tests/fixtures/fail/sitemap.xml --schools tests/fixtures/pass/schools.json \
            --checks tests/fixtures/fail/checks

echo "layer-separation gate (wording)"
expect 0 "agreed fallback passes"   python3 scripts/gates/layer_separation.py --html tests/fixtures/pass/school-page.html
expect 1 "scored absence fails"     python3 scripts/gates/layer_separation.py --html tests/fixtures/fail/layer2.html

if [ -n "${DATABASE_URL:-}" ]; then
  echo "rule-d and layer-separation gate (schema)"
  expect 0 "rule D holds"           python3 scripts/gates/rule_d.py
  expect 0 "layers unjoined"        python3 scripts/gates/layer_separation.py --dsn "$DATABASE_URL"
else
  echo "rule-d and layer-separation schema checks: SKIPPED (no DATABASE_URL)"
fi

echo
echo "$PASS passed, $FAIL failed"
[ "$FAIL" = 0 ]
