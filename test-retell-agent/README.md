# test-retell-agent

A safe, repeatable way to test any deployed Retell voice agent without touching production. Spins up an isolated chat copy of the agent's LLM, lets you talk to it message-by-message like a real caller, then compiles a structured findings report.

## When this skill runs

- After a prompt or flow change, to validate the behavior actually shifted
- Before showing a client a build
- To investigate a bug reported in real call transcripts
- Whenever you'd otherwise place a real WebRTC test call but want a faster, free, repeatable lap

## How it stays safe

1. **Isolated chat LLM** — the skill creates a SEPARATE LLM for testing. The chat agent never points at the live voice agent's `llm_id`. Past incidents have shown that sharing `llm_id` between a chat clone and the live agent can coincide with the live LLM being deleted.
2. **No live patches during testing** — fixes go into the test LLM first, validated, then promoted to live.
3. **Mandatory cleanup** — chat agents pollute the dashboard if left behind. The skill ends every session by listing and deleting every chat agent it created (and the test LLM if no longer needed).

## How to invoke

Talk naturally:
- "Test the agent"
- "Run a chat test on agent_xxx"
- "Let's QA this build before I ship it"

## Inputs you'll typically provide

- Retell API key (from the user's `.env` or asked at runtime — never hardcoded)
- The live voice agent's `agent_id` and its `llm_id`
- Optional: real call transcripts to mirror as test scenarios

## The non-negotiable testing rule

**One tool call per message.** No Python loops. No pre-scripted dialogue. You send "Hi", read what the agent actually says, decide what a real caller would say next, send that, and so on. If you're sending messages without reading the response between each, you're hitting an API — you're not testing.

## Output

A findings report per flow:
- Score, what worked, bugs found (with root cause), concrete fixes to try before the next test
- Cross-flow summary if multiple flows were tested

For the full workflow (Steps 1-7), the safety rules history, and the patterns to deliberately probe for, see `SKILL.md`.
