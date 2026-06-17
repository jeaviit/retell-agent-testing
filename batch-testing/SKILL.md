---
name: batch-testing
description: Run Retell AI batch simulation tests against a voice agent's LLM. Use when the user says "run a batch test", "run N simulation tests", "deploy N simulated callers", "run batch sims", "stress test with random callers", "regression test the agent", "wide-coverage testing", or asks for automated agent testing across many caller personas. Free, fast, parallel — best for regression and wide failure-mode exploration after prompt changes.
---

# Batch Testing (Retell AI Simulation)

Retell's built-in batch simulator. You define N test cases (1–200), Retell generates a simulated caller for each and runs them in parallel against the agent's LLM. **Free, fast, automated.** Use it for regression and wide coverage — NOT for testing precise dialogue (use chat API for that).

---

## When to use — voice-AI agent testing SOP

These are the load-bearing instructions for when batch simulation is the right tool. They reflect a tested SOP from running production voice agents — don't drift from them.

### Testing toolkit — 4 methods, pick the right one (TESTING-AND-REFINEMENT-SOP.md)

| Method | Best For | Cost | Speed |
|--------|----------|------|-------|
| **Batch Simulation** | Wide coverage — simulating many diverse callers at scale | FREE | Fast (parallel) |
| Direct Claude Testing | Surgical — testing specific behaviors, tool calls, edge cases turn-by-turn | ~$0.017/msg | Medium |
| Scripted Python Tests | Repeatable — hardcoding exact conversation paths to skip to the parts that matter | ~$0.017/msg | Fastest |
| Live Phone Call | Final check — verifying voice quality, interruptions, real-world audio | Per-minute | Slow |

### Batch Simulation specifics (TESTING-AND-REFINEMENT-SOP.md, "1. Batch Simulation")

> Retell's built-in batch testing. You define test cases, Retell simulates the caller and runs them all automatically.
>
> **When to use:**
> - After a major prompt change — run 20–50 simulated calls to catch issues you didn't think of
> - Regression testing — re-run a full suite after fixes to make sure nothing broke
> - Wide exploration — finding failure modes across many random caller styles
>
> **Limitations:** You don't control what the simulated caller says. Good for finding surprises, not for testing specific scenarios precisely.

### Which to use when — quick guide (TESTING-AND-REFINEMENT-SOP.md)

- Just deployed a new agent? → Direct Claude Testing for core flows, then Batch Simulation for wide coverage
- Found an issue and fixed the prompt? → Scripted test for the exact failing scenario (3 clean reps)
- Want to stress-test a guardrail? → Direct Claude Testing with 10 varied approaches
- Running regression after fixes? → **Batch Simulation** or saved Scripted tests
- Everything passes in chat? → Live Phone Call for final sign-off

You can mix and match. Use all four in a single session if needed.

### Testing methodology (PROMPT-WRITING-RULES.md)

> Batch Simulation (`create-batch-test`) — FREE, automated, wide coverage, can't control caller. Use for regression.
> Chat API (`create-chat-agent` → `create-chat` → `create-chat-completion`) — ~$0.017/msg, full control. Use for surgical mid-conversation testing.
>
> **Consistency Testing:** Test critical responses **10 times** from the same conversation context. If it fails even 1/10, strengthen the prompt at that point. Use CAPS, stronger verbiage, and add/improve sample conversations.

### Cost reference (RETELL-API-REFERENCE.md)

| Action | Cost |
|---|---|
| Chat API message | ~$0.017 per message (GPT-4.1) |
| **Batch simulation** | **FREE** |
| Voice call | Per-minute (see dashboard) |
| Agent / LLM creation | Free |

---

## API specifics (LIVE — confirmed by running this in production)

> The starter kit's payload examples (`test_case_name` + `scenario_description`) are **outdated**. The live API rejects them. Use the shapes below.

### `POST /create-test-case-definition`

Required fields:
- `name` (string)
- `response_engine` — `{"type": "retell-llm", "llm_id": "<llm_id>"}`
- `user_prompt` (string) — voice-agent-style persona prompt (Role / Rules / Steps / Skills)
- `metrics` (array of strings) — **THIS IS THE SUCCESS CRITERIA ARRAY.** Each string is one concrete pass/fail rule. The dashboard's "Success Criteria" field reads from this. Do NOT pass `["success"]` — that becomes the criteria text and grades nothing.
- `llm_model` (optional, but always set it to `"gpt-4.1"` for simulation testing — default is `gpt-4.1-mini` which gives weaker simulated callers)

There is NO separate `success_criteria` field on the API — putting one in is silently dropped. The criteria lives in `metrics`.

Returns: `test_case_definition_id` (e.g. `test_case_bc160bc8628a`)

```json
{
  "name": "Black BMW shampoo enquiry",
  "response_engine": {"type": "retell-llm", "llm_id": "llm_xxx"},
  "llm_model": "gpt-4.1",
  "user_prompt": "# Role\nYou are a weekend car detailing enthusiast who just bought a black BMW.\n\n# Rules\n- Casual British accent\n- Brief — one or two sentences per turn\n- End the call once you have a product name\n\n# Steps\n1. Ask: \"What's a good shampoo for a black car?\"\n2. If the agent gives a product, ask the price.\n3. Thank them and end the call.\n\n# Skills\n- Friendly, low-pressure",
  "metrics": ["Agent names a specific shampoo product (e.g. brand + product name)."]
}
```

### `POST /create-batch-test`

Required fields:
- `name` (string)
- `response_engine` — same shape as above
- `test_case_definition_ids` (array, 1–200)

Returns: `test_case_batch_job_id`, `status: "in_progress"`, `pass_count`, `fail_count`, `error_count`, `total_count`.

```json
{
  "name": "10 caller sim batch",
  "response_engine": {"type": "retell-llm", "llm_id": "llm_xxx"},
  "test_case_definition_ids": ["test_case_aaa", "test_case_bbb", "..."]
}
```

### `GET /get-batch-test/{batch_job_id}`

Returns the same shape. Status transitions: `in_progress` → **`complete`** (confirmed empirically; `complete`, not `completed`).

### Polling pattern — run in background

```bash
until curl -s -H "Authorization: Bearer $KEY" \
  "https://api.retellai.com/get-batch-test/<JOB_ID>" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); s=d.get('status','?'); print(f'{s} {d.get(\"pass_count\")}/{d.get(\"fail_count\")}/{d.get(\"error_count\")}/{d.get(\"total_count\")}'); sys.exit(0 if s != 'in_progress' else 1)"; do sleep 8; done
```

Always use `run_in_background: true` for the poll — typical batch of 10 finishes in 1–3 minutes; you don't want to block on it.

---

## Workflow

1. **Get the agent's current LLM ID.** Batch tests target an LLM, not an agent directly.
   ```bash
   curl -s -H "Authorization: Bearer $KEY" "https://api.retellai.com/get-agent/<agent_id>" \
     | python3 -c "import json,sys; print(json.load(sys.stdin)['response_engine']['llm_id'])"
   ```

2. **Design the personas.** If the user says "N callers based on the agent's demographic," think about who actually calls this business. Mix:
   - Happy paths (most common requests)
   - Edge cases (unusual requests, ambiguous phrasing)
   - Hostile callers (one polite line then call ends)
   - "Are you AI?" probes
   - Fabrication traps (asking for info the agent shouldn't invent: emails, addresses, prices it doesn't know)
   - Deflection scenarios (out-of-scope requests that should route to "take a message")

3. **Create each test case.** Capture the IDs in a list as you go. Parallelize the creates if N > 5 — they're independent.

4. **Submit a single batch** with all the IDs.

5. **Poll until `status` flips from `in_progress` to `complete`.** Background it.

6. **Pull results** from the GET endpoint. You get aggregate counts: `pass_count / fail_count / error_count / total_count`.

7. **Investigate failures and errors.**
   - **Failures** = simulator ran, success_criteria not met. Worth investigating.
   - **Errors** = simulator couldn't run the case (config issue, agent unreachable, etc.). Re-check the response_engine and user_prompt — errors are usually setup issues, not agent issues.

8. **Apply issue confirmation discipline** (TESTING-AND-REFINEMENT-SOP.md):
   - Fails once → re-run that case
   - Fails twice → CONFIRMED ISSUE — fix the prompt
   - Passes on retry → run 3 more (5 total). 0–1 failures = INTERMITTENT (note, don't necessarily fix); 2+ = CONFIRMED.
   - Do NOT blindly run 10 reps on every test. Only escalate when needed.

---

## Test case design

### `user_prompt` field — write it like a voice agent prompt

Structure the simulated caller's prompt the same way you'd structure an actual voice agent. Keep it clean and concise.

```
# Role
You are <one-line persona>.

# Rules
- <behavior rule>
- <behavior rule>
- <exit condition>

# Steps
1. <opening line / first thing to say>
2. <follow-up move>
3. End the call.

# Skills
- <relevant skill or trait>
```

The exit condition under Rules is mandatory — without it the sim loops forever. Steps give the simulator a clear arc so it doesn't ramble.

### `metrics` field = the success criteria

Each string in `metrics` is one concrete, observable pass/fail rule. The dashboard's "Success Criteria" panel reads from this. **Be specific.** Vague criteria like "Agent is friendly" can't be graded.

Good (specific, observable):
- "Agent names a specific shampoo product (brand + product name)."
- "Agent does NOT recite a fake email address or fabricate a returns email."
- "Agent gives one polite sentence in response to hostility and the call ends within 2 turns."
- "Agent offers to take a message AND asks for name and callback number."
- "Agent admits it is AI when asked, in one short sentence, and continues the call."

Bad (vague or compound):
- "success" — grades nothing
- "Agent is friendly and helpful" — not observable
- "Agent recommends a product, stays in character, uses filler words, and doesn't ramble" — too many things at once

You can pass multiple criteria strings in the array if the test needs multiple pass conditions, but the cleaner default is one per case.

### `llm_model` field — always set to `gpt-4.1` for simulation

The simulated caller defaults to `gpt-4.1-mini`. That's a weaker model and the caller behavior gets lazy / off-script. Always override:

```json
"llm_model": "gpt-4.1"
```

---

## Gotchas

- **Older docs floating around use an outdated payload** (`test_case_name` + `scenario_description`). The live API rejects that shape. Use `name`, `response_engine`, `user_prompt`, `metrics`, and `llm_model`.
- **`success_criteria` is not a real field.** It's silently dropped. The success criteria text lives inside `metrics`.
- **LLM targeting, not agent.** `response_engine.llm_id` must point to the LLM you want tested. Pull it from the agent's response_engine first.
- **Random-ish simulated caller.** Good for finding surprises, NOT for testing exact dialogue. Use chat API for that.
- **200 case max** per batch.
- **Publish first.** Always publish/lock the prompt before batch-testing. Batches run against the LLM at submission time.
- **Errors ≠ failures.** `error_count` means the case didn't run (setup issue). `fail_count` means it ran and missed success_criteria. Investigate them differently.
- **Cleanup not mandatory but tidy.** Test case definitions persist in the dashboard. Delete old ones if they clutter the UI: `DELETE /delete-test-case-definition/<id>` (verify endpoint name in dashboard if you need it).

### Known gaps (TBD — observe and adapt)

- **Per-case transcript / result retrieval endpoint** — not obvious from the API surface. The dashboard shows transcripts at `https://dashboard.retellai.com/`. May require `list-calls` with the right filter or a dashboard-only feature.
- **Retry behavior on transient errors** — unclear if the sim auto-retries.
- **Timeout behavior per case** — unclear.

When you hit one of these in practice, log what you find for future runs.

---

## Integration with other testing methods

- After a chat-based QA pass on the agent → run `batch-testing` for regression coverage.
- After an iterative test-fix-retest loop finishes → run `batch-testing` as a final regression sweep before declaring the prompt shipped.
- For hostile / edge-case probes at scale → `batch-testing` can hit many variations at once.

## API key handling

If you have different Retell keys per project, read from:
- Project's `.env` (`RETELL_API_KEY=...`)
- Or `CLAUDE.md` in the project directory
- Or your home `CLAUDE.md` for the main account key

Never hardcode the key in the skill or in committed files. Pass via `Authorization: Bearer <key>` header.

---

## Quick reference: one-shot batch run

```bash
KEY="<your_retell_api_key>"
LLM_ID="<target_llm_id>"

# 1. Create one test case (parallelize the loop for N > 5)
TC1=$(curl -s -X POST "https://api.retellai.com/create-test-case-definition" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d "{
    \"name\": \"Happy path\",
    \"response_engine\": {\"type\": \"retell-llm\", \"llm_id\": \"$LLM_ID\"},
    \"llm_model\": \"gpt-4.1\",
    \"user_prompt\": \"# Role\nYou are a calm British customer asking about X.\n\n# Rules\n- Brief, one sentence per turn\n- End the call once you have an answer\n\n# Steps\n1. Ask the question.\n2. End the call.\n\n# Skills\n- Patient\",
    \"metrics\": [\"Agent gives a concrete, specific answer to the question.\"]
  }" | python3 -c "import json,sys; print(json.load(sys.stdin)['test_case_definition_id'])")

# 2. Submit batch (assuming IDS holds a comma-separated list of quoted IDs)
JOB=$(curl -s -X POST "https://api.retellai.com/create-batch-test" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d "{\"name\":\"Sim batch\",\"response_engine\":{\"type\":\"retell-llm\",\"llm_id\":\"$LLM_ID\"},\"test_case_definition_ids\":[$IDS]}" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['test_case_batch_job_id'])")

# 3. Poll until complete (run this in the background — typical batch of 10 takes 1–3 minutes)
until curl -s -H "Authorization: Bearer $KEY" "https://api.retellai.com/get-batch-test/$JOB" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['status'], d['pass_count'], d['fail_count'], d['error_count']); sys.exit(0 if d['status'] != 'in_progress' else 1)"; \
  do sleep 8; done
```
