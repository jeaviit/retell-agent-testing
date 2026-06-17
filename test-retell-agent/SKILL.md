---
name: test-retell-agent
description: Test a Retell AI voice agent conversationally by spinning up an isolated chat copy, running real back-and-forth tests message-by-message, and compiling findings. Use when Jeaviit wants to test, validate, or QA an existing Retell agent's prompt behavior before/after changes. Trigger phrases include "test the agent," "run a chat test," "let's QA this agent," or whenever validating prompt updates.
---

# Test Retell Agent (Chat-Based QA)

A safe, repeatable way to test any Retell voice agent without touching production. Spin up an isolated chat copy of the agent's LLM, talk to it message-by-message like a real caller would, then compile a structured findings report.

## CRITICAL SAFETY RULES (learned the hard way)

1. **NEVER point a chat agent at the live voice agent's LLM.** Creating a chat agent that shares the same `llm_id` as the live voice agent has, in prior incidents, coincided with the live LLM being deleted. Always create a SEPARATE LLM for chat testing.
2. **NEVER PATCH the live LLM during testing.** Test only against the isolated chat copy.
3. **Always cleanup** chat agents after the session (per Retell testing SOP in MEMORY.md).

## When to Use

- Jeaviit says "test the agent," "run chat tests," "let's QA this," "see how the agent behaves"
- After any prompt/flow change to validate behavior
- Before showing a client a build
- To investigate bugs reported from real call transcripts

## What You Need

- Retell API key (ask the user for theirs — never hardcode. Typically stored in their project's `.env` as `RETELL_API_KEY`)
- The live voice agent's `agent_id` and its `llm_id`
- Optional: real call transcripts to identify what scenarios to test

## The Workflow

### Step 1 — Pull the live LLM config

```bash
curl -s -H "Authorization: Bearer KEY" \
  "https://api.retellai.com/get-retell-llm/<LIVE_LLM_ID>" > /tmp/live_llm.json
```

Capture: `general_prompt`, `begin_message`, `model`, `model_high_priority`, `knowledge_base_ids`, `kb_config`. Do NOT capture tools (chat agents don't need them and including them adds risk).

### Step 2 — Create a SEPARATE isolated chat LLM

Create a brand new LLM with the same prompt + KB but no tools. This is the critical isolation step.

```python
payload = {
    "model": "gpt-4.1",
    "model_high_priority": True,
    "general_prompt": <copied_prompt>,
    "begin_message": <copied_begin>,
    "knowledge_base_ids": <copied_kb_ids>,
    "kb_config": <copied_kb_config>,
    "start_speaker": "agent",
}
# POST /create-retell-llm → returns chat_llm_id
```

### Step 3 — Create a chat agent pointing at the isolated LLM

```python
payload = {
    "response_engine": {"type": "retell-llm", "llm_id": <chat_llm_id>},
    "agent_name": "<ProjectName> TEST CHAT (isolated)"
}
# POST /create-chat-agent → returns chat_agent_id
```

### Step 4 — Send messages with individual tool calls (no helper scripts)

Do NOT write a Python helper that sends multiple messages in a loop. Do NOT write a shell script that chains messages. Each message to the agent must be a **separate tool call** so you can read the response before deciding what to send next.

The right tool call is just a single curl:

```bash
curl -s -X POST "https://api.retellai.com/create-chat-completion" \
  -H "Authorization: Bearer <KEY>" \
  -H "Content-Type: application/json" \
  -d '{"agent_id":"<CHAT_AGENT_ID>","chat_id":"<CHAT_ID>","content":"Hi"}'
```

One curl per user message. Read the JSON response, parse the agent's reply, then make a NEW tool call with the next message. If you write a Python script that loops through a list of pre-written messages, you've already broken the skill.

**Save the chat_id to a file** (e.g., `/tmp/cid.txt`) so each tool call can read it. That's the only "helper" you need.

To start a chat:

```bash
curl -s -X POST "https://api.retellai.com/create-chat" \
  -H "Authorization: Bearer <KEY>" \
  -H "Content-Type: application/json" \
  -d '{"agent_id":"<CHAT_AGENT_ID>","retell_llm_dynamic_variables":{...}}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['chat_id'])" > /tmp/cid.txt
```

Then every subsequent message is its own tool call that reads `/tmp/cid.txt` and sends ONE line to the agent.

### Step 5 — Run the test conversationally

This is the heart of the workflow. **NOT a batch script. Not multiple `send()` calls chained in one script. Not pre-planned dialogue.**

Send ONE message. Wait. Read the agent's ACTUAL response. Think about what a real caller would say NEXT given what the agent just said. Send ONE more message. Repeat.

#### THE ANTI-PATTERN (do not do this)

```python
# ❌ WRONG — this is scripting, not testing
send("Hi")
send("Book a haircut")
send("Just me")
send("Regular haircut")
send("Kevin Park")   # <-- you don't know if the agent asked for a name yet
send("Yeah my cell") # <-- you don't know what the agent just said
```

This is what causes the loops and broken tests: the script sends the next message regardless of what the agent said. If the agent asked "what service?" and your next line is "Kevin Park," the agent will try to book a service called "Kevin Park" and the test is invalid from that point on. Every subsequent `send()` makes it worse.

#### THE CORRECT PATTERN

One tool call per message. You see the agent's response. You decide the next human message based on THAT response. Then one more tool call. Exactly how you'd text someone.

```
[Tool call 1] → send "Hi"
[Response]    → AGENT: "Have you been in before?"
[Think]       → Real caller would say "no" here
[Tool call 2] → send "No first time"
[Response]    → AGENT: "Just for you today?"
[Think]       → Yes, just me
[Tool call 3] → send "Just me"
... continue one at a time
```

Never write a script that calls `send()` more than once in a row. If you catch yourself writing `send("A"); send("B"); send("C")` — stop. That's a script, not a test. Break it up into separate tool calls where you read the response between each.

#### Why this matters

The whole point of chat testing is to catch when the agent reacts badly to what a real caller would actually say. Pre-scripted dialogue can't do that because real callers react to what the agent says, and the agent says different things in different states. If you're not reading the response, you're not testing — you're hitting an API.

#### How to actually do it

1. Pick a flow to validate (e.g., "reschedule a group appointment," "new customer booking," "angry complaint")
2. Pick a realistic persona
3. Start a fresh chat session
4. Send ONE message. See the response.
5. Based on the actual response, decide what a real caller would say next. Send that.
6. Annotate issues as you notice them: "⚠️ agent asked for name before I gave a time"
7. Continue turn-by-turn until the flow resolves or breaks
8. NEVER preload the next message before reading the agent's reply

### Step 6 — Compile findings report

After the test ends, write a structured report. This is what makes the workflow valuable.

**Report structure:**

```
TEST N COMPLETE — Flow Name (e.g., New Customer Equipment Inquiry)

Score: X/10

What worked ✅
- [bullet list of behaviors that matched the spec]

Bugs found 🐛
1. [Bug title]
   - What happened
   - Why it matters
   - Root cause (if known — e.g., "top-of-prompt rule conflicts with Step 2")

To fix before next test
- [Concrete prompt change recommendation]
```

If running multiple tests across multiple flows, compile a summary at the end: total bugs, severity, and which can be fixed in one prompt update vs. which need separate work.

### Step 7 — Cleanup (MANDATORY)

Per Jeaviit's MEMORY.md cleanup rule for chat testing:

```bash
# List all chat agents
curl -s -H "Authorization: Bearer KEY" \
  "https://api.retellai.com/list-chat-agents"

# Delete each one
curl -s -X DELETE -H "Authorization: Bearer KEY" \
  "https://api.retellai.com/delete-chat-agent/<id>"

# Verify empty
curl -s -H "Authorization: Bearer KEY" \
  "https://api.retellai.com/list-chat-agents"  # should return []
```

Also delete the isolated test LLM you created if it's no longer needed:

```bash
curl -s -X DELETE -H "Authorization: Bearer KEY" \
  "https://api.retellai.com/delete-retell-llm/<chat_llm_id>"
```

## Patterns to Test For

When designing test scenarios, deliberately probe these common failure modes:

- **Redundant questions** — agent asks the same thing twice (e.g., rig down already established)
- **Question stacking** — agent asks 2+ questions in one turn
- **KB hallucination** — agent makes up specs not in the KB. Test by asking detailed specs the KB doesn't have.
- **Spec hedge fires** — when KB doesn't have an answer, does the agent say "I don't have those exact specs" instead of making something up?
- **Pricing deflection** — agent should never quote prices
- **Filler word leakage** — "mhmm", "uh-huh", "um" if banned
- **Wrong tool path** — new customer vs VIP routing, transfer vs no transfer
- **False end-of-call** — "I think I lost you for a second" misfiring at start
- **Closing flow** — does it always say "anything else?" before ending?
- **Off-topic handling** — does it engage briefly then redirect?

## Tips

- **Test like the toughest real caller you've seen.** If you have actual transcripts (especially client complaints), mirror them. James's calls are gold for OTWG testing.
- **Use realistic typos and partial sentences.** "no its not" not "No, it is not." That's how real callers talk.
- **Push back on the agent.** If it does something wrong, say what a real caller would say ("I already told you," "are you trying to get me off the phone?"). See if the agent recovers.
- **One test per flow per session.** Keeps reports clean.
- **Always test the bugs you just "fixed."** Don't trust prompt updates blindly.

## What This Is NOT

- ❌ **Not a Python script that sends multiple messages in sequence.** If your code does `send("A"); send("B"); send("C")` with no reads in between, you are not testing — you are scripting dialogue. Every `send()` must be its own tool call with the agent's previous response read and digested first.
- ❌ Not Retell's batch test feature (use that separately for regression at scale)
- ❌ Not a way to "automate testing" — the value IS the back-and-forth observation
- ❌ Not for testing transfers/Zoho integration (chat doesn't fire those tools — use real test calls for that)

## Red flags (stop if you catch yourself doing these)

- Writing a `for` loop over a list of pre-planned user messages
- Calling `send()` more than once inside a single script execution
- Planning all the user turns before starting the test
- Writing `subprocess.run` or `curl_json` that fires multiple chat-completion calls back to back

Any of these = you stopped testing and started scripting. Delete the script. Go back to one tool call per message.

## After the Test

- Show Jeaviit the findings report
- Ask whether to fix bugs and re-test, or run additional flows first
- If fixes are needed: update the LIVE LLM (PATCH `/update-retell-llm/<live_llm_id>`), then optionally also patch the test LLM and re-run
- After fixes deploy: run cleanup (Step 7)
