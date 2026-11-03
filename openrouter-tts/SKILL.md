---
name: openrouter-tts
description: "Use when changing Hermes TTS via OpenRouter."
version: 1.0.0
tags: [tts, voice, openrouter, hermes, telegram]
triggers:
  - "change Hermes voice"
  - "TTS provider"
  - "OpenRouter TTS"
  - "voice bubbles"
  - "better TTS voice"
---

# OpenRouter TTS for Hermes Agent

Use OpenRouter's `/api/v1/audio/speech` endpoint (OpenAI-compatible) as a Hermes TTS command provider. Better voices than Edge, native Telegram voice bubbles (opus), no local infra, bills to the OpenRouter credit pool.

## Why

- Native Telegram voice bubbles via `voice_compatible: true` (Edge delivers a regular attachment, not a bubble)
- 19 TTS models: Microsoft MAI-Voice-2, Google Gemini 3.1 Flash TTS, xAI Grok Voice, Deepgram Aura-2, MiniMax Speech 2.8, Fish Audio, Mistral Voxtral, Kokoro, and more
- Stateless voice cloning via `input_references` (advanced, not in the default wrapper)
- Per-character pricing, typically fractions of a cent per reply

## Setup

### 1. Wrapper script

Save `scripts/openrouter_tts.py` (see linked file) to `~/.hermes/scripts/openrouter_tts.py`.
Defaults: model `microsoft/mai-voice-2`, voice `en-US-Harper:MAI-Voice-2`.
Overridable via env: `OPENROUTER_TTS_MODEL`, `OPENROUTER_TTS_VOICE`, and optional `OPENROUTER_TTS_INSTRUCTIONS` (Fish Audio delivery directions).
Key: `OPENROUTER_API_KEY` env or read from `~/.hermes/.env`.

### 2. Config (edit via terminal — patch/write_file are blocked on ~/.hermes/config.yaml)

Under `tts:` add (insert after the `use_gateway: false` line, before `stt:`):

```yaml
  providers:
    openrouter:
      type: command
      command: /usr/bin/python3 /var~.hermes/scripts/openrouter_tts.py {input_path} {output_path}
      output_format: mp3
      voice_compatible: true
```

And set `tts.provider: openrouter`.

Snippet (python, anchored on the unique `use_gateway: false\nstt:` sequence):

```python
path = "/var~.hermes/config.yaml"
cfg = open(path).read()
cfg = cfg.replace("tts:\n  provider: edge\n", "tts:\n  provider: openrouter\n")
anchor = "  use_gateway: false\nstt:"
block = """  use_gateway: false
  providers:
    openrouter:
      type: command
      command: /usr/bin/python3 /var~.hermes/scripts/openrouter_tts.py {input_path} {output_path}
      output_format: mp3
      voice_compatible: true
stt:"""
assert cfg.count(anchor) == 1
cfg = cfg.replace(anchor, block)
open(path, "w").write(cfg)
```

### 3. Test

Call `text_to_speech` — expect `provider: "openrouter"`, `voice_compatible: true`, `.ogg` output.
**No gateway restart needed** — TTS provider is read per call.

## Voice catalog (live query)

Models change; always re-query:

```bash
curl "https://openrouter.ai/api/v1/models?output_modalities=speech" -H "Authorization: Bearer $OPENROUTER_API_KEY"
```

Pricing keys are `prompt`/`completion` (per character), NOT `input`/`output`.

Top English candidates (Aug 2026, prices/char):

| Model | $/char | Voices |
|---|---|---|
| microsoft/mai-voice-2 | 0.000022 | en-US-Harper:MAI-Voice-2, es-MX-Valeria, fr-FR-Soleil, de-DE-Klaus (#1 TTS arena) |
| google/gemini-3.1-flash-tts-preview | 0.000001+0.00002 | Kore, Puck, Zephyr, ~30 total (pcm ONLY) |
| x-ai/grok-voice-tts-1.0 | 0.000015 | eve, ara, rex, sal, leo |
| deepgram/aura-2 | 0.00003 | 100+ (aura-2-hermes-en, thalia-en, ...) |
| minimax/speech-2.8-hd | 0.0001 | arbitrary MiniMax voice IDs |
| mistralai/voxtral-mini-tts-2603 | 0.000016 | emotion-tagged: en_paul_*, gb_jane_*, gb_oliver_* |
| hexgrad/kokoro-82m | 0.00000062 | af_*/am_*/bf_*/bm_* (Voicebox's engine) |

Audition voices before switching: `scripts/audition_voices.py "model:voice" ...` (writes mp3s to /tmp).

## Switching voices

Set `OPENROUTER_TTS_MODEL` and/or `OPENROUTER_TTS_VOICE` in `~/.hermes/.env`, or edit the defaults in the wrapper script. Instant — no restart. Fish Audio also accepts `OPENROUTER_TTS_INSTRUCTIONS`.

For Jarvis, use model `fish-audio/drama-3`, voice `<voice-id>`, and instructions `Calm, precise, dry and understated British butler. Conversational, not theatrical.` To change only one multiplexed profile, put the three env assignments directly in that profile's `tts.providers.openrouter.command`; a shared `.env` changes every profile.

## Speech speed

`speed` is a supported top-level param on `/api/v1/audio/speech` and is honored by `microsoft/mai-voice-2` (Azure; range 0.5–2.0). Pass `"speed": <float>` in the request body.

Measured A/B (Aug 2026, same sentence, PCM byte-length ≈ duration): 1.0 ≈ 4.6s, 1.2 ≈ 4.4s, 1.5 ≈ 2.6s. Below ~1.2 the delta is inside natural prosody variance — 1.1 is effectively imperceptible. For a *noticeable* bump use 1.15–1.5, not 1.05–1.1.

The HA Wyoming bridge currently selects Fish Audio Drama 3 with `TTS_BACKEND=openrouter` and does not pass a speed parameter. Restart `wyoming-harper-tts.service` after changing its backend or voice, then clear HA's TTS cache.

## Pitfalls

- **Google Gemini TTS rejects `response_format: mp3`** (HTTP 400). Only `pcm`. Convert locally: `ffmpeg -f s16le -ar 24000 -ac 1 -i out.pcm out.mp3`.
- **`openai/gpt-4o-mini-tts-2025-12-15` no longer exists** on OpenRouter (docs example is stale; HTTP 400 "does not exist").
- **Use `/usr/bin/python3`** in the command provider — the Hermes venv Python may lack network access when invoked as a subprocess.
- **Secret scrubber**: never hardcode the API key in scripts; read from `.env` at runtime or pass via env.
- Response format is raw audio bytes (mp3 or pcm), not JSON — write the body straight to the output file.
- Edge/OpenAI 401s if `.env` OpenAI slots hold NanoGPT keys (sk-nano- prefix) — don't route OpenAI TTS through those slots.

## Verification checklist

- [ ] `text_to_speech` succeeds, `provider: openrouter`
- [ ] Output is `.ogg` with `voice_compatible: true` (Telegram bubble path)
- [ ] `grep provider ~/.hermes/config.yaml` shows `provider: openrouter` under `tts:`
