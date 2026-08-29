# HA Local Facial Recognition — Frigate + Double-take + CompreFace

Knowledge bank condensed from the build spec at `~/projects/doorbell-facial-recognition/SPEC.md`
(created Aug 2026, deployment pending). Design-level guidance, not a deployment log.

## Stack (all Podman containers, `--network host`, systemd user services)

| Component | Image | Port | Role |
|---|---|---|---|
| Mosquitto | `docker.io/eclipse-mosquitto:2` | 1883 (loopback) | MQTT glue |
| Frigate | `ghcr.io/blakeblackshear/frigate:stable` (0.16.x) | 8971 UI, 5000 internal API | NVR, person/face detection |
| Double-take | `docker.io/skrashevich/double-take:latest` | 3000 | glue + training UI |
| CompreFace | `exadel/compreface:1.2.0` (single image) | 8000 API, 8001 admin | labeled-face DB, 1:N matching |

HA Core (Podman) has no add-on store → MQTT must be a separate container. CompreFace
alternative: official multi-container `docker-compose.yml` via `podman-compose`
(`-core` / `-admin` / `-detection` / `-recognition` images) if the single image misbehaves.

## Architecture rule (the reason this isn't an LLM job)

Face recognition = face embeddings + cosine-similarity against a labeled DB. LLM vision
models describe faces; they don't do reliable 1:N identity matching, and calling one per
motion event is slow + costs money on a noisy signal. Keep Hermes OUT of the recognition
loop. Hermes earns its place on:
- Unknown-face description ("black hoodie, carrying a box") — a vision model IS good at this.
- Escalation (unknown face at 2am → different channel/priority).
- Natural-language queries over event history ("who came to the door today?").

## Doorbell hardware

- **Reolink Video Doorbell PoE or WiFi** (mains 16-24V chime wiring). RTSP main
  `h264Preview_01_main`, sub `h264Preview_01_sub`.
- **Reolink battery doorbell: no RTSP/ONVIF without the Home Hub — not local-first, skip.**
- **Amcrest AD410/AD110: abandoned in place** (last firmware Feb 2021; HA doorbell-press
  event broken, open HA issue 2026). Not a new-build option even used.

## AMD GPU (Navi 10 / gfx1010 — the box this profile runs on)

- ROCm dropped gfx1010 → `frigate:stable-rocm` will not work. Don't chase it.
- Correct config: `ffmpeg.hwaccel_args: preset-vaapi`, env `LIBVA_DRIVER_NAME=radeonsi`,
  device map `/dev/dri/renderD128:/dev/dri/renderD128`. Mapping only `card0` fails with
  `No VA display found for device /dev/dri/renderD128`.
- Detection: CPU ONNX (`detectors: onnx: type: onnx`) — 16 cores handles 1-2 cameras at
  5 fps detect. Coral/GPU only needed for many cameras.
- Frigate `detectors`/`model` block schema churns between minor versions — copy from
  https://docs.frigate.video for the pinned version, not from memory.

## Config skeletons (abridged; full versions in the build spec)

Frigate:
```yaml
mqtt:
  host: 127.0.0.1
  port: 1883
ffmpeg:
  hwaccel_args: preset-vaapi
cameras:
  front_door:
    ffmpeg:
      inputs:
        - path: rtsp://<user>:<pass>@<IP>:554/h264Preview_01_main
          roles: [record]
        - path: rtsp://<user>:<pass>@<IP>:554/h264Preview_01_sub
          roles: [detect]
    detect: { width: 1280, height: 720, fps: 5 }
    objects: { track: [person] }
    snapshots: { enabled: true }
    record: { enabled: true, retain: { days: 7 } }
```

Double-take (`~/.double-take/config/config.yml`):
```yaml
mqtt:
  host: 127.0.0.1
  topics: { frigate: frigate/events, homeassistant: homeassistant,
            matches: double-take/matches, cameras: double-take/cameras }
frigate:
  url: http://127.0.0.1:5000
  update_sub_labels: true
  cameras: [front_door]
detect:
  match: { save: true, confidence: 60, min_area: 3000 }
  unknown: { save: true, confidence: 40, min_area: 0 }
detectors:
  compreface:
    url: http://127.0.0.1:8000
    key: <COMPREFACE_API_KEY>
    det_prob_threshold: 0.85
    opencv_face_required: true
```

## HA side

- MQTT integration → `127.0.0.1:1883` → MQTT discovery auto-creates
  `sensor.double_take_<name>` + `sensor.double_take_unknown`.
- **Known person**: pure HA automation → `notify.mobile_app_<phone>` with snapshot image.
  Sub-second, no Hermes.
- **Unknown person**: HA automation → Hermes webhook (full agent run, snapshot URL in
  payload → vision-describe → escalate).

## Hermes webhooks

- Enable the webhook platform on the DEFAULT profile gateway (NOT the lean `voice` profile —
  messaging disabled there).
- Port: 8644 was already occupied on this host (another node service) — use 8646.
- Recognized face → `--deliver-only` (verbatim push, zero LLM cost). Unknown face → agent run.
- To let Hermes push to the HA companion app directly, add the `homeassistant` toolset to
  the default profile.

## Pitfalls

- `:Z` SELinux flag required on every bind mount (Aurora/Fedora).
- Frigate port 5000 is unauthenticated; with host networking it's LAN-reachable — firewall
  it or accept it, don't expose past the router.
- Increase Frigate's MQTT snapshot size for better recognition crops.
- Tune Double-take `match.confidence` (start ~60) / `unknown` (~40) over the first week —
  too low = false IDs, too high = missed faces.
- All consumers use host networking → Mosquitto can bind 1883 to 127.0.0.1 only.
