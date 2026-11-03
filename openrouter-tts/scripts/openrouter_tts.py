#!/usr/bin/env python3
"""Hermes command TTS provider -> OpenRouter /audio/speech.

Reads text from {input_path}, writes audio to {output_path}.
Model/voice/instructions overridable via env: OPENROUTER_TTS_MODEL,
OPENROUTER_TTS_VOICE, OPENROUTER_TTS_INSTRUCTIONS.
API key: OPENROUTER_API_KEY env, else read from ~/.hermes/.env.
"""
import json, os, sys, urllib.request, urllib.error

OPENROUTER_URL = "https://openrouter.ai/api/v1/audio/speech"
DEFAULT_MODEL = "microsoft/mai-voice-2"
DEFAULT_VOICE = "en-US-Harper:MAI-Voice-2"
ENV_PATH = os.path.expanduser("~/.hermes/.env")


def get_key():
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key.strip()
    try:
        with open(ENV_PATH) as f:
            for line in f:
                if line.startswith("OPENROUTER_API_KEY="):
                    return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return None


def main():
    if len(sys.argv) < 3:
        print("Usage: openrouter_tts.py <input_path> <output_path>", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1]) as f:
        text = f.read().strip()
    if not text:
        print("No text provided", file=sys.stderr)
        sys.exit(1)

    key = get_key()
    if not key:
        print("OpenRouter TTS: no API key (OPENROUTER_API_KEY)", file=sys.stderr)
        sys.exit(1)

    payload = {
        "model": os.environ.get("OPENROUTER_TTS_MODEL", DEFAULT_MODEL),
        "input": text,
        "voice": os.environ.get("OPENROUTER_TTS_VOICE", DEFAULT_VOICE),
        "response_format": "mp3",
    }
    instructions = os.environ.get("OPENROUTER_TTS_INSTRUCTIONS")
    if instructions:
        payload["instructions"] = instructions

    req = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            audio = resp.read()
    except urllib.error.HTTPError as e:
        print(f"OpenRouter TTS failed: HTTP {e.code}: {e.read()[:200]}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"OpenRouter TTS failed: {e}", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[2], "wb") as f:
        f.write(audio)


if __name__ == "__main__":
    main()
