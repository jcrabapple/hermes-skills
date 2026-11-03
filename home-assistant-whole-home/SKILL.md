---
name: home-assistant-whole-home
description: Build a fully self-hosted, locally-controlled whole-home smart home with Home Assistant. Covers server hardware, Zigbee/Thread networking, smart lights, door locks, cameras (Frigate + Reolink), local voice assistant (Wyoming pipeline), and smart thermostat. No cloud dependency for daily operation.
version: 1.0.0
category: smart-home
---

# Whole-Home Home Assistant Build Plan

Replace Google Home/Nest ecosystem with a fully self-hosted, locally-controlled smart home. Zero cloud dependency for daily operation. Works during internet outages. No vendor data harvesting.

## Architecture Overview

```
┌─────────────────────────────────────────────────┐
│              Home Assistant OS (HAOS)            │
│        Beelink EQ14 (N150, 16GB, 500GB NVMe)    │
│                                                  │
│  ┌──────────┐ ┌──────────┐ ┌────────────────┐ │
│  │Zigbee2MQTT│ │ Frigate  │ │ Voice Pipeline │ │
│  │+Mosquitto │ │ NVR+Coral│ │ (Wyoming)      │ │
│  └─────┬─────┘ └────┬─────┘ └───────┬────────┘ │
│        │             │               │           │
│  ┌─────┴─────┐ ┌────┴─────┐ ┌──────┴────────┐  │
│  │ZBT-2 USB  │ │Intel QSV │ │Piper/Whisper/ │  │
│  │(Zigbee/   │ │video     │ │openWakeWord/  │  │
│  │ Thread)   │ │decode    │ │S2P            │  │
│  └───────────┘ └──────────┘ └───────────────┘  │
└─────────────────────────────────────────────────┘
         │              │               │
    ┌────┴────┐    ┌────┴────┐    ┌─────┴─────┐
    │ Zigbee  │    │  PoE     │    │   Wi-Fi   │
    │ devices │    │ cameras  │    │ satellites│
    └─────────┘    └──────────┘    └───────────┘
```

## Phase 0: Server & Network Foundation

### Server Hardware
**Primary: Beelink EQ14 (Intel N150, 16GB RAM, 500GB NVMe) — ~$200**
- N150 has Intel Quick Sync for hardware video decode (drops CPU from ~70% to <25% on 4 camera streams)
- 16GB RAM covers HA + Z2M + Frigate + voice pipeline with headroom
- Install HAOS bare metal

**Alternatives:**
- 6+ cameras: GEEKOM IT12 (i5-12450H, 32GB DDR5) — ~$400. Eight cores, Quick Sync.
- Budget: Beelink S12 Pro (N100, 16GB) — ~$150. Same as EQ14 but single NIC.
- Cheapest viable: GMKtec NucBox G3 (N100, 16GB) — ~$140.
- Avoid Raspberry Pi for this build. Voice + Frigate + Z2M needs x86. Pi 5 maxes at 2 cameras with Coral and no voice.

### Why the N150 Over the N100
The N150 is a meaningful step up from the N100 for this build:
- Better Quick Sync video decode headroom (4+ camera streams without breaking a sweat)
- **Intel iGPU has Vulkan compute capability** — llama.cpp can leverage it for local LLM inference. CPU-only LLM on N100 is ~2 tok/s (unusable). With Vulkan on N150: ~50 tok/s prompt processing, 5-12 tok/s token generation. This is the difference between "can't do LLM" and "can run small models for voice."
- Same ~6-10W idle power draw and price range as N100

### AI Accelerator (Camera Detection)
**Google Coral USB Accelerator — ~$35-70**
- 10ms per frame object detection, handles 10+ cameras
- Plug into USB 3.0 port (blue), not USB 2.0
- Alternative: Hailo-8 M.2 (~$70, ~7ms inference) if mini PC has M.2 slot

### Zigbee/Thread Radio
**Home Assistant Connect ZBT-2 — ~$35**
- Official Nabu Casa USB stick, supports Zigbee 3.0 AND Thread
- Works with ZHA, Zigbee2MQTT, and OpenThread Border Router
- Alternative: Sonoff Zigbee 3.0 USB Dongle Plus-E (~$20)

**ZHA vs Zigbee2MQTT decision:**
- ZHA: Built into HA, zero extra setup, fine for most users
- Zigbee2MQTT: Larger device database (4,000+ devices), more config options, better for mixed brands. Requires Mosquitto MQTT broker. **Recommended for whole-home builds.**

### Network
**TP-Link TL-SG108PE 8-port managed PoE+ switch — ~$70**
- 4 PoE+ ports for cameras (one cable = power + data)
- Managed switch for VLAN segmentation
- 5+ cameras: get a 16-port PoE switch

**IoT VLAN isolation:** Put smart devices on a separate VLAN with outbound firewall rules blocking internet for devices that don't need it. HA talks locally.

### Remote Access
- **Nabu Casa Cloud — $6.50/month:** Easiest, supports HA development, no port forwarding
- **Tailscale (free) or WireGuard (self-hosted):** VPN tunnel, access HA as if local

---

## Phase 1: Smart Lighting (Zigbee)

### Coordinator Setup
1. Plug in ZBT-2 USB stick
2. Install Zigbee2MQTT add-on + Mosquitto MQTT broker add-on
3. Pair devices through Z2M web UI (Settings → Devices & Services → Zigbee2MQTT)

### Bulb Recommendations

| Use Case | Bulb | Price | Notes |
|---|---|---|---|
| Best overall (color) | Philips Hue White & Color A19 | $50/ea | Zigbee + Matter + BT. Pair directly to Z2M, no Hue Bridge. Best dimming/color. |
| Best value (color) | innr RB 285 C | $25/ea | Full RGBWW, 800lm, solid Z2M support |
| Best budget (white) | IKEA TRÅDFRI E26 | $8-12/ea | White spectrum 2200K-4000K, pairs directly |
| Budget color bulk | GLEDOPTO GL-B-008P | $10/ea | AliExpress, good for outdoor |

### Strategy
- Critical rooms (living room, bedroom): Philips Hue color
- Everyday rooms (hallways, kitchen, office): IKEA TRÅDFRI white spectrum
- Budget color accents: innr RB 285 C
- Outdoor: GLEDOPTO or weather-rated Hue

### Smart Switches (Alternative to Bulbs)
Sonoff ZBMINI or Shelly Zigbee relays behind existing wall switches. Keeps bulbs dumb, switches smart. Better for rooms where you just want on/off/dimming.

### Installation Notes
- All bulbs pair directly to Z2M coordinator. No Hue Bridge, no IKEA Hub, no cloud.
- Mains-powered Zigbee bulbs act as mesh routers. More bulbs = stronger mesh.
- Thick walls kill 2.4GHz. Add mains-powered plugs/bulbs as routers between far devices.
- Wall switches: consider smart switches or wireless remotes. Physical switch kills smart bulb.

### Step-by-Step
1. In HAOS, install Zigbee2MQTT and Mosquitto MQTT broker add-ons
2. Start Mosquitto first, then Zigbee2MQTT
3. Open Z2M web UI, permit join
4. Power on bulb near coordinator, wait for pairing
5. Rename device, assign to room
6. Repeat, moving outward to build mesh
7. Build HA dashboard with lights grouped by room

---

## Phase 2: Smart Door Locks

### Recommendation: Nuki Smart Lock Ultra (Matter over Thread) — ~$300
- Certified "Works with Home Assistant"
- Matter-over-Thread, fully local after setup
- No cloud account required (use app for calibration, delete after)
- Remote access via HA Cloud or Tailscale

### Alternative: Aqara Smart Lock U400/U500 — ~$250-300
- Matter over Thread, IP65 weather rated
- Apple Home Key support
- Works with HA via Matter integration

### Setup Steps
1. Install lock per manufacturer instructions
2. Use manufacturer app (Nuki/Aqara) to calibrate and activate Matter
3. In HA: Settings → Devices & Services → Add Integration → Matter → Commission new device
4. **CRITICAL:** Commission through HA's Matter integration, NOT through Apple Home or Google Home
5. Delete manufacturer app
6. Test lock/unlock, battery level, door state

### Automation Ideas
- Auto-lock when door closed 2 min + everyone home
- Unlock when phone enters home zone (geofence)
- Notify on door left open > 5 min
- Lock all doors at 11 PM ("goodnight" routine)

---

## Phase 3: Cameras & NVR (Frigate + Reolink)

### Cameras: Reolink RLC-810A (or RLC-820A for 4K) — ~$50-80 each
- PoE (power + data, one cable)
- RTSP stream (local, no cloud account)
- H.264, works perfectly with Frigate
- IP66 weatherproof, IR night vision
- Block internet access entirely — camera still works
- SD card for local recording backup

**Doorbell:** Reolink Video Doorbell PoE — ~$100. RTSP + ONVIF, two-way audio.

### Architecture
```
Reolink Camera → RTSP → Frigate (go2rtc) →
  → Intel Quick Sync (video decode)
  → Coral TPU (object detection: person/car/animal)
  → MQTT → Home Assistant (sensors, notifications)
  → recordings → NVMe storage
```

### Frigate Configuration
1. Install Frigate add-on in HAOS (or Docker container if separate host)
2. Install Frigate HACS integration in HA
3. Configure go2rtc streams (middleware stabilizes Reolink's flaky RTSP)
4. Use camera **substream** (640x480/720p) for detection — NOT 4K mainstream
5. Use **mainstream** (1080p/4K) only for recording
6. Enable Intel Quick Sync: `hwaccel_args: preset-intel-qsv-h264`
7. Set `shm_size`: 128MB for 2-4 cameras, 256MB for 5+
8. Map Coral USB device: `/dev/bus/usb` to container

### Sample Frigate Config
```yaml
mqtt:
  host: 192.168.1.x  # HA IP
  user: frigate
  password: <password>

detectors:
  coral:
    type: edgetpu
    device: usb

ffmpeg:
  hwaccel_args: preset-intel-qsv-h264

go2rtc:
  streams:
    front_main:
      - "rtsp://user:pass@192.168.1.50:554/h264Preview_01_main"
      - "ffmpeg:front_main#video=copy#audio=copy#audio=aac"
    front_sub:
      - "rtsp://user:pass@192.168.1.50:554/h264Preview_01_sub"
    back_main:
      - "rtsp://user:pass@192.168.1.51:554/h264Preview_01_main"
    back_sub:
      - "rtsp://user:pass@192.168.1.51:554/h264Preview_01_sub"

cameras:
  front_door:
    ffmpeg:
      inputs:
        - path: "rtsp://127.0.0.1:8554/front_main"
          input_args: preset-rtsp-restream
          roles: [record]
        - path: "rtsp://127.0.0.1:8554/front_sub"
          input_args: preset-rtsp-restream
          roles: [detect]
    detect:
      enabled: true
      width: 640
      height: 480
      fps: 5
    record:
      enabled: true
      retain:
        days: 3
  back_yard:
    ffmpeg:
      inputs:
        - path: "rtsp://127.0.0.1:8554/back_main"
          input_args: preset-rtsp-restream
          roles: [record]
        - path: "rtsp://127.0.0.1:8554/back_sub"
          input_args: preset-rtsp-restream
          roles: [detect]
    detect:
      enabled: true
      width: 640
      height: 480
      fps: 5
    record:
      enabled: true
      retain:
        days: 3
```

### Step-by-Step
1. Run Cat6 to camera locations (or hire low-voltage electrician)
2. Mount cameras, connect to PoE switch
3. Find camera IPs (Reolink client or router DHCP table)
4. Set camera to H.264 (not H.265) for Frigate compatibility
5. Create RTSP credentials on each camera
6. Configure Frigate with go2rtc streams
7. Add Coral USB, configure detector
8. Install Frigate HACS integration in HA
9. Test detection: walk in front of camera, check HA binary sensor
10. Set up notification automations

### Automation Ideas
- Person detected at front door at night → turn on porch lights + phone notification with snapshot
- Package detected → notification
- Motion in backyard after midnight → high-priority alert
- Person at doorbell → announce on voice satellites + phone notification

---

## Phase 4: Voice Assistant (Wyoming Pipeline + ESP32 Satellites)

Direct replacement for Google Home / Nest Mini.

### Backend: Wyoming Protocol (runs on HAOS)
All processing stays local. No audio leaves your network.

| Component | Purpose | Notes |
|---|---|---|
| Speech-to-Phrase | STT (primary) | Custom for HA. Knows entity names, rooms, automations. 150ms latency on N150. |
| Whisper | STT (fallback) | General transcription. Slower but handles arbitrary speech. |
| Piper | TTS | Local. Voice: `en_US-lessac-medium` is most natural free option. |
| openWakeWord | Wake word | Train custom wake words. Default: "ok nabu". Can train "hey home". |
| HA Conversation Agent | Intent parsing | Maps "turn off living room lights" to entity. Extensible with LLM. |

### Setup Steps
1. Install add-ons: Whisper, Piper, openWakeWord, Speech-to-Phrase
2. Start add-ons, wait for models to download
3. Settings → Voice Assistants → Add assistant
4. Configure pipeline:
   - Wake word: openWakeWord (choose wake word)
   - STT: Speech-to-Phrase (primary), Whisper (fallback)
   - TTS: Piper (select voice)
   - Conversation agent: HA built-in
5. Test in HA web UI before deploying hardware

### Optional LLM Enhancement

For complex queries ("is the front door locked?", "what's the temperature upstairs?"), connect HA's conversation agent to a local LLM. There are three tiers of hardware for this:

#### Tier 1: No LLM (Just the Built-in Intent Engine)
The HA built-in conversation agent handles standard device control ("turn on the kitchen lights", "set thermostat to 70") with zero model and near-instant response. If you only want smart home voice control, you don't need an LLM at all. End-to-end latency: ~1-2 seconds. Faster than Google Home for device commands.

#### Tier 2: Local LLM on the N150 (Vulkan Acceleration) — Free (Same Hardware)
The N150's integrated GPU has real Vulkan compute capability that llama.cpp can leverage. The jump from CPU-only to Vulkan is transformative:
- CPU-only LLM: ~2 tok/s (unusable for voice)
- CPU + Vulkan iGPU: ~50 tok/s prompt processing, 5-12 tok/s token generation

**Models that work well on N150 with Vulkan:**
- **Qwen3-4B**: ~30 tok/s PP, ~5 tok/s TG. Good for home automation intents.
- **LFM2-8B**: ~28 tok/s PP, ~12 tok/s TG. Better for spoken responses.
- **llama3.2:3b**: 4-8 tok/s on N100 (CPU only would be similar). Lighter model.

**Real-world latency:** 4-8 seconds for LLM responses. Warm cached requests: 2-3 seconds. Usable for voice but not snappy. Good enough for "is the front door locked?" but family members will notice the pause.

**Setup:**
1. Install llama.cpp (PrismML fork or mainline with Vulkan backend) as a systemd service on the N150
2. Or install Ollama with Vulkan enabled
3. Connect via HA's OpenAI-compatible integration or `hass-ollama-conversation` HACS integration
4. Run a 3B-4B model (Qwen3-4B recommended)
5. Each model needs ~2-4GB RAM. With 16GB, you can run two small models simultaneously for task routing (e.g., LFM2 for analysis, Gemma for spoken responses).

**Use the async cached pattern:** Instead of waiting for the LLM to respond in real-time during a voice interaction, use HA automations to pre-generate responses (e.g., morning briefing text) and cache them. The voice assistant speaks the cached response instantly. The N150 is genuinely capable for this pattern.

#### Tier 3: Dedicated GPU Box (Sub-second LLM) — ~$400-550
If you want conversational LLM responses that feel like a real assistant (sub-second), you need a discrete GPU. Two-box approach:

**Box 1: HA server** — Beelink EQ14 ($200). Runs HA, Z2M, Frigate, Wyoming voice pipeline.
**Box 2: GPU inference box** — Cheap office PC (Dell OptiPlex, HP EliteDesk) with PCIe x16 slot + used **NVIDIA RTX 3060 12GB** (~$200-250 on eBay).

On the RTX 3060:
- **llama3.2:3b**: 30+ tok/s, responds in ~1 second
- **Qwen 2.5 3B**: similar, excellent for home automation context
- **8B models**: usable but noticeably slower
- **12GB VRAM** is important — gives headroom to run both Whisper STT AND the LLM on the same GPU simultaneously

**Real-world latency:** Warm HA requests averaging 1.7-2.2 seconds end-to-end. This is the ballpark where it feels like a real voice assistant.

**Setup:**
1. Install Ollama on the GPU box (Linux, any distro)
2. Pull `llama3.2:3b` or `qwen2.5:3b`
3. In HA: install Ollama integration (Settings → Devices & Services → Add → Ollama)
4. Point to GPU box IP:11434
5. Pick model, enable "Assist" so it can control devices
6. Switch voice pipeline conversation agent from "Home Assistant" to Ollama agent

**GPU buying tips:**
- Used RTX 3060 12GB is the sweet spot (~$200-250 on eBay)
- Avoid 8GB VRAM cards — can't run Whisper + LLM simultaneously
- No NVIDIA GPU needed if you skip the LLM. The Coral TPU handles camera detection, and the N150 handles everything else.
- AMD GPUs work with llama.cpp but NVIDIA has better software ecosystem (CUDA, TensorRT)

#### LLM Model Selection Summary

| Model | Size | N150 (Vulkan) | RTX 3060 | Best For |
|---|---|---|---|---|
| llama3.2:3b | 3B | 4-8 tok/s | 30+ tok/s | General purpose, good intents |
| qwen2.5:3b | 3B | 4-8 tok/s | 30+ tok/s | Home automation, strong reasoning |
| Qwen3-4B | 4B | ~5 tok/s TG | fast | Good balance of speed/quality |
| LFM2-8B | 8B | ~12 tok/s TG | very fast | Spoken responses, analysis |
| Gemma 4 QAT | var | varies | fast | Spoken responses ( optimized) |

#### When to Upgrade from Tier 1 to Tier 2/3
- **Stay at Tier 1** if you only want device control. The built-in intent engine is fast and reliable.
- **Move to Tier 2** (Vulkan on N150) if you want natural language queries and can tolerate 4-8 second response times. Free, same hardware.
- **Move to Tier 3** (dedicated GPU) if you want conversational LLM responses under 2 seconds and you're ready to add a second machine.

### Hardware Satellites (Nest Mini Replacements)

| Option | Price | Best For | Notes |
|---|---|---|---|
| M5Stack ATOM Echo (ESP32-S3) | ~$13/ea | Small rooms (bathroom, hallway) | Flash via web installer. On-device wake word. Small speaker. |
| ESP32-S3-BOX-3 | ~$60/ea | Main rooms (living room, kitchen, bedroom) | Better speaker, touchscreen. Check ESPHome issue tracker before updating. |
| Linux Voice Assistant (Pi Zero 2W/Pi 4 + USB mic/speaker) | ~$80-120/ea | Best audio quality | HA's newest platform (2025+). Multiple wake words. More setup. |

### Satellite Setup (M5Stack ATOM Echo)
1. Go to https://web.esphome.io in Chrome/Edge
2. Plug ATOM Echo via USB-C to computer
3. Select correct USB serial port
4. Choose "ESP32-S3-BOX" or "ATOM Echo" config
5. Install Voice Assistant firmware
6. Connect to 2.4 GHz Wi-Fi when prompted
7. "Add to Home Assistant" link appears
8. Assign to room, test voice command

### Local vs Google Home Comparison

| Feature | Local (Wyoming) | Google Home |
|---|---|---|
| Privacy | Everything local | Audio to Google servers |
| Latency | ~150ms | 1-2 sec |
| Offline | Yes | No |
| Wake word | Custom | "Hey Google" only |
| Smart home control | 3,000+ HA integrations | Google ecosystem |
| General knowledge | Basic (improved with LLM) | Excellent |
| Music streaming | Limited | Full |

**Trade-off:** Faster and more private for smart home control. Worse at general knowledge. Set family expectations. LLM backend improves conversational ability.

### Strategy
- Start with ONE satellite. Get pipeline working end-to-end.
- Living room, kitchen, bedroom: ESP32-S3-BOX-3 or Linux Voice Assistant
- Bathrooms, hallways, garage: M5Stack ATOM Echo
- Deploy more after first one is solid

---


## Extended Reference

Load `references/extended-reference.md` when the task requires any of these advanced or less-common topics:

- Phase 5: Smart Thermostat
- Phase 6: Automations & Dashboard
- Bill of Materials & Budget
- Implementation Order
- Pitfalls & Gotchas

Keep the common operational path in this file; use the reference for the detailed continuation.
