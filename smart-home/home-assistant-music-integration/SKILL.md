---
name: home-assistant-music-integration
description: "Use when setting up Music Assistant and HA streaming music."
version: 1.0.0
tags: [home-assistant, music-assistant, deezer, cast, smart-home, podman, voice-control]
---

# Home Assistant Music Integration (Music Assistant + Deezer)

Set up Music Assistant (MA) as a local containerized music engine for Home Assistant (HA) to enable voice-controlled playback of streaming services (Deezer, Spotify) across multi-room speaker systems (Google Cast, DLNA, AirPlay).

## Architecture

```
Voice Agent (Hermes) -> ha_call_service -> HA media_player.mass -> Music Assistant (Podman:8095) -> Deezer (via ARL) -> Google Cast speakers
```

### Stateless Session Model
The Wyoming bridge calls the API server's `/v1/chat/completions` endpoint on port 8645 without an `X-Hermes-Session-Id` header. As a result, every "Hey Jarvis" wake word trigger initiates a **fresh, stateless single-turn session**.
- **No multi-turn conversation memory across wakes**: Follow-up commands like "play another song" or "make it louder" stand alone without prior turn context.
- **Durable memory persists**: Entity mappings, artist mishearing corrections, and user preferences are retained via `memories/MEMORY.md` and Mnemosyne vector search.

### Why Music Assistant is Needed

- **Deezer API Limits**: The public Deezer REST API (`api.deezer.com`) supports search, metadata, and 30-second previews only. Full track streaming is unavailable because Deezer's developer OAuth app registration is closed.
- **Music Assistant Role**: MA acts as the playback and media routing engine. It authenticates with streaming providers (Deezer via ARL cookie, Spotify via OAuth/Librespot) and streams directly to Cast/DLNA endpoints without requiring HA core changes.

## Deployment: Music Assistant Container (Podman + Systemd)

On immutable Linux systems (Aurora/Fedora Silverblue/CoreOS) running HA Core in Podman, run MA in a sidecar container using host networking for mDNS speaker discovery.

### Container Configuration

- **Image**: `ghcr.io/music-assistant/server:latest`
- **Network**: `--network host` (critical for mDNS discovery of Google Cast / DLNA devices)
- **Port**: `8095` (Web UI & API)
- **Volume**: `%h/music-assistant/data:/data:Z`
- **Systemd Service**: `~/.config/systemd/user/music-assistant.service`

```ini
[Unit]
Description=Music Assistant (Podman container)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStartPre=-/usr/bin/podman rm -f music-assistant
ExecStart=/usr/bin/podman run \
  --name music-assistant \
  --network host \
  -v %h/music-assistant/data:/data:Z \
  -e TZ=America/New_York \
  --restart unless-stopped \
  ghcr.io/music-assistant/server:latest
ExecStop=/usr/bin/podman stop -t 30 music-assistant
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

Enable and start:
```bash
systemctl --user daemon-reload
systemctl --user enable --now music-assistant.service
```

## Deezer Provider Setup in Music Assistant

### Critical Credential Requirement (OAuth + ARL)
Music Assistant's Deezer provider requires **two** separate credentials — setting `arl_token` alone will cause `Configuration is invalid`:
1. **Access Token (`access_token`)**: Obtained via standard Deezer OAuth by clicking **"Authenticate with Deezer"** in the MA Web UI (`http://localhost:8095`).
2. **ARL Cookie (`arl_token`)**: The 192-char hex string from `deezer.com` cookies (or retrieved from Infisical via `DEEZER_ARL` if saved there).

### Setup Workflow
1. Get ARL cookie:
   - Retrieve `DEEZER_ARL` from Infisical (project `af3b8a09`, env `dev`), or extract manually from `deezer.com` -> DevTools (F12) -> Application -> Cookies -> `arl`.
2. In MA Web UI (`http://localhost:8095` or `http://<host-ip>:8095`):
   - Go to **Settings -> Music Providers -> Add Provider -> Deezer**.
   - Click **"Authenticate with Deezer"** -> log in to Deezer to generate the OAuth `access_token`.
   - Paste the ARL cookie into the **Arl token** field and save.

### Programmatic Injection Pitfall
If pre-populating `settings.json` under `%h/music-assistant/data/settings.json`, both `access_token` and `arl_token` must be present in `values`. If `access_token` is missing, MA logs: `WARNING Error loading provider(instance) Deezer: Configuration is invalid (will be retried later)`. Always complete the OAuth authorization in the UI.

### ARL Cookie Expiration
- ARL cookies expire after ~3 months or when logging out of the browser session.
- **Pitfall**: If playback fails silently or logs show 401/403 errors from Deezer, re-extract the ARL cookie from `deezer.com` and update provider settings in MA.

## Home Assistant Integration & Voice Agent Commands

1. In HA UI: **Settings -> Devices & Services -> Add Integration -> Music Assistant** (URL: `http://127.0.0.1:8095`). The integration's OAuth callback must be completed in the HA UI (not programmatically).
2. Creates one `media_player.*` entity per MA player. **Naming depends on whether the raw `cast` integration is also configured:**
   - If `cast` is NOT present: entities are `media_player.<player_name>` (plus a `media_player.mass` group).
   - If `cast` IS already present (name collision): MA players get a `_2` suffix (e.g. `media_player.living_room_speaker_2`, `media_player.basement_speaker_2`). Distinguish MA players from raw Cast entities by the `mass_player_type: player` attribute (raw Cast entities lack it). This is the common case — point the voice agent at the `_2` entities.
3. Voice agent controls playback via `ha_call_service`:
   - **Play Artist / Track / Album / Playlist** (free-text `media_content_id` is resolved by MA):
     ```python
     ha_call_service(
         domain="media_player",
         service="play_media",
         entity_id="media_player.basement_speaker_2",  # a MA player entity
         data={
             "media_content_id": "Sleep Token",
             "media_content_type": "artist",  # or "album" | "track" | "playlist"
         }
     )
     ```
   - **Stop Playback**:
     ```python
     ha_call_service(
         domain="media_player",
         service="media_stop",
         entity_id="media_player.basement_speaker_2",
     )
     ```
   - MA also exposes a `music_assistant.play_media` service (with `media_id`/`media_type`/`artist`/`enqueue`) if you need richer control.

## Voice Agent Memory Wiring

The voice profile's `memories/MEMORY.md` should tell the agent the MA entity naming and the play/stop services, so it doesn't flail listing all 40+ entities:
- MA players = media_player entities whose attributes carry `mass_player_type: player` (raw Google Cast entities lack it). **Don't key on the `_2` suffix** — entity IDs shift when speakers are renamed or removed (e.g. deleting one basement speaker and renaming the survivor turned `basement_speaker_2` into `basement_speaker_1_2`), so hardcoding entity IDs goes stale and playback silently targets a dead entity.
- Play = `media_player.play_media` with `media_content_id` = name, `media_content_type` = artist/album/track/playlist.
- Stop = `media_player.media_stop`.
- Map room names to entities, but tell the agent to fall back to listing entities and matching by `friendly_name` + `mass_player_type` (e.g. "Basement speaker") when the expected entity is missing or a play doesn't start.
- **Default device**: when the user names no room/device, play on the Voice PE itself (`media_player.home_assistant_voice_09f284`, friendly_name "Home Assistant Voice 09f284"). Only route to a named speaker when the user explicitly says the room/device.
- **Music response behavior (Aug 2026, encoded in the voice profile's `memories/MEMORY.md`)**: play commands announce the first track — after `play_media`, read the player state with `ha_get_state` and say "Playing <media_title> by <media_artist>" (fall back to what was requested if the title hasn't populated yet). Stop commands call `media_stop` and reply with empty text so no TTS is spoken. To change these, edit the voice profile memory + restart `hermes-gateway-voice.service` (see the home-assistant-hermes-voice-pipeline skill for the guard/restart details).

## ASR Artist-Name Correction

Whisper transcribes some artist names phonetically wrong — e.g. the user's favorite band **Bilmuri** (pronounced "Bill Murray") comes through as "Bill Murray", which gets searched verbatim and returns the actor instead of the band. Fix: a deterministic correction table in `wyoming-hermes-bridge.py` (`ASR_CORRECTIONS` dict + `apply_asr_corrections()`), applied to the transcript before it reaches the agent. It only fires when the utterance looks like a music request (contains "play"/"music"/"artist"/etc.), so a non-music "who is Bill Murray" is left alone. Add new `{mishearing: correct}` entries to the dict as more homophone artist names surface — restart `wyoming-hermes-bridge.service` after.

## ha_call_service ?return_response Note

The Hermes `ha_call_service` tool (in `tools/homeassistant_tool.py`) calls HA's REST API. Response-returning services (`weather.get_forecasts`) require `?return_response`, but most others (including `media_player.play_media`/`media_stop`) return 400 if that param is present. The tool tries without the param first and only retries with it when the 400 body mentions `return_response`. Don't unconditionally append the param — that breaks media_player control.

## Testing Convention

the user's testing preference: run music-playback tests on the **basement speaker** (`media_player.basement_speaker_2`), never the living room speaker. Expected voice latency: ~16s play, ~14s stop (first play after a gateway restart can spike much higher — cold start).

## Pitfalls & Troubleshooting

1. **mDNS Speaker Discovery Fails**: Ensure MA is running with `--network host`. Container bridge networks block mDNS multicast packets needed to discover Chromecast / AirPlay / DLNA devices.
2. **Deezer Preview-Only Trap**: Attempting to stream directly from `api.deezer.com` track preview URLs only yields 30-second clips. Always route through Music Assistant for full track playback.
3. **Stale ARL Cookie**: Deezer ARL auth breaks every ~90 days. If playback stops working unexpectedly, updating the ARL in MA Web UI is the primary fix.
4. **HA Config Flow OAuth Token Redaction**: Attempting to complete the Music Assistant integration flow programmatically via Home Assistant's REST API (`/api/config/config_entries/flow`) generates an external OAuth callback URL containing a JWT state parameter. Hermes security filters redact JWT tokens (`eyJhbG...`) in tool output, rendering the generated auth URL incomplete and unusable. Always direct the user to complete the authorization step directly in the Home Assistant UI (**Settings -> Devices & Services -> Music Assistant**) while logged into the Music Assistant Web UI (`http://localhost:8095`).

