# Voice latency: measuring and tuning

## Measure first

1. **HA per-stage timings:** websocket `assist_pipeline/pipeline_debug/list` (pipeline_id) → `pipeline_debug/get` (pipeline_run_id). You get timestamped `stt-vad-start/end`, `stt-end` (transcript), `intent-end` (`processed_locally`) and `tts-start/end`.
2. **Bridge journal:** `journalctl --user -u wyoming-hermes-bridge` shows `Router: ... ms` and when the Hermes POST returned.
3. **Agent breakdown:** `profiles/voice/logs/agent.log` has `API call #N ... latency=` (about 1.5s session setup plus one model call per tool turn) and `tool X completed (Ns)`.
4. **TTS:** `journalctl --user -u wyoming-harper-tts` shows `Synthesizing`/`Done`.

5. **Agent-side latency from journals alone:** bridge `Query:` → `Response:` timestamps give it (no-tool turn ~1.9s, one tool ~3s, worse on failed tool calls). The bridge journal only covers the current service boot, so usage counts need `agent.log`.

To test without speaking: `assist_pipeline/run` with `start_stage`/`end_stage` = `intent` (or `tts`) and `input.text`. The REST `/api/conversation/process` endpoint ignores the pipeline's `prefer_local_intents`, so it can't test local handling.

## Baseline and fixes (2026-09-24)

A real "what's the weather" took 16.1s: VAD 7.0s, whisper 2.4s, agent 6.7s (0.3s router + 1.5s setup + 3 model calls), TTS 0.9s. The same question afterwards took 4.25s, with only about 0.7s of processing.

- **Local intents first:** the pipeline has `prefer_local_intents: true`. HA's own matcher handles commands it recognizes in about 0.5s (lights: 0.46s vs 5–6s through Hermes) and passes everything else to `conversation.hermes`. Toggle it with websocket `assist_pipeline/pipeline/list` → `pipeline/update` (send the full pipeline dict minus `id`, plus `pipeline_id`). No restart needed.
- **An entity must be exposed to Assist for local intents to use it.** Only 3 were exposed. `weather.home` is exposed now (`homeassistant/expose_entity`, assistants `["conversation"]`), so "what's the weather" answers locally in 0.01s but tersely. Forecast and rain questions still go to Hermes (about 4.5s).
- **Whisper:** the `wyoming-whisper.service` unit uses `--cpu-threads 8 --beam-size 1 --local-files-only` (it was 2 threads, beam 3). base.en went from 1.0s to 0.57s with the same transcript. `--local-files-only` skips the HuggingFace check at startup.
- **VAD / finished-speaking detection:** the first run waited 5.6s for a 1.5s question (probably room noise); later runs waited about 2s. The setting is `select.home_assistant_voice_09f284_finished_speaking_detection` (default/relaxed/aggressive). It's left on default, because aggressive cuts off longer questions.

## Levers, in order of real impact

1. **Round trips:** each tool call is another model call of about 1–2s. Collapse multi-step work into ONE helper script with short output (`places.py`, `ha_remind.py`), and put direct entity IDs in MEMORY.md so the agent never calls `ha_list_entities` first.
2. **Local intents + exposed entities** (above) take a request out of Hermes entirely.
3. **Terminal cold start:** the first terminal call of a session runs a login shell (`bash -lc`; log line `Session snapshot created`). Check it with `time bash -lc true`. In Aug 2026, `~/.bashrc` ran `systemctl --user enable --now user-cron.timer` on every shell, costing 8.3s; removing it brought startup to 0.14s. The Aurora MOTD looked guilty and wasn't. Measure before blaming anything.
4. **Prompt size matters little:** calls are about 99% cached. Cutting 10K chars of skills saved about 1.6K input tokens and no noticeable time.
