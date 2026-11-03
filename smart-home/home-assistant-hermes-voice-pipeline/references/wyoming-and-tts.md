# Wyoming protocol and TTS (Jarvis via Fish Audio)

Bridge: `~/.hermes/scripts/wyoming-harper-tts.py`, `wyoming-harper-tts.service`, port 10250. (It's still named "harper" and advertises `en-GB-Ollie` for HA compatibility; the active voice is Fish Audio Jarvis.)

## Wyoming protocol lessons

1. The wire format is JSON Lines followed by binary data (NOT a 4-byte length prefix): `json\n` + data_bytes + payload_bytes.
2. In `info`, `TtsProgram` needs `voices` (not `models`), and `TtsVoice` needs `languages`.
3. HA sends the short voice name; the bridge maps it to the real voice ID (`VOICE_MAP`).
4. Always `await writer.drain()`, or the data stays buffered.
5. Leave missing services out of `info` entirely; don't set them to `false`.

## Fish Audio Drama 3 (active)

- OpenRouter `/api/v1/audio/speech`, model `fish-audio/drama-3`, public Jarvis voice ID `<voice-id>`.
- Delivery instructions: `Calm, precise, dry and understated British butler. Conversational, not theatrical.`
- `Environment=TTS_BACKEND=openrouter` in the systemd unit selects Fish. Removing that line and restarting rolls back to ElevenLabs Ollie.
- HA keeps voice name `en-GB-Ollie`; the bridge maps it to the active provider's voice ID. Do not rename the HA voice during a backend swap.
- Fish returns MP3 through this bridge, converted to 24kHz 16-bit mono PCM with ffmpeg. OpenRouter PCM is 44.1kHz mono, so it would still need resampling.

## ElevenLabs fallback

- Endpoint `/v1/text-to-speech/{voice_id}`, voice `jRAAK67SEFE9m7ci5DhD` (Ollie, British male, en-GB), model `eleven_turbo_v2_5`.
- `ELEVENLABS_API_KEY` comes from `.env`; `ELEVENLABS_VOICE_ID` and `ELEVENLABS_MODEL` can be overridden via env.
- With `TTS_BACKEND=elevenlabs` or no backend setting, the legacy Ollie path and voice mapping are used.

## Streaming synthesize (read this before touching TTS)

HA's Wyoming TTS streaming path (`components/wyoming/tts.py`) is used when `info.tts` has `supports_synthesize_streaming: true`. It expects:
`synthesize-start` → bridge sends `audio-start` (rate/width/channels) → `synthesize-chunk` (ignored; the full text arrives in `synthesize`) → `synthesize`: split into sentences, synthesize each one, send RAW PCM `audio-chunk`s → `synthesize-stop` → bridge sends **`synthesize-stopped`**.

- Send raw PCM, never WAV-wrapped chunks. HA builds the WAV header itself from `audio-start`.
- **LED keeps spinning after the answer = missing `synthesize-stopped`.** The old bridge ended with `audio-stop`, which the streaming reader ignores, so the stream hung and HA never told the device the pipeline was done (Aug 2026 root cause). Check that terminator before blaming the firmware.
- Callers that don't stream skip `synthesize-start`; the bridge sends `audio-start` itself and ends with `audio-stop`.

**Conversation streaming through Wyoming is a dead end.** HA's Wyoming `conversation.py` only reads `Handled`/`NotHandled` and ignores `handled-chunk`. Streaming the agent's text into TTS needs a native HA conversation integration (e.g. WolframRavenwolf/hermes-ha-integration).

## Spoken-form normalization

`speakable()` + `_SPEECH_RULES` run before sentence splitting: °F → "degrees", °C → "degrees Celsius", % → "percent", plus mph, km/h, inHg and hPa. This lives in the bridge because HA local-intent replies ("57 °F and partly cloudy") and `ha_announce.py` messages never pass through the voice SOUL's spell-out rules, and ElevenLabs reads "°F" as "deg F". Add new units to that table, not to SOUL.md. The `Synthesizing:` log line shows the text as it was before normalization.

## Phrase cache (2026-11-01)

`wyoming-harper-tts.py` caches synthesized PCM for sentences of 160 chars or less under `~/.hermes/cache/voice-tts/`, keyed on `backend|voice|voice-fingerprint|text` (the fingerprint is the Fish instructions or the ElevenLabs model, so a voice change invalidates it), LRU-pruned to 64MB, `TTS_CACHE=off` to disable. Measured: first synthesis 0.5-1.5s, repeat 0.001s. One log line per sentence (`Synthesizing (voice=...)` or `Synthesizing (cache hit, ...)`); the removed pre-log in `handle_client` used to double-log cache hits.

## HA's TTS cache hides bridge changes

HA caches TTS audio in `config/tts/`, keyed on text + engine + voice + output format. The Voice PE asks for FLAC while a websocket test asks for MP3, so they're cached separately and a test can pass while the device replays old audio. **After any change to what the bridge outputs, call `tts.clear_cache`.**
- How to spot a cached reply: in `pipeline_debug`, `tts-start` → `tts-end` happen at the same timestamp, and the request never shows up in the bridge journal.
- To hear what was actually spoken without a speaker, transcribe the cached file with faster-whisper. That's how the old "deg F" audio turned up as "5070 Jeff".
