# Speaker features: watchdog, announcements, reminders, firmware

All HA helpers read `HASS_TOKEN` from `~/.hermes/profiles/voice/.env`.

## Local intents: what HA answers without Hermes (2026-11-01)

`prefer_local_intents: true` means HA's built-in intents get first refusal on every utterance. Before this work the only entities exposed to Assist were the 46 media players, the shopping list, weather and two motion sensors, so no light or scene command could ever match and every one of them cost a 4-6s Hermes turn. Exposure lives in the integration's store, written through the `homeassistant/expose_entity` websocket command; the `.storage/homeassistant.exposed_entities` file is stale and reading it gives the wrong answer.

- Exposed on 2026-11-01: 38 lights (all but the Voice PE's own LED ring) and all 34 scenes. Total exposed to `conversation` is now 123 (46 media players, 38 lights, 34 scenes, todo, weather, motion, temperature).
- Measured through the real pipeline with `device_id`: "turn on the office lights" 0.07-0.17s, "turn on the basement lights" 0.15s, "turn on the basement relax scene" 0.09s, "what time is it" 0.01s, "add milk to my shopping list" 0.01s. Before exposure the same light commands went to Hermes in 4-6s.
- **Area-scoped phrasing is the fast path.** "turn on the lights" works because the pipeline passes `device_id` and HA scopes to that satellite's area. A room named in the sentence only matches locally when the area name or one of its aliases matches the spoken word: the office area is `jason_s_office` ("Jason's Office"), so "the office lights" failed until `office` and `my office` were added as area aliases. Entity/area name drift is the usual reason a local intent "does not work".
- **What stays with Hermes:** anything without an intent (brightness by spoken percentage went to Hermes, 4.4s), media search and play (deliberately, HA picks worse tracks), and phrasing the built-in matcher loses. Sentence triggers run before local intents, which is why `music_play_to_hermes` and `music_stop_room` still win.
- Testing: `assist_pipeline/run` accepts `device_id` but NOT `satellite_id` (invalid_format), and with `end_stage: tts` on a run the device did not initiate nothing plays (tts-end lands on the same instant). Use `conversation/process` with `agent_id: conversation.home_assistant` + `device_id` to test matching; the audio path needs a real "Hey Jarvis".

## Watchdog

`~/.hermes/scripts/ha_voice_watchdog.py`, no_agent cron `634472601363`, every 5 min → Discord. It checks the HA API, every `assist_satellite.*` entity, and the units home-assistant, cloudflared-home-assistant and wyoming-{whisper,hermes-bridge,harper-tts,piper}.

- A problem has to show up on 2 ticks in a row before it alerts, so reboots and firmware flashes don't page. Each problem alerts once, then posts "🟢 Recovered: X is back" when it clears.
- State: `~/.hermes/state/ha-voice-watchdog.json`. Delete it to re-arm every alert.
- Why it exists: the Voice PE was unplugged Sep 14–24 2026 and nobody noticed.
- It can't announce that the speaker is down, since that's the device it would speak through, so its alerts stay on Discord.

## Announcements

`~/.hermes/scripts/ha_announce.py "message" [--entity assist_satellite.x] [--no-chime]` → `assist_satellite.announce`, spoken through the satellite's pipeline (Ollie voice, with spoken-form normalization).

- **HA returns 200 for announce even when the target is unavailable**, and quietly plays nothing. The script checks live states first and exits 1 with `unavailable, skipped: ...` instead of reporting a false success.
- Unused but available: `assist_satellite.start_conversation` and `ask_question`.

## Intercom

`~/.hermes/scripts/ha_intercom.py TARGET "message"` (`--list` shows the names). TARGET can be a room, a person (sydney/clarity → their rooms, carrie → master bedroom, jason → office), a comma or "and" list, or `everyone` (every room except Clarity's; she's at college). It plays through `tts.speak` with `tts.harper` + `en-GB-Ollie` on the Music Assistant `_2` players, so MA plays a chime first and resumes whatever music was on.

- Playback takes 5–11s per speaker, so the script checks targets against live states, prints `sent to ...`, then forks off (0.07s) and logs the result to `~/.hermes/state/intercom.log`. Exit 1 for an unknown target or when every target is offline.
- **HA's built-in matcher grabs intercom phrases before they reach Hermes.** "announce/broadcast X" → `HassBroadcast`, which only goes to other Assist satellites (there are none), so it replies "Done" and nothing plays. "tell X ... in 5 minutes" → `HassStartTimer` with a `conversation_command`: a **hidden delayed-command timer** that timer status and cancel-all can't see (cleared it by restarting HA). Fix: the HA automation `intercom_to_hermes` in `config/automations.yaml` uses sentence triggers (`tell/let/announce/broadcast/intercom/page {message}`). Those take priority over built-in intents and forward the sentence to `conversation.hermes`, whose reply is spoken back.
- The tradeoff: ANY sentence starting with those words (e.g. "tell me the weather") goes to Hermes instead of a local intent. It still works, it's just ~4s instead of instant.
- Measured through the real pipeline: "tell Sydney dinner is ready in five minutes" 4.8s → played in Sydney's room, no timer created.
- Room map is `ROOMS`/`ALIASES` in the script. The HA "Living Room" speaker is the entity `clarity_s_vinyl_speaker_2`; `living_room_speaker_2` is dead.

## Kitchen timers

**Built into HA, no Hermes needed.** Voice PE timers work through HA's local intents (`HassStartTimer` etc.) in about 0s, and the device's LED ring shows the countdown. Supported: "set a timer for 10 minutes", "timer for 5 minutes", "set a timer named rice for 20 minutes", "how much time is left", "timer status", "pause/resume/cancel the rice timer", "add 2 minutes to the rice timer", "cancel all timers", "1 hour and 30 minutes".
- What the local matcher misses ("a pasta timer for 8 minutes", "an hour and a half", "what timers do I have", "12 minutes for the eggs") falls through to Hermes. The voice MEMORY entry sends it to `~/.hermes/scripts/ha_timer.py "<canonical sentence>"`, which sends it back to HA's own agent **as the Voice PE** (websocket `conversation/process` with `device_id`), so the timer still lives on the device. Measured: 4.2–4.8s through Hermes vs 0s local.
- Timers are tied to a device: `conversation/process` without `device_id` can't set one. Voice PE device_id `<pe-device-id>`.
- Testing: `assist_pipeline/run` with `device_id` + `start_stage/end_stage=intent` runs the real pipeline. **It creates real timers and plays real intercom messages**, so run cancel-all afterwards.

## Music (Deezer via Music Assistant)

The only music source is Deezer. Music Assistant also has a Last.fm recommendations add-on, but voice doesn't use it, and there's no local-files source, so FLAC rips can't play. Always play through the MA `_2` players (`mass_player_type=player`).

**Room map** (in the voice MEMORY.md Music entry, so there's no entity lookup): basement=`basement_speaker_1_2`, living room=`clarity_s_vinyl_speaker_2` (HA calls it "Living Room"; `living_room_speaker_2` is dead), kitchen=`kitchen_display_2`, foyer=`foyer_speaker_2`, bedroom=`master_bedroom_speaker_2`, office=`jason_s_office_display_2`, workout room=`workout_room_2`, kids bathroom=`kids_bathroom_speaker_2`, Sydney's/Clarity's room=`sydney_s_room_speaker_2`/`clarity_s_room_speaker_2`. No room named = the Voice PE (Anker speaker on its 3.5mm jack). Keep this in sync with `ROOMS` in `ha_intercom.py` and the `rooms` map in the `music_stop_room` automation.

**Don't let HA's built-in `HassMediaSearchAndPlay` handle play requests.** With `prefer_local_intents` it answered "play X in <room>" in 1.4s, but badly: "play Sleep Token" played a random instrumental track, most speakers have no HA area so room targeting fails ("office" resolves to the Voice PE's area), and "put on Spiritbox" matched **HassListAddItem** and would have gone on the shopping list. Fix: the automation `music_play_to_hermes` (sentence triggers `play/put on/throw on/shuffle {query}`) forwards to `conversation.hermes`. Measured: about 8s (1.5s setup + a model call + about 2.9s for MA to search and start + a state check + a reply), and it gets the right thing ("Playing Take Me Back To Eden in the basement, starting with Chokehold"). The triggers only cover sentences that START with play/put on/throw on/shuffle. Any other phrasing ("can you play that", a playlist mentioned mid-sentence) falls through to HassMediaSearchAndPlay, which with `prefer_local_intents` runs and fails with `IntentHandleError: No results found`, spoken as "An unexpected error occurred". Widen the sentence triggers or turn `prefer_local_intents` off. Also pass `ha_call_service` `data` as a JSON string: a dict is rejected by argument validation before the handler (which would have accepted it) runs, costing a wasted model round trip.

**Stopping is done entirely in HA:** the automation `music_stop_room` (`stop|pause [the] music in [the] {room}`, `stop the {room} speaker`) calls `media_player.media_stop` from its own room map, instantly and with no reply; "everywhere" stops them all. An unknown room gets a spoken "I don't know a speaker in X". A bare "stop the music" is actually captured by the greedy pattern `(stop|pause) [the] {room} [speaker]` (room=music) and answers "I don't know a speaker in music". Fix: exclude music/song/audio from the {room} slot and give bare "stop the music" a real target (the Voice PE's own queue). Through Hermes, stop took **13s**: the old "reply with an EMPTY response" rule set off the agent loop's stall and empty-response nudges (6 model calls). Never tell the voice agent to give an empty reply; the MEMORY rule is now to reply "Stopped."

Testing: music only on `media_player.basement_speaker_1_2`, then stop it.

**Scrobbling (2026-09-24):** Music Assistant's **LastFM Scrobbler** plugin (`lastfm_scrobble`, instance `lastfm_scrobble--GsNFVGTT`, user jcrabapple) scrobbles everything MA plays on any player and sends Last.fm now-playing updates. It uses MA's built-in API key, so it doesn't need Jason's own key/secret. Setup is MA UI → Settings → Plugins → Add → LastFM Scrobbler → Authenticate (a Last.fm approval page) → Save; Jason has to do it because it's his login. Verified: Sleep Token "Vore" in the basement was scrobbled once when the track ended, with the album, and the next track showed as now playing. MA logs `[pylast] track.scrobble` / `track.updateNowPlaying`. Check with `user.getrecenttracks` using `LASTFM_API_KEY` from `~/.hermes/.env`.
- **HA's Last.fm integration (Devices & Services) is read-only.** It's a `sensor.lastfm_<user>` that polls now-playing and play count every 30s and can never scrobble. Jason added it, then disabled it (config entry `disabled_by: user`). Re-enable it only if "what's playing" by voice gets built.

## Ask Hermes (voice → default profile)

"Hey Jarvis, ask Hermes …" / "tell Hermes …" / "Hermes, …" skip the Jev router and the voice agent and go to the **default profile** (the full Hermes: Opus, all skills and memory).
- **Routing:** `wyoming-hermes-bridge.py` checks `ASK_HERMES_RE` before `route_intent()` and runs `~/.hermes/scripts/ha_ask_hermes.py`. "tell Hermes …" is first caught by the `intercom_to_hermes` automation ("tell {message}"), which forwards it to conversation.hermes, so it reaches the bridge either way. The regex only matches when the name comes first ("play Hermes by X" won't trigger it). Whisper spellings: hermes/hermès/hermies/hermez. "herman" was removed after it matched "Herman's head is on TV".
- **Script:** a detached worker POSTs to `http://192.168.1.67:8642/v1/chat/completions` (default profile, `API_SERVER_KEY` from `~/.hermes/.env`) with a SYSTEM block (reply format `SPOKEN:` / `DETAILS:`, voice-fix scope and a backup rule) plus the last 8 Voice PE turns from `ha_voice_recent.py`. The speaker waits up to `WAIT_S`=15s. If the answer isn't back by then it says "Hermes is working on it"; when the worker finishes, it announces SPOKEN through `ha_announce.py` and posts SPOKEN+DETAILS to Discord (`hermes send -t discord`). A fast answer is spoken directly and only goes to Discord if DETAILS isn't "none".
- **Follow-ups:** within `FOLLOWUP_S`=180s the next ask reuses the session via `X-Hermes-Session-Id` ("tell Hermes also …" works).
- **One at a time:** `busy.lock` is held by the worker until the answer exists (not through the announce/Discord step), so a second ask gets "still working on your last request" and is **dropped, not queued.**
- **State:** `~/.hermes/state/ask-hermes/` (`log.jsonl` has every request with secs/ok/spoken/details; `last.json` holds the follow-up session).
- **Permissions:** API-server sessions are unattended, so flagged commands are denied by default (`approvals.unattended_mode`). The prompt's scope does the rest: voice-setup fixes allowed with a backup to `~/.hermes/backups/voice-fixes/<ts>/`; anything else gets a plan in Discord and waits for Jason's OK. Anyone in the room can use this.
- **`ha_voice_recent.py [N]`:** the last N Voice PE turns from HA's `pipeline_debug` (heard / handled by HA local or the Hermes voice agent / what was said), about 0.1s. The buffer holds about 10 runs per pipeline and is cleared when HA restarts. It's the only place that shows HA-local answers, which Hermes's own session logs never see.
- **Measured (2026-09-24):** a simple question in 5–9s spoken directly; a follow-up in 4s; "look at the last day of the HA log" took 43s: "working on it" at 15s, then the spoken summary and the Discord report arrived on their own. "what was my last voice command" correctly named the HA-local light command.

## Spoken reminders

`~/.hermes/scripts/ha_remind.py add WHEN WHAT | list | cancel ID`; with no arguments it fires whatever is due. Queue: `~/.hermes/state/voice-reminders.json` (flock-protected, atomic replace). The systemd timer `hermes-voice-reminders.timer` (was no_agent cron `23217ef92b25`, now paused) runs it every minute through `cron-timer-run.sh`, which posts to Discord, but it prints only on failure.

- WHEN: `20m`, `2h`, `1h30m`, `90s`, "in 20 minutes", `5pm`, `5:30pm`, `17:30`, `tomorrow 8am`, or ISO. A bare `5` is rejected as ambiguous; clock times already past today roll over to tomorrow.
- Speaker offline or announce failed → "⏰ Reminder (speaker unavailable)" goes to Discord. More than 15 minutes late (machine asleep or down) → "⏰ Missed reminder" goes to Discord instead of being spoken. Reminders can fire up to about 1 minute late.
- The voice agent learns about this from the "Spoken reminders" entry in `profiles/voice/memories/MEMORY.md`: one terminal call, confirm the time the script returns, never cronjob (cron output goes to chat, not the speaker).
- Verified end to end: a voice request confirmed in 5s and the speaker said "Reminder: check the oven" at the next tick.

## Firmware

Update through `update.home_assistant_voice_09f284` (`update.install`). 26.6.0 → 26.9.0 took about 45s with about 15s offline. The watchdog's 2-tick rule kept it from paging. Afterwards the button-press event and the Music Assistant favorite-song button rest at `unknown`, which is normal.
