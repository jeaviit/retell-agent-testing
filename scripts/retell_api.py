"""
Retell AI API helper — shared by every deploy/test script in this skill.

No external dependencies (stdlib urllib only). Reads the API key from the
project .env (RETELL_API_KEY=...). Never hardcode the key in a script.

Usage:
    from retell_api import api_call
    llm = api_call("POST", "create-retell-llm", {
        "model": "gpt-4.1",
        "general_prompt": "<PROMPT>",
        "general_tools": [],
        "begin_message": "Hi, how can I help?",
    })
    print(llm["llm_id"])

Convenience wrappers (create_llm, create_agent, publish_agent, create_chat_agent,
send_chat, list_chat_agents, delete_chat_agent, delete_agent) sit on top of api_call.
"""

import json
import os
import urllib.request
import urllib.error

BASE_URL = "https://api.retellai.com"


def _load_api_key():
    # 1. Environment variable wins.
    key = os.environ.get("RETELL_API_KEY")
    if key:
        return key.strip()
    # 2. Walk up from CWD looking for a .env with RETELL_API_KEY.
    here = os.path.abspath(os.getcwd())
    while True:
        env_path = os.path.join(here, ".env")
        if os.path.isfile(env_path):
            with open(env_path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line.startswith("RETELL_API_KEY"):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
        parent = os.path.dirname(here)
        if parent == here:
            break
        here = parent
    raise RuntimeError(
        "RETELL_API_KEY not found. Set it as an env var or add it to the project .env."
    )


API_KEY = _load_api_key()


def api_call(method, endpoint, data=None):
    """Make a Retell API call. Returns parsed JSON (or {} for empty bodies)."""
    url = f"{BASE_URL}/{endpoint.lstrip('/')}"
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", f"Bearer {API_KEY}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        print(f"API Error {e.code} on {method} {endpoint}: {e.read().decode()}")
        raise


# ---- Convenience wrappers -------------------------------------------------

def create_llm(general_prompt, general_tools=None, begin_message="Hi, thanks for calling. How can I help you?", model="gpt-4.1"):
    return api_call("POST", "create-retell-llm", {
        "model": model,
        "general_prompt": general_prompt,
        "general_tools": general_tools or [],
        "begin_message": begin_message,
    })


def create_agent(agent_name, llm_id, **overrides):
    """Create a voice agent with the kit's default settings. Override any field via kwargs."""
    payload = {
        "agent_name": agent_name,
        "response_engine": {"type": "retell-llm", "llm_id": llm_id},
        "voice_id": "minimax-Nia",
        "voice_speed": 1.2,
        "enable_backchannel": True,
        "backchannel_frequency": 0.8,
        "backchannel_words": ["mm-hmm", "uh-huh"],
        "interruption_sensitivity": 0.8,
        "responsiveness": 1.0,
        "end_call_after_silence_ms": 60000,
        "normalize_for_speech": True,
        "denoising_mode": "noise-and-background-speech-cancellation",
        "ambient_sound": "call-center",
        "ambient_sound_volume": 0.83,
    }
    payload.update(overrides)
    return api_call("POST", "create-agent", payload)


def publish_agent(agent_id, version_description="Initial Build"):
    return api_call("POST", f"publish-agent/{agent_id}", {"version_description": version_description})


def create_chat_agent(llm_id):
    return api_call("POST", "create-chat-agent", {"response_engine": {"type": "retell-llm", "llm_id": llm_id}})


def create_chat(chat_agent_id):
    return api_call("POST", "create-chat", {"agent_id": chat_agent_id})


def send_chat(chat_agent_id, chat_id, content):
    return api_call("POST", "create-chat-completion", {
        "agent_id": chat_agent_id,
        "chat_id": chat_id,
        "content": content,
    })


def list_chat_agents():
    return api_call("GET", "list-chat-agents")


def delete_chat_agent(agent_id):
    return api_call("DELETE", f"delete-chat-agent/{agent_id}")


def delete_agent(agent_id):
    return api_call("DELETE", f"delete-agent/{agent_id}")


if __name__ == "__main__":
    # Smoke test: confirm the key loads and the account is reachable.
    print("Key loaded. Listing voice agents...")
    print(json.dumps(api_call("GET", "list-agents"), indent=2)[:500])
