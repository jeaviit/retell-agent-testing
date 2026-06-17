# Retell Agent Testing

A complete testing and QA toolkit for Retell AI voice agents — from chat-based conversation tests through batch simulation and iterative prompt refinement.

## Components

### `test-retell-agent/` — Conversational QA
Test a deployed agent message-by-message in an isolated chat copy.
- Creates a disposable chat copy (never tests against the live agent)
- Runs real back-and-forth message sequences
- Compiles a findings report per scenario
- Cleans up after itself

### `retell-qa-loop/` — Iterative Refinement Loop
Runs test → find friction → fix prompt → retest loops automatically.
- Identifies root causes with file+line pointers
- Applies surgical prompt fixes (no broad rewrites)
- Retests after every fix to confirm resolution
- Catches regressions in previously passing scenarios

### `batch-testing/` — Parallel Simulation
Runs parallel simulated callers across many different personas simultaneously.
- Best for: regression testing after prompt changes, wide failure-mode exploration
- Covers edge cases a manual tester would never think to try

### `scripts/retell_api.py` — API Wrapper
Python wrapper for the Retell AI REST API.
- Create, configure, and publish agents
- Create chat agents for testing
- Run chat completions
- Delete test artifacts

## Testing Philosophy

- **Never test against a live agent.** Always use a chat copy.
- **Exit criteria matter.** Don't stop when it works once. Test every scenario.
- **Fix surgically.** One issue at a time. Retest after every change.
- **Regressions are real.** A fix in one place breaks another — always retest all scenarios.

## Setup

```bash
pip install requests python-dotenv
```

Required in `.env`:
```
RETELL_API_KEY=your_retell_api_key
```

---

Built by [Jeaviit Bhaat](https://linkedin.com/in/jeaviit-bhaat) — Founder, GrowthOS
