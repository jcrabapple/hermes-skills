#!/usr/bin/env python3
"""Audition OpenRouter TTS voices. Usage:

    python3 audition_voices.py "microsoft/mai-voice-2:en-US-Harper:MAI-Voice-2" \
        "x-ai/grok-voice-tts-1.0:eve" ...

Each arg is model:voice. Writes mp3s to /tmp/or_tts_samples/.
Note: Google Gemini TTS only accepts response_format=pcm — pass :pcm suffix to
fetch pcm and convert with ffmpeg (assumes 24kHz mono s16le).
"""
import json, os, subprocess, sys, urllib.request, urllib.error

TEXT = "Hi, I'm your new Hermes voice. This is a sample so you can hear how I sound. Does this one work for you?"
OUT = "/tmp/or_tts_samples"
os.makedirs(OUT, exist_ok=True)


def get_key():
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key.strip()
    with open(os.path.expanduser("~/.hermes/.env")) as f:
        for line in f:
            if line.startswith("OPENROUTER_API_KEY="):
                return line.split("=", 1)[1].strip()


def fetch(model, voice, fmt):
    payload = json.dumps({"model": model, "input": TEXT, "voice": voice,
                          "response_format": fmt}).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/audio/speech",
        data=payload,
        headers={"Authorization": f"Bearer {get_key()}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    for arg in sys.argv[1:]:
        model, _, voice = arg.partition(":")
        pcm = voice.endswith(":pcm")
        if pcm:
            voice = voice[:-4]
        fmt = "pcm" if pcm else "mp3"
        label = f"{model.split('/')[-1]}_{voice.split(':')[0]}"
        try:
            body = fetch(model, voice, fmt)
            if pcm:
                raw = f"{OUT}/{label}.pcm"
                mp3 = f"{OUT}/{label}.mp3"
                open(raw, "wb").write(body)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le",
                                "-ar", "24000", "-ac", "1", "-i", raw, mp3], check=True)
                print(f"OK  {label} ({len(body)} pcm bytes -> mp3)")
            else:
                path = f"{OUT}/{label}.mp3"
                open(path, "wb").write(body)
                print(f"OK  {label} ({len(body)} bytes)")
        except urllib.error.HTTPError as e:
            print(f"ERR {label} HTTP {e.code}: {e.read()[:150]}")
        except Exception as e:
            print(f"ERR {label} {e}")


if __name__ == "__main__":
    main()
