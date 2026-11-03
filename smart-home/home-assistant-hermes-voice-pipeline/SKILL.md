---
name: home-assistant-hermes-voice-pipeline
description: "Use when debugging or extending the HA voice assistant (Voice PE, Wyoming, voice profile)."
version: 2.0.0
author: jason
license: MIT
tags: [home-assistant, voice, wyoming, tts, stt, hermes, voice-pe]
metadata:
  hermes:
    tags: [home-assistant, voice, wyoming, tts, stt, voice-pe]
    related_skills: [podman-helper, openrouter-tts, jev-integration, cron-job-administration]
---

# HA voice pipeline: Voice PE + Hermes

## When to Use

- "Hey Jarvis" is slow, silent, mispronounces something, or gives a wrong answer
- Adding a voice capability (new helper script, MEMORY.md entry, local intent, exposed entity)
- Changing the Wyoming bridges, the whisper unit, the voice profile, or the speaker crons
- The watchdog posts a 🔴 to Discord, or an announcement or reminder didn't play
- Updating HA or the Voice PE firmware

## Architecture
"Hey Jarvis" on the Home Assistant Voice PE (`assist_satellite.home_assistant_voice_09f284`, ESPHome, 192.168.1.181):

`Voice PE → HA (podman, :8123) → faster-whisper :10300 → local intents OR Jev router → Hermes voice profile → Fish Audio Jarvis TTS :10250 → Voice PE`

| Piece | Where |
|---|---|
| HA | `home-assistant.service` (podman, `--network host`), config `~/home-assistant/config/`, pipeline in `.storage/assist_pipeline.pipelines` |
| STT | `wyoming-whisper.service` :10300 (base.en, 8 threads, beam 1) |
| Conversation | `wyoming-hermes-bridge.service` :10400 → `http://192.168.1.67:8642/p/voice/v1/chat/completions` (multiplexed `hermes-gateway.service`); per-device session continuity via `X-Hermes-Session-Id`, room context from the satellite's HA area |
| TTS | `wyoming-harper-tts.service` :10250, Fish Audio Drama 3 Jarvis via OpenRouter (ElevenLabs Ollie backend retained, Piper fallback on :10200) |
| Brain | profile `~/.hermes/profiles/voice/` (deepseek-chat, zero skills, tiny memory) |
| Auth | `HASS_TOKEN` in `profiles/voice/.env`; bridge key `HERMES_API_KEY` in the same file |
| Helpers | `~/.hermes/scripts/`: `ha_voice_watchdog.py`, `ha_announce.py`, `ha_remind.py`, `ha_intercom.py`, `ha_timer.py`, `ha_ask_hermes.py`, `ha_voice_recent.py`, both Wyoming bridges; `profiles/voice/scripts/`: `overseerr.py`, `places.py`, `maps_client.py`, `agenda.py`, `homework.py` |
| Ask Hermes | "ask/tell Hermes …" → bridge → `ha_ask_hermes.py` → **default profile** (15s wait, then announce + Discord) |
| HA automations | `config/automations.yaml`: `intercom_to_hermes`, `music_play_to_hermes` (sentence triggers → conversation.hermes), `music_stop_room` (stop by room, instant in HA) |
| Timers | systemd user timers since 2026-10-11 (cron jobs paused for rollback): `hermes-ha-voice-watchdog.timer` (5 min, was cron `634472601363`), `hermes-voice-reminders.timer` (1 min, was cron `23217ef92b25`). Runner `~/.hermes/scripts/cron-timer-run.sh` delivers stdout/failures to Discord via `hermes send`. Status: `systemctl --user list-timers 'hermes-*'`, logs `journalctl --user -u hermes-voice-reminders` |

## Rules that bite

1. **Clear HA's TTS cache (`tts.clear_cache`) after any TTS bridge change.** The device replays cached FLAC; your MP3 test gets a fresh file and passes. → `references/wyoming-and-tts.md`
2. **The streaming TTS path must end with `synthesize-stopped`**, not `audio-stop`, or the LED spins forever. Send raw PCM, not WAV.
3. **Symbols are spoken via `speakable()` in the TTS bridge**, because local-intent and announce text never goes through the voice SOUL. Add units there.
4. **Local intents need entities exposed to Assist.** `prefer_local_intents` is on; unexposed entities fall through to Hermes (5–6s instead of 0.5s). → `references/latency.md`
5. **Voice helper scripts must be self-contained** and never depend on skill dirs (the curator archives them; places.py was dead for a week). A failing helper must also END the turn: SOUL says so explicitly, because without that rule the agent fell back to a web search plus three more scripts and blew the bridge's 60s HTTP timeout, so the speaker heard "I had trouble reaching the assistant" instead of a one-line failure. → `references/voice-profile.md`
6. **The voice profile stays at zero skills** (`.no-bundled-skills`). The skill index is cached in the gateway process, so restart `hermes-gateway.service` (via `u=...; systemctl --user restart "$u"`) after skill or config changes. A long-running gateway can take ~2 minutes to stop (systemd stop timeout, then SIGABRT core dump) and `systemctl restart` blocks the whole time, so run it under a generous timeout and poll `is-active` rather than chaining the bridge restart behind it. Archived skills don't count: verify what's live with `find skills -name SKILL.md` excluding `.archive` — the curator can leave a leftover active.
7. **MEMORY.md uses `§` entries, delimited by exactly `\n§\n`** (a `§` glued to the end of a line silently fuses two entries, which then edit and delete as one; check with `len(text.split("\n§\n"))`) and has a hard char limit (`memory.memory_char_limit` in config.yaml; 4600 here) — over it the agent can't write to memory at all. One terse entry per capability; SOUL.md is persona only. When a needed capability pushes MEMORY over the limit, raise the limit by ~600 rather than butchering entries; the per-turn input cost of a few hundred chars is noise compared with the failure mode.
8. **Unattended profiles get no `connections` and no `skills` toolset.** On a speaker, `manage_connections` starts an OAuth flow nobody can click, and the agent will happily create a skill for itself mid-turn while hunting for a missing capability. Remove both from the toolset lists and keep the profile at zero skills.
9. **When a voice turn flails because a capability is missing, the fix is a one-call helper script plus a MEMORY.md entry — not a filesystem hunt.** The agent searched `~/.local/share` and tried auth flows for 40s to find the calendar; the finished capability is `scripts/agenda.py` called exactly once. Write the script so MEMORY states the exact command and the agent never has to discover anything.
10. **Voice turns resolve toolsets from `platform_toolsets.api_server`, not `.cli`.** `hermes tools list` only shows the cli list and looks correctly trimmed while api_server silently serves the broad platform default (browser, code_execution, connections, cronjob, delegation, file, image_gen, session_search, skills, todo, vision). The api_server list REPLACES the base `toolsets:` key, so it must repeat `homeassistant`. Check it with `_get_platform_tools(load_config(), 'api_server')` under `HERMES_HOME=~/.hermes/profiles/voice`. Trimmed 2026-11-01 to `[terminal, web, memory, homeassistant]`: 16 visible + 11 deferred tools (~5276 tokens) became 4 + 5 (~1083), and a fresh turn's input went from ~14.2K to ~7.3K tokens. → `references/voice-profile.md`
11. **The bridge is stateless per turn but not per conversation since 2026-11-01.** It sends `X-Hermes-Session-Id` per device (rotated after `VOICE_SESSION_IDLE_S`, default 600s) so follow-ups work, and appends the satellite's HA area to the per-turn system prompt for room awareness. The device is still wake-word-only: the agent must never ask a question, because nothing will hear the reply until Jason says "Hey Jarvis" again. Kill switches `VOICE_SESSION=off` / `VOICE_ROOM=off`. → `references/bridge-and-router.md`
12. **The bridge speaks only the `<speak>` text.** It returns one final `handled` text (no streaming), so a "checking now" line said before a tool call is never heard separately. The spoken answer must be in the final `<speak>` block. Mechanics (tags, cleaning, fallback) live in the bridge; style (length, failure wording, risky actions) lives in the voice SOUL. → `references/bridge-and-router.md#speech-shaping`
13. **HA returns 200 for `assist_satellite.announce` on an offline device.** `ha_announce.py` checks first; anything else calling announce has to do the same.
14. **Built-in intents claim phrases before Hermes sees them** ("announce" → HassBroadcast, "... in 5 minutes" → a hidden delayed-command timer). To route a phrase family to Hermes, add an HA sentence-trigger automation that forwards to `conversation.hermes`; check with `conversation/agent/homeassistant/debug` first. Cover the phrasing variants, not just the canonical wording: with `prefer_local_intents` on, any unmatched phrasing a built-in intent can partially match gets claimed and then fails — the speaker says "An unexpected error occurred", the HA journal shows `IntentHandleError`, and Hermes never sees the request. → `references/speaker-features.md`
15. **An optional trailing slot makes the earlier slot greedy in HA sentence patterns.** `(stop|pause) [the] {room} [speaker]` binds room=music for a bare "stop the music". `music_stop_room` now runs a ladder: known room → stop silently; "everywhere" → stop all; a `no_room_words` slot (music/song/audio/playback/it/that/this/empty) → stop the Voice PE and say "Stopped."; anything unrecognised → forward the sentence to `conversation.hermes` instead of refusing. Test each pattern through `conversation/process` with `device_id`.
16. **`ha_call_service` `data` accepts an object as of 2026-11-01.** The plugin schema was widened to `"type": ["string", "object"]` (upstream is still string-only) because the handler always accepted a dict and only argument validation rejected it. `hermes plugins update` reverts it, so after any plugin update prefer a JSON string when you script a call, and re-apply the patch if voice turns start paying a failed `tool_call` on every play or volume command.
17. **The `homeassistant` plugin is copied many times per box.** One `plugin-sources/homeassistant-*/tools.py` per PM environment plus a profile-scoped `profiles/voice/plugins/homeassistant/`, and the voice profile loads **its own** copy, so patching the install tree changes nothing for voice turns. Patch every copy (`grep -rl '<old text>' ~/.hermes --include=tools.py | grep -v /backups/`) and restart the gateway, then prove the schema changed with a call that previously failed validation. → `references/voice-profile.md#the-homeassistant-plugin-is-copied-everywhere`


18. **Math and science homework goes through one helper, never through the voice model.** `python3 /var~.hermes/profiles/voice/scripts/homework.py "QUESTION"` sends the question to Claude Opus 5 over OpenRouter with a spoken-math tutor prompt and prints prose ready for TTS; the fallback is DeepSeek V4 Pro on the direct key. Split of responsibility: MEMORY holds the command, flags and level map (`--level middle|high|college` only for a named student; `--reset` only for a clearly different problem, omitted when unsure); SOUL's Homework section is style only (read back nearly verbatim, simple arithmetic answered directly, failure ends the turn like every helper, don't call the listener Jason or sir). Keep it in those two places only: when it lived in SOUL, MEMORY and USER at once the copies contradicted each other within a day. The bridge's `VOICE_SYSTEM_PROMPT` caps every reply at three sentences and is sent per turn, so it carries an explicit homework exception; without it the voice model compresses the tutor's answer. The voice session rotates after 600s idle or 8 turns while the tutor keeps 45 minutes, so MEMORY tells the agent that a follow-up about a problem it has no record of ("why did you...", "keep going") still goes to the helper; verified by restarting the bridge (fresh session) mid-problem. Over-length answers end with "Say keep going for the rest.", never a pointer to a chat nobody at the speaker has. Test end to end with `scripts/voice-bridge-tests/live_test.py "QUESTION"` (Wyoming straight into the bridge, no audio) and confirm the turn landed in `cache/homework.json`. `cache/homework.json` holds a 45-minute transcript so "why did you subtract there" survives across wake words, and the prompt tells the tutor to ignore earlier turns when the question is a new problem (the calling model does not always reset, and stale algebra in front of a chemistry question makes answers wander). Two hard limits: the script must finish inside the bridge's 60s HTTP window, so it budgets 40s total across primary, fallback and repair; and a reasoning model whose thinking eats `max_tokens` truncates mid-answer (Gemini 3.1 Pro did at 1200 output tokens, which is why it is not the tutor). Any math symbol left in the text (`= ^ * / + < > × ÷ ± ≤ ≥ √ π`, the Unicode minus, sub/superscripts like `²`) triggers one repair call, because TTS reads them aloud literally and `speakable()` only covers degrees, percent and a few units. Budget is 36s (primary 20s, fallback gets ~12s after a primary timeout).

## When a voice turn is slow or wrong

1. Get per-stage timings from `assist_pipeline/pipeline_debug/get` (VAD / STT / intent / TTS, plus `processed_locally`).
2. If the intent stage is slow, check `profiles/voice/logs/agent.log`: count the `API call #N` lines (one per tool turn) and look for failing `tool ... returned error`.
3. If TTS starts and ends at the same instant, the reply came from cache.
4. Test without speaking: websocket `assist_pipeline/run` with `input.text`, or POST to the voice API with `HERMES_API_KEY`.
5. Correlate the journals for the same second: bridge `Query:`/`Response:` lines give agent-side latency and what was actually heard; TTS `Synthesizing` lines show what got spoken; the HA journal shows `IntentHandleError` for local-intent failures. "An unexpected error occurred" spoken aloud is always a local-intent error, not a Hermes one. Stop any music a test starts; music tests only go on `media_player.basement_speaker_1_2`. **Pipeline tests have real effects:** timers get set, lights switch, and "tell X …" plays on that person's speaker. Never test an intercom phrase aimed at anyone except the basement.

## References

- `references/wyoming-and-tts.md`: Wyoming protocol, ElevenLabs, streaming synthesize, spoken-form rules, HA TTS cache
- `references/bridge-and-router.md`: conversation bridge, auth, statelessness, Jev IGNORE/CHAT/AGENT router
- `references/voice-profile.md`: profile config, memory layout, zero-skills setup, helper scripts (Overseerr, places/maps caching, calendar), weather forecasts
- `references/latency.md`: how to measure, the 16s → 4s baseline, whisper/local-intent/VAD tuning, the terminal cold-start lesson
- `references/speaker-features.md`: watchdog, announcements, intercom, kitchen timers, music (room map, play/stop routing), spoken reminders, firmware updates
