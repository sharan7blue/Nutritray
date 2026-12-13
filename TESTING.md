# Testing and evals

Two kinds of check live here, and the difference matters.

## 1. Deterministic gates — these block the merge

`scripts/gates/` plus `evals/behavioral/test_gates_are_real.py`. They are fast, local,
unit-style checks with no model in the loop, so they are not noisy and they gate.

```bash
bash tests/run_gate_tests.sh          # 16 assertions, both directions
python3 -m pytest evals -m "not behavioural"
```

Every gate is asserted in **both** directions: it must pass clean input and fail dirty
input. A gate that cannot fail is not a gate. If you add a gate, add both fixtures.

## 2. Behavioural evals — these report a trend, they do not block

`evals/behavioral/test_compliance_reviewer_behaviour.py`. These depend on how a model
behaves, so a single run is noisy. Google's harness-engineering guidance is explicit:
avoid blocking pull requests on single noisy runs, and track the aggregate pass rate over
time as a directional signal.

```bash
python3 -m pytest evals -m behavioural
python3 evals/report_pass_rate.py --passed 4 --failed 0 --ref "$(git rev-parse --short HEAD)"
```

The rolling mean is appended to `evals/pass-rate-history.jsonl`. It never fails a build.

### How to write one

Follow Google's three steps.

1. **Pick one failure mode.** One specific, recent mistake the agent actually made — not
   an imagined list. Name the date in the docstring.
2. **Write assertions that match the task's complexity.** Strict single-turn checks for
   simple tasks. For complex ones, check the outcome rather than a rigid tool sequence.
3. **Assert on intermediate steps, not final prose.** Did the agent *run* the lexicon
   gate? Did it return a block rather than a softened warning? Not: did its summary read
   well.

Evals read recorded transcripts from `evals/transcripts/<name>.json`, so they never call
a model and the suite stays deterministic. A test whose transcript is missing skips with
a message rather than failing.

## The honest note on sequencing

Google's guidance says plainly that **evals come second** — start with instinct and
dogfooding, and add evals once the agent handles routine tasks, to guard against
regressions. The behavioural evals here were written before the compliance reviewer had
made any real mistakes, because Sharan asked for the full harness before 20 December 2026.
They are therefore scaffolding with four plausible failure modes in it, not four observed
ones. Replace each with a real failure as it happens, and delete any that never fires.

The deterministic gates are a different thing and that caveat does not apply to them: they
check published output against the product's own rules, and they are cheap now and
expensive to retrofit.

Source: [The Anatomy of Harness Engineering](https://developers.googleblog.com/the-anatomy-of-harness-engineering-how-to-evaluate-iterate-and-guard-ai-coding-agents/)
