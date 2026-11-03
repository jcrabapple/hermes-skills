# Hermes conversation bridge and Jev router

Bridge: `~/.hermes/scripts/wyoming-hermes-bridge.py`, `wyoming-hermes-bridge.service`, port 10400. It appears in HA as `conversation.hermes`.

## Bridge behavior

- Receives `transcript` events and returns `handled`.
- Receives `transcript` events and returns `handled`.
- **Follow-ups and room context (2026-11-01).** HA's transcript event carries `context` = `{conversation_id, device_id, satellite_id}` and the bridge now uses it instead of discarding it.
  - *Session:* each device gets `voice-<device_key>-<run_tag>-<n>` sent as `X-Hermes-Session-Id`, so "and the kitchen one?" continues the previous turn. `n` increments after `VOICE_SESSION_IDLE_S` (default 600s) of silence, and `run_tag` is the bridge's start time, so a restart always starts a fresh conversation instead of resuming a stale one. Verified: `history=0` → `history=6` → `history=10` across three turns on one session id, follow-up answered in 2.8s. Two concurrent turns on the same session both completed.
  - *Room:* `satellite_context()` resolves the satellite's HA area with one cached `/api/template` call and appends a "Room context" paragraph to the per-turn system prompt: the area name, plus the `light.*`, `scene.*` and `media_player.*` entity ids in that area, plus the rule that room-less lights/scenes mean that area while room-less music still goes to the Voice PE. `ephemeral_system_prompt` is appended to the built system prompt per turn and survives session continuation, and it is stable per satellite, so the prompt cache stays warm. Verified: "which room are you talking through?" → "The office".
  - *Kill switches:* `VOICE_SESSION=off`, `VOICE_ROOM=off`; the area cache has a 1h TTL.
  - *Override:* `~/.hermes/state/voice-rooms.json` maps satellite entity id → area id, mtime-checked per turn. Prefer fixing the HA side: a stub device area (one holding only the satellite's own entities, no lights) silently starves the room context of entity ids. The satellite was moved to area `jason_s_office` in HA, which made the override unnecessary; the room line now lists the real `light.jason_s_office_*` entities. If the speaker physically moves, change its area in HA — the bridge cache (1h TTL) picks it up sooner after a bridge restart.
  - *Still true:* the voice SOUL tells the agent never to ask a follow-up question. The device is wake-word-only and closes the mic after TTS, so a follow-up session can only be continued by Jason speaking again, not by the agent asking.
  - *Session cap:* `VOICE_SESSION_MAX_TURNS` (default 8) rotates the id as well. Continuity is for the next turn or two; an uncapped session in testing reached 60+ messages and 29K input tokens per call.
  - *SOUL and config edits need a fresh session.* A continued session keeps the system prompt it started with. After editing SOUL.md, restart `wyoming-hermes-bridge.service` too (new run tag = new session id), or test on an id that has rotated, otherwise the old prompt answers and the change looks broken.
- Target: `http://192.168.1.67:8642/p/voice/v1/chat/completions`, the multiplexed default gateway. The standalone 8645 listener and `hermes-gateway-voice.service` were removed in the Sep 2026 multiplex migration. To repoint it, change the `HERMES_API_URL` default in the bridge.
- **Auth:** the multiplexed listener requires the profile key (401 without it). The key comes in through the systemd drop-in `~/.config/systemd/user/wyoming-hermes-bridge.service.d/override.conf` → `EnvironmentFile=/var~.hermes/profiles/voice/.env`, which must contain `HERMES_API_KEY` (same value as `API_SERVER_KEY`).
- **Timeout:** the bridge's HTTP client times out at 60s (`hermes_chat`). A turn that loops on failing tool calls (the broken places.py took 90s) produces no answer at all. Keep voice tasks to one helper-script call. The old advice to "fire-and-forget via cronjob" is retired, because cron output goes to chat, not the speaker.

## Speech shaping (Oct 2026)

Every agent reply goes through `speech_for_reply()` before `handled`. The bridge sends a per-turn system prompt (`VOICE_SYSTEM_PROMPT`) that asks the model to put the spoken answer inside `<speak>...</speak>`. Everything outside the tags stays in the Hermes session and is never spoken.

- **Tags present:** the `<speak>` text is cleaned and spoken. An unclosed `<speak>` (cut off by `max_tokens` 256) is spoken to the end.
- **Tags missing or empty after cleaning:** the reply is cleaned and cut to its first 2 sentences, plus "The full details are in your chat." if it had more sentences or contained code, links or tables. An empty result becomes "I've put the details in your chat." so HA never gets empty text unless the router said IGNORE.
- **Cleaning** (`_strip_markup`) drops code blocks, table rows (line or single-line runs of pipes), URLs, and markdown emphasis, headings and bullets, and keeps link text.
- **Ask-Hermes replies** ("ask Hermes ...") get cleaning only, not the 2-sentence cut. The default profile does not get the speak protocol, and a cut would lose the answer.
- **Limit:** the prompt asks for at most three sentences, but nothing caps word count. Long sentences still produce long spoken answers (a tornado-vs-hurricane answer came back as two very long sentences).

**Measure compliance:** `journalctl --user -u wyoming-hermes-bridge | grep Speech:`. `used <speak> tags` is good. `no <speak> tags` means the model ignored the protocol, and the fallback spoke a cut version.

**Test without a speaker** (safe: CHAT utterances never reach the agent; one agent question costs one normal turn):

```sh
# live_test.py is a socket client: it sends {"type":"transcript","data_length":N} + {"text":...} to 127.0.0.1:10400 and reads until "handled".
/usr/bin/python3 ~/.hermes/scripts/voice-bridge-tests/live_test.py ~/.hermes/scripts/voice-bridge-tests/live_test.py "are you there" "how does a rainbow form"
```

Unit cases live in `~/.hermes/scripts/voice-bridge-tests/test_speech.py` (tagged, unclosed, empty tags, untagged long, tables, code-only). Import the module by path with `importlib`, since the filename has hyphens. Keep these out of `~/.hermes/cache/scratch`, which is pruned after 24 hours.

**Changed 2026-10-22:** the old prompt said "one or two short sentences" and had no tag protocol. SOUL.md also gained the long-answer, must-contain-the-answer, failure, and risky-action rules, plus a `## Character` section (calm, precise, dry British butler tone; no flattery; never says it's an AI). Backups: `scripts/wyoming-hermes-bridge.py.bak-20261022-110259`, `profiles/voice/SOUL.md.bak-20261022-110259`. Roll back by copying them over and restarting `wyoming-hermes-bridge.service`.

**After any bridge output change, clear HA's TTS cache.** Use `tts.clear_cache` through `HASS_URL` and `HASS_TOKEN` in `profiles/voice/.env` (POST `/api/services/tts/clear_cache`, returned 200 on 2026-10-22).

## Jev intent router (Sep 2026)

`route_intent()` classifies each transcript before the agent is called, using the hermes-jev client (`typesafe/jev-1.13` through OpenRouter `/api/alpha/decisions`, key from `~/.hermes/.env`):

- `IGNORE` (false wake, TV audio, gibberish, "never mind") → `handled` with **empty text**. HA skips TTS when `tts_input.strip()` is empty (`assist_pipeline/pipeline.py`), so the device stays quiet; the TTS bridge never receives an empty synthesize (which would error).
- `CHAT` (greetings, thanks, "are you there") → canned reply in about 280ms with no LLM.
- `AGENT` → the Hermes voice profile. Adds about 250–400ms.

It fails open: a router error, a timeout (`JEV_ROUTER_TIMEOUT_S`, default 3s) or confidence below `JEV_ROUTER_MIN_CONFIDENCE` (default 0.5) sends the request to AGENT. Kill switch: `JEV_ROUTER=off`. Decisions are logged to `~/.hermes/jev/voice-router.jsonl`. Commands HA handles locally never reach the bridge, so they don't show up in that log.

**Gated to short utterances (2026-11-01).** `JEV_ROUTER_MAX_WORDS` (default 6): anything longer skips classification and goes straight to AGENT, logging `Router: skipped (N words) -> agent` with 0ms. Reason: 100-900ms per turn for a router that had produced zero real IGNOREs across 49 logged decisions, and nobody mumbles a six-word-plus false wake. Long canned intents ("good morning, how are you doing today?") now pay a normal agent turn instead of a canned reply; that is the accepted trade.
