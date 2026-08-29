---
name: home-assistant-setup
description: >
  Use when installing or reverse-proxying Home Assistant.
trigger: >
  Use when installing Home Assistant, configuring Home Assistant reverse proxies or Cloudflare Tunnels, or troubleshooting Home Assistant HTTP 400 Bad Request errors.
---

# Home Assistant Setup & Configuration

## 1. Local Container Deployment (Podman)

Run Home Assistant in a container with host networking for local device discovery (mDNS, SSDP, Bluetooth):

```bash
podman run -d \
  --name home-assistant \
  --net=host \
  --privileged \
  -v ~/.home-assistant/config:/config:Z \
  ghcr.io/home-assistant/home-assistant:stable
```

> **Note:** The `:Z` flag is required on SELinux systems (Fedora/Aurora) to permit container access to the mapped directory. `--net=host` allows local device discovery.

---

## 2. Reverse Proxy & Cloudflare Tunnel Setup (HTTP 400 Pitfall)

When putting Home Assistant behind a reverse proxy (such as Cloudflare Tunnel, NGINX, or Caddy), Home Assistant will reject incoming requests with an **HTTP 400 Bad Request** error unless reverse proxy trust is explicitly enabled.

### ⚠️ Crucial: HA 2026.8+ Configuration Migration
Starting in **Home Assistant 2026.8**, `http:` configuration in `configuration.yaml` is deprecated and ignored on fresh installations in favor of internal UI configuration stored in `.storage/http`.

If you add `http:` block to `configuration.yaml` on HA 2026.8+, **it will have no effect**, leading to persistent 400 errors.

### Headless Fix for HA 2026.8+

To configure trusted proxies headlessly (or prior to completing onboarding):

1. Edit `~/.home-assistant/config/.storage/http` directly:

```python
import json

storage_path = '~/home-assistant/config/.storage/http'
with open(storage_path) as f:
    data = json.load(f)

data['data']['stable']['use_x_forwarded_for'] = True
data['data']['stable']['trusted_proxies'] = ['127.0.0.1']

with open(storage_path, 'w') as f:
    json.dump(data, f, indent=4)
```

2. Restart Home Assistant to apply the changes:

```bash
systemctl --user restart home-assistant.service
# or if running via podman directly:
podman restart home-assistant
```

3. Verify by testing with proxy headers:

```bash
curl -sv -H "X-Forwarded-For: 1.2.3.4" -H "X-Forwarded-Proto: https" http://127.0.0.1:8123/
```
A successful proxy configuration returns `HTTP 302` (redirect to onboarding/login) rather than `HTTP 400 Bad Request`.

---

## 3. Voice Pipeline Setup (Wyoming STT & TTS)

For local speech-to-text (STT) and text-to-speech (TTS) without HA OS add-ons, run Wyoming services as systemd user services.

### Installation & Systemd Services

1. Install Wyoming standalone packages:
```bash
pip install --user wyoming-faster-whisper wyoming-piper
```

2. Create `wyoming-whisper.service` (`~/.config/systemd/user/wyoming-whisper.service`):
```ini
[Unit]
Description=Wyoming Faster Whisper (STT)
After=network.target

[Service]
ExecStart=%h/.local/bin/wyoming-faster-whisper \
  --uri tcp://127.0.0.1:10300 \
  --model base.en \
  --language en \
  --data-dir %h/.local/share/wyoming/whisper
Restart=on-failure

[Install]
WantedBy=default.target
```

3. Create `wyoming-piper.service` (`~/.config/systemd/user/wyoming-piper.service`):
```ini
[Unit]
Description=Wyoming Piper (TTS)
After=network.target

[Service]
ExecStart=%h/.local/bin/wyoming-piper \
  --uri tcp://127.0.0.1:10200 \
  --voice en_US-lessac-medium \
  --data-dir %h/.local/share/wyoming/piper
Restart=on-failure

[Install]
WantedBy=default.target
```

4. Enable and start:
```bash
systemctl --user daemon-reload
systemctl --user enable --now wyoming-whisper.service wyoming-piper.service
```

### HA Integration & Pipeline Wiring

1. Ensure HA container runs with `--net=host` so localhost Wyoming ports (`10300` and `10200`) are accessible.
2. In HA UI: **Settings** → **Devices & Services** → **Add Integration** → **Wyoming Protocol** (connect to `127.0.0.1:10300` for Whisper, `127.0.0.1:10200` for Piper).
3. Set default Voice Pipeline: **Settings** → **Voice Assistants** → Select **Home Assistant** pipeline → set STT to `stt.faster_whisper` and TTS to `tts.piper`.
4. Headless verification of active pipeline (`~/.home-assistant/config/.storage/assist_pipeline.pipelines`):
```python
import json
with open('~/home-assistant/config/.storage/assist_pipeline.pipelines') as f:
    d = json.load(f)
p = d['data']['items'][0]
assert p['stt_engine'] == 'stt.faster_whisper'
assert p['tts_engine'] == 'tts.piper'
```

---

## 4. Wyoming Custom Conversation Agent Bridge (Hermes / LLM Integration)

To connect Home Assistant voice queries to Hermes Agent (or any custom OpenAI-compatible API) as HA's conversation engine, run a lightweight Wyoming server on port `10400`.

### Protocol & Implementation Blueprint

Wyoming TCP protocol uses **JSON Lines** where binary data/payloads follow the JSON header based on length headers:

```python
async def read_event(reader: asyncio.StreamReader) -> dict | None:
    line = await reader.readline()
    if not line: return None
    event = json.loads(line.decode().strip())
    
    # Read binary data chunk if present
    data_length = event.get("data_length", 0)
    if data_length > 0:
        event["data"] = json.loads(await reader.readexactly(data_length))
        
    # Read binary payload if present
    payload_length = event.get("payload_length", 0)
    if payload_length > 0:
        event["payload"] = await reader.readexactly(payload_length)
    return event

async def write_event(writer: asyncio.StreamWriter, event_type: str, data: dict | None = None):
    event_dict = {"type": event_type}
    data_bytes = b""
    if data:
        data_bytes = json.dumps(data, ensure_ascii=False).encode()
        event_dict["data_length"] = len(data_bytes)
    
    writer.write(json.dumps(event_dict, ensure_ascii=False).encode() + b"\n")
    if data_bytes:
        writer.write(data_bytes)
    await writer.drain()
```

### Critical Wyoming & Voice Assistant Pitfalls

1. **Protocol Framing & Buffer Draining**: `writer.write()` data must be followed by `await writer.drain()`. Without `drain()`, data remains buffered in asyncio and HA will hang waiting for responses.
2. **`data_length` separation**: Event parameters (`text`, `context`, etc.) in Wyoming are sent as a binary JSON block after the main event line if `data_length` is specified. Always check and read `data_length`.
3. **`describe` / `info` schema**: When HA connects to a Wyoming conversation integration, it sends a `describe` event. The bridge must reply with an `info` event containing `conversational` programs or handle specs. Simple boolean flags like `asr: false` break HA's parser.
4. **`transcript` event handling**: HA passes spoken voice input to conversation agents as a `transcript` event (containing `data["text"]`). The bridge calls the LLM endpoint and returns a `transcript` response event.
5. **Wyoming TTS Audio Framing (PCM vs MP3)**: Wyoming TTS protocol streams uncompressed PCM bytes. An `audio-start` header specifies `rate` (e.g., 24000), `width` (sample width in bytes, e.g., 2 for 16-bit), and `channels` (e.g., 1 for mono). Each `audio-chunk` payload MUST contain raw PCM audio. If fetching audio from a cloud API (e.g. OpenRouter / Harper) that returns MP3, decode it to raw PCM (via `ffmpeg` or `pydub`) before sending `audio-chunk` frames. Sending compressed MP3 bytes in PCM chunks causes HA's receiver/proxy to fail.
6. **HA TTS Platform Limitations**: Home Assistant has no built-in `command_line` TTS platform (`platform: command_line` under `tts:` fails with `ModuleNotFoundError: No module named 'homeassistant.components.command_line.tts'`). Always use Wyoming protocol or custom components for external TTS engines.
7. **TTS Symbol Normalization**: Literal local TTS engines (like Piper) read characters literally (`$24.50` as "dollar sign twenty four point fifty", `%` awkwardly, years as "nineteen hundred eighty two"). Fix by:
   - System prompt instructions forcing the LLM to spell out all numbers, currencies, dates, and symbols as spoken English words.
   - Bypassing local TTS for neural TTS models with native text normalization (e.g. OpenRouter `microsoft/mai-voice-2`).
8. **Android Companion App Assistant Volume Channel**: Android separates the "Digital Assistant" audio stream volume from Media/Ringer/Notification volumes. If Assist text appears on screen but no voice audio plays, ensure the phone's Digital Assistant volume slider is turned up.

> **Complete Implementation Reference**: See [`references/wyoming-hermes-bridge-reference.md`](references/wyoming-hermes-bridge-reference.md) for the complete standalone python script implementation of the Wyoming Hermes Bridge.

---

## 5. Camera / NVR / Facial Recognition (Frigate + Double-take + CompreFace)

Local doorbell/camera facial recognition for HA. Identity matching is an embedding problem — do NOT route it through an LLM vision model (it describes faces, it doesn't do 1:N matching, and per-event LLM calls are slow/costly on noisy motion events). Division of labor:

- **Frigate** (NVR + person/face detection) → **Double-take** (glue + MQTT) → **CompreFace** (labeled-face embedding DB, 1:N matching) → MQTT → HA `sensor.double_take_<name>` entities → automations.
- **Hermes** only for the intelligence layer: describing unknown faces, escalation, "who came to the door" queries.

Hardware/version gotchas (verified Aug 2026):
- Doorbell: Reolink Video Doorbell PoE or WiFi (mains-wired). The **battery model has NO RTSP/ONVIF** without Reolink's Home Hub — never recommend it. Amcrest AD410/AD110 is abandoned (last firmware Feb 2021; HA doorbell-press event broke in 2026).
- Double-take: use the `skrashevich/double-take` fork — original `jakowenko` repo is unmaintained. DeepStack is deprecated.
- **AMD gfx1010 (Navi 10, RX 5600 XT/5700 XT) is unsupported by ROCm** — do NOT use the `-rocm` Frigate image. Use VAAPI decode (`ffmpeg.hwaccel_args: preset-vaapi`, env `LIBVA_DRIVER_NAME=radeonsi`, map `/dev/dri/renderD128` — mapping `card0` fails with "No VA display found") + CPU ONNX detection.
- Mosquitto: HA Core (Podman) has no add-on store, so run MQTT as a container, loopback-only (`listener 1883 127.0.0.1`, `allow_anonymous true`).
- Frigate `detectors`/`model` config schema churns between minor versions — copy that block from the docs for the pinned version.

Full build spec (containers, systemd services, configs, HA automations, Hermes webhooks): `~/projects/doorbell-facial-recognition/SPEC.md` (deployment pending as of Aug 2026). Condensed detail: [`references/ha-frigate-facial-recognition.md`](references/ha-frigate-facial-recognition.md).



