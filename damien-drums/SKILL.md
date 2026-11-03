---
name: damien-drums
description: Use when working on the Damien Drums web drum machine.
---

# Damien Drums

Browser drum machine Jason uses to program parts and play guitar over.

- Live: https://your-site.here.now/ (permanent, authenticated here.now site, slug `regal-frost-3adk`)
- Source: `~/projects/damien-drums/`
- Format spec: `~/projects/damien-drums/FORMAT.md`
- here.now state: `.herenow/state.json` in the project dir

## Architecture

- `engine.js` — `DrumsKit.Kit`, a fully synthesized 10-voice kit built on any
  `BaseAudioContext`, so the live scheduler and `renderOffline()` share the same voices.
  No samples, no CDN, nothing to break.
- `app.js` — state (`patterns`, `mix`, `song`), localStorage autosave, lookahead
  scheduler (25 ms tick, 150 ms lookahead), grid editing, WAV export, `window.drums` API.
- `patterns/index.json` drives the Library dropdown; each preset is a full session JSON.
- Deep links: `?p=patterns/<slug>.json` or `?p=<slug>`.

## Adding drums for a song Jason names

1. Get the facts, don't guess: `web_search` for "<song> BPM key time signature"
   (songbpm.com, supersimpledrum.com work well). Note half-time readings — if a source
   says 162/81, pick the one that matches the hat density and snare backbeat.
2. Get structure from a tab/chord page (verse / chorus / bridge / breakdown, bar counts).
3. Author the preset with compact string rows in `examples/<slug>.json`:
   `. g o X` per sixteenth. Steps = sixteenths per bar (16 = 4/4, 14 = 7/8, 12 = 3/4).
4. `python3 tools/add_preset.py examples/<slug>.json --slug <slug> --publish`
   writes `patterns/<slug>.json`, updates the index, republishes, prints the deep link.
5. Give Jason the deep link, and say plainly the groove came from published tempo and
   structure plus genre feel, not from listening to the audio. He tweaks by ear.

Song presets put realistic sections in separate patterns and use `songMode: true` with a
`song` chain so Export WAV renders the whole arrangement.

## Editing the app

- Local server: `python3 -m http.server 8933 --bind 127.0.0.1 --directory ~/projects/damien-drums`.
  Ports 8765 (Jason's service) and 8899 (uvicorn app) are already taken.
- Publish: `~/.hermes/skills/here-now/scripts/publish.sh ~/projects/damien-drums --slug regal-frost-3adk --client damien`.
- Verify on the live URL, not just localhost: load a preset, click Play with a real mouse
  coordinate (a synthetic `.click()` does not unlock AudioContext), then check
  `window.drums.kit.ctx.state === 'running'` and `kit.events > 0`.

## Post-review state (2026-10-25)

Gemini 3.8 review triaged and fixed. Already handled, do not regress:

- Scheduler resync in `tick()`: if `nextTime` falls more than 30 ms behind (throttled
  tab), jump to now + 60 ms instead of blasting up to 400 past-due steps.
- Count-in is 16 steps (one bar of quarter-note clicks), `live.step = -16`, not -4.
- Track buses are static: voices connect straight to the track fader; the reverb send
  is a single pre-wired post-fader gain per track, so mute/level also silences reverb.
- Offline render calls `kit.applyMixNow()` (cancelScheduledValues + direct .value) so
  muted tracks are truly silent at t=0, and includes swing via `stepDelay`.
- Stop calls `kit.cutTail(0.3)` to fade the 150 ms of already-scheduled lookahead.
- `startPlay` awaits `ctx.resume()` before scheduling; play button is play/pause (icon
  swaps, position preserved), stop rewinds. Spacebar skips when a button is focused.
- Drag-paint works on touch: `pointermove` + `document.elementFromPoint`; paint state
  clears on `pointercancel`. Keydown ignores Ctrl/Meta/Alt chords; middle-click ignored.
- `normalize()` coerces pattern ids to strings, guards non-array tracks and non-object
  mix entries, validates `selectedTrack`; `serialize()` includes it. Steps dropdown
  grows an option for odd step counts. Bar math is steps/16.

Rejected findings, with reasons: per-hit `_bus()` gain nodes are the standard
source→gain→bus pattern (collected by Chrome once the source stops) - the fix was the
static buses above, not disconnect bookkeeping. Fresh noise buffers per offline render
are cosmetic and intentional. Float-seam duplicate step at segment boundaries is
theoretical (endpoints are computed from identical expressions).

## Pitfalls learned here

- Browser harness `Runtime.evaluate` times out at 5 s. An offline WAV render takes ~2.5x
  realtime (26 s song ≈ 11 s), so start it, stash the result on a global, then poll.
- The browser daemon intermittently times out on goto/click right after heavy audio
  work. `ensure_real_tab()` + retry clears it; don't chase phantom app bugs.
- Any change to the song chain or a preset load while playing must call `refreshSeq()`,
  otherwise the scheduler keeps playing the old sequence.
- Track objects hold both a panner node and a numeric pan value. Keep the names `panner`
  and `pan` — a collision silently feeds NaN to `setTargetAtTime` and the Kit constructor
  throws, leaving audio init dead with "Cannot read properties of null".
- `ensureAudio()` must reset `live.kit` on failure so a partial init can retry.
- Keep grid rows at 36 px. Ten rows plus chrome overflow a 633 px window; the grid pane is
  meant to scroll there, but don't grow rows further.
