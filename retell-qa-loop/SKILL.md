---
name: retell-qa-loop
description: Run iterative test→fix→retest loops on a Retell agent's prompt using chat testing. Takes a loop count (default 2). Each iteration runs the same scripted tests, identifies friction with root-cause pointers into the prompt, applies SURGICAL fixes (no bloat), and retests. Trigger when Jeaviit says "run the QA loop," "test fix retest," "loop it N times," or asks for iterative prompt refinement on a Retell agent. Requires the test-retell-agent skill workflow as the testing foundation.
---

# Retell QA Loop (Test → Fix → Retest Iterator)

Iterative refinement of a Retell agent prompt via repeated chat tests. Each loop surfaces friction, applies surgical fixes, and validates on retest.

## When To Use

- Jeaviit says "run the loop," "loop this N times," "test and fix repeatedly," "iterate on the prompt"
- After major prompt updates to validate they stick
- When an agent is "almost right" and needs polish across 10+ common scenarios

## Prerequisites

- `test-retell-agent` skill workflow already understood — this skill BUILDS ON IT
- Existing isolated chat agent and chat LLM (created per `test-retell-agent` Step 2-3)
- The LIVE voice agent's LLM ID (reference only — DO NOT modify during loops)
- A defined test set (e.g., "5 stock-inquiry tests across 3 flows")

## Parameters

- `loops`: how many full test→fix→retest cycles (default 2, max 5 — diminishing returns after that)
- `flows`: which flows to iterate on (e.g., "Flow 1 only" or "all 3")
- `tests_per_flow`: how many unique scenarios per flow (default 5)

## The Loop Structure

```
FOR iteration in 1..loops:
    1. Run tests against chat agent (tests_per_flow × flows)
    2. Compile friction list with root-cause pointers
    3. Apply surgical fixes to CHAT LLM only
    4. Log diff of prompt changes
    5. If iteration < loops: continue to next iteration
End loop: compile cross-iteration report (friction count per loop, resolution rate)
```

## Critical Rules

1. **NEVER patch the live voice agent LLM during the loop.** Only patch the chat LLM. Live LLM only gets updated at the very end, after Jeaviit approves the final prompt.
2. **Surgical fixes only.** Preference order:
   - (a) Fix the existing offending line (edit in place)
   - (b) Reword an existing rule that's being ignored (model isn't obeying → change how it's phrased, not add more)
   - (c) Move a rule's location (primacy effect — if a rule is buried and ignored, move it up)
   - (d) Add a new rule ONLY if no existing rule covers the scenario
3. **No bloat.** If I add N characters, I should cut at least N characters somewhere else (consolidate or delete). Running total target: prompt does not grow more than ~10% across all iterations.
4. **No redundant emphasis.** Don't sprinkle ALL CAPS or "CRITICAL" on already-stated rules — that's how prompts degrade. If the model is ignoring a rule, reword it, don't shout.
5. **Test the fix, don't assume it worked.** Iteration 2 MUST retest the exact same scenarios. If a fix didn't stick, the next iteration tries a different angle.

## Per-Iteration Workflow

### 1. Run tests
Use the `test-retell-agent` skill's chat helper. Run each scenario back-and-forth, noting every bit of friction, however small.

### 2. Compile friction report
For each friction item, record:
- **Symptom** — what the agent did wrong (one sentence)
- **Severity** — critical / major / minor
- **Root cause** — which section of the prompt is producing this (quote the line if you can)
- **Fix type** — edit / reword / move / add / infrastructure (chat-mode quirk, voice setting, etc.)
- **Priority** — fix this iteration? defer? cross-iteration pattern?

### 3. Apply fixes
Write the diff explicitly. Use the form:
```
OLD: <exact old text>
NEW: <exact new text>
WHY: <one sentence why this fix addresses the symptom>
```

### 4. Patch chat LLM
Single `PATCH /update-retell-llm/<chat_llm_id>` with the full updated prompt. Verify the patch succeeded (response 200) and the prompt content is what you expect (spot-check one of the changed sections by re-reading after patch).

### 5. Re-run tests
Exact same scenarios, same order, same caller personas, same scripted inputs. Reset chat session for each test.

### 6. Log per-iteration result
Track:
- Friction count (by severity)
- Friction resolved from last iteration
- New friction introduced by fixes
- Prompt size delta

## Final Report Format

```
QA LOOP REPORT
Agent: <agent_id>
Iterations run: <N>
Tests per iteration: <M>

ITERATION 1 → 2 → ... → N

Friction counts (critical/major/minor):
  Iter 1: X / Y / Z
  Iter 2: X / Y / Z
  ...

Fixes applied across all iterations:
  1. [fix description] — resolved in iter N / still present
  2. ...

Final prompt size: <chars> (delta from start: +X chars, -Y chars, net ±Z)

Remaining issues (if any):
  - [issue] — deferred because [reason]

Recommendation:
  - Deploy to live LLM? (Y/N)
  - Run more iterations? (Y/N)
```

## Anti-Patterns To Avoid

- **Shotgun fixes**: patching 10 things at once and then can't tell what helped. Fix one category per iteration if possible.
- **Shouting the rule**: "NEVER DO X!!!" — if the model is already ignoring "never do X," louder doesn't work. Reword the behavior.
- **Duplicating rules in multiple sections**: the prompt should have ONE place for each rule. If you find yourself repeating, consolidate.
- **Running the loop without a concrete test set**: always define the scenarios UP FRONT, then run them identically each iteration. Otherwise you can't measure improvement.
- **Skipping the diff log**: if you don't write down what you changed, the report is useless.

## Decision Points

After each iteration, before starting the next:
- If friction count went UP: last fix probably caused it. Revert the problematic change, try again.
- If friction count is flat: the remaining issues may be infrastructure (voice settings, KB data, chat-mode behavior), not prompt. Note and potentially stop early.
- If friction count went DOWN: good, continue.

## Loop Hygiene

- At end of loop, before deploying to live:
  - Re-read the full modified prompt to check for accidental breakage
  - Check prompt size hasn't ballooned
  - Confirm em-dash count is still 0 (or whatever your rules dictate)
  - Confirm all critical sections (Role, Tool Usage, Rules, Flow, Examples) still exist
- Ask Jeaviit to review before pushing to live voice agent
- If Jeaviit approves, THEN patch the live LLM in one action

## Common Friction Patterns → Surgical Fix Recipes

| Friction | Surgical fix |
|----------|--------------|
| Agent stacks questions | Find the "one question at a time" rule. If it exists, MOVE it higher (primacy). If it doesn't, add once, short. |
| Model uses em dashes despite ban | Add ONE line in Personality: "Use commas and periods only. No dashes." Short. |
| Agent doesn't proactively share stock | Fix the Step 3 KB-sharing instruction to say "If the KB returns a hit, lead with stock status (in stock / not in stock) BEFORE any other detail." |
| Agent hallucinates when KB is thin | Strengthen the spec hedge rule to also apply to location/condition if KB returns blank for those fields. |
| Agent drops lead when caller ends call abruptly | Add to closing: "If caller says end call before info captured AND equipment was mentioned, say: 'Before I let you go, can I grab a name and email in case a team member needs to follow up?' One try, then end." |
| Closing feels robotic | Add 1-2 new variants to Step 10's closing question bank. |

## Size Budget

- Start: note starting prompt char count
- Per iteration: max +300 chars added, or net zero preferred
- Full loop: prompt should NOT grow more than 10-15% from starting size
