#!/usr/bin/env python3
"""Probe OpenRouter with a model string (incl. @preset/... aliases).

Usage: python3 probe_openrouter_model.py '<model-string>' [max_tokens]

Verifies the model/preset resolves server-side and returns a completion.
Reads OPENROUTER_API_KEY from ~/.hermes/.env by line-prefix match (the
secret scrubber mangles env names written literally in scripts).
Prints the resolved model name and the reply; exits non-zero on failure.

Write this to a file and run it rather than inlining in terminal: complex
inline probes can be blocked. See hermes-config-editing SKILL.md.
"""
import json
import os
import sys
import urllib.error
import urllib.request


def get_key():
    env_path = os.path.expanduser("~/.hermes/.env")
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("OPENROUTER_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENROUTER_API_KEY not found in ~/.hermes/.env")


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: probe_openrouter_model.py '<model>' [max_tokens]")
    model = sys.argv[1]
    max_tokens = int(sys.argv[2]) if len(sys.argv) > 2 else 32
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Reply with exactly: pong"}],
        "max_tokens": max_tokens,
    }).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {get_key()}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode()[:500]}")
        sys.exit(1)
    choice = data.get("choices", [{}])[0]
    msg = choice.get("message", {})
    print("model:", data.get("model"))
    reply = (msg.get("content") or "").strip()
    print("reply:", reply)
    if not reply:
        print("WARNING: empty content (reasoning model consumed budget?); finish:",
              choice.get("finish_reason"))
        sys.exit(1)


if __name__ == "__main__":
    main()
