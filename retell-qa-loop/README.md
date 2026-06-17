# retell-qa-loop

Iterative test → fix → retest cycles on a Retell agent's prompt. Each loop runs the same scripted tests against the chat copy, surfaces friction with root-cause pointers into the prompt, applies surgical fixes, and retests. Builds on `test-retell-agent`.

## When this skill runs

- After a major prompt update, to confirm the changes stuck across many scenarios
- When an agent is "almost right" and needs polish across 10+ common flows
- Whenever you'd otherwise iterate by hand and lose track of what changed

## Parameters

- `loops` — how many test → fix → retest cycles (default 2, max 5; diminishing returns after that)
- `flows` — which flows to iterate on (e.g., "Flow 1 only", or "all 3")
- `tests_per_flow` — unique scenarios per flow (default 5)

## How to invoke

Talk naturally:
- "Run the QA loop"
- "Test, fix, retest — loop it 3 times"
- "Iterate on the prompt across all 3 flows"

## What stays disciplined

1. **Live LLM is never patched during the loop.** All edits go to the chat LLM. Live only updates at the end, after you approve.
2. **Surgical fixes only.** Edit the offending line → reword → move (primacy effect) → add as last resort. Never shotgun-patch 10 things at once.
3. **No bloat.** Net prompt growth across the entire loop should stay under ~10%. If you add 200 chars, cut 200 elsewhere.
4. **No shouting.** If a rule is being ignored, reword it — don't sprinkle more CAPS or "CRITICAL".
5. **Every iteration retests the exact same scenarios.** Otherwise you can't measure improvement.

## Output

A QA Loop Report:
- Friction count per iteration (critical / major / minor)
- Every fix applied, with old → new diff and rationale
- Net prompt size delta
- Remaining issues (deferred + reason)
- Recommendation: deploy to live? more iterations?

For the per-iteration workflow, the surgical-fix recipe table, and decision points between iterations, see `SKILL.md`.
