# Extended Reference: Phase 5: Smart Thermostat

This file contains detailed material moved from `SKILL.md` for progressive disclosure. Load it when the task needs one of the sections listed below.

## Phase 5: Smart Thermostat

### Recommendation: Honeywell Home X2S (Matter) — ~$80
- Matter certified, works locally with HA via Matter
- ENERGY STAR, 5-1-1/5-2/7-day scheduling
- Auto-away, filter reminders
- Commission through HA Matter integration for pure local control

### Alternative: ecobee Smart Thermostat Premium — ~$250
- Broader ecosystem (HomeKit native, Alexa, Google)
- Built-in air quality sensor
- Remote room sensors for zone control
- HA integration via native ecobee integration (not Matter)
- Slightly more cloud-tied; cloud features can be disabled

### Existing Nest Options
- **NoLongerEvil Thermostat:** Open-source firmware for Nest Gen 1/2. Replaces cloud dependency, connects to HA via MQTT. Self-hosted. Works but it's a hack.
- **Starling Home Hub:** Discontinued. Was Nest → HomeKit/HA bridge. Not for new installs.

### Setup (Honeywell X2S)
1. Install thermostat (C-wire required for most homes)
2. **CRITICAL:** Commission via HA Matter integration, NOT Google/Apple Home
3. Settings → Devices & Services → Add → Matter → Commission new device
4. Configure climate entity in dashboard
5. Build automations

### Automation Ideas
- Geofence: all phones leave → away temp
- Door/window open > 5 min → pause HVAC
- Time-based scheduling (morning/day/evening/night)
- Occupancy-based (motion sensors or voice activity)
- Camera: someone approaching front door → pre-condition house

### C-wire
Most smart thermostats need a C-wire (common wire) for power. If existing wiring has none:
- venstar Add-a-Wire adapter (~$25)
- Run new wire

---

## Phase 6: Automations & Dashboard

### Key Automations

**Goodnight Routine (voice command or button):**
1. Lock all doors
2. Turn off all lights (fade 30s)
3. Thermostat to sleep temp
4. Arm camera notifications
5. Voice satellites to do-not-disturb

**Away Mode (geofence or manual):**
1. Lock all doors
2. Turn off all lights
3. Thermostat to away temp
4. Enable Frigate notifications all zones
5. Random light simulation (realistic on/off intervals)

**Doorbell Press:**
1. Phone notification with snapshot
2. Announce "Someone is at the door" on voice satellites
3. Turn on porch light if dark (sun elevation < 0)
4. Voice command "unlock for guest" within 30s → unlock

**Motion-Activated Lighting:**
1. Aqara P1 motion sensors ($30) in hallways/stairs
2. Motion + sun below horizon → lights at 30%
3. No motion 3 min → fade off
4. Different behavior by time of day

### Dashboard
Build Lovelace dashboard with:
- All lights grouped by room
- Lock status (front, back, garage)
- Camera feeds (Frigate live view)
- Thermostat controls
- Voice satellite status
- Quick action buttons ("Goodnight", "Away", "Doorbell mute")

### Phone App
Install **HA Companion App** (iOS/Android) for all family members:
- Push notifications (doorbell, lock alerts, camera detections)
- Location tracking for geofence
- Home screen widgets
- Built-in voice assistant button (uses phone mic → HA pipeline)

---

## Bill of Materials & Budget

### Infrastructure
| Item | Price | Qty | Subtotal |
|---|---|---|---|
| Beelink EQ14 (N150, 16GB, 500GB NVMe) | $200 | 1 | $200 |
| Google Coral USB Accelerator | $60 | 1 | $60 |
| HA Connect ZBT-2 (Zigbee/Thread) | $35 | 1 | $35 |
| TP-Link TL-SG108PE 8-port PoE+ switch | $70 | 1 | $70 |
| Cat6 cable (100ft) + RJ45 ends | $40 | 1 | $40 |
| **Subtotal** | | | **$405** |

### Smart Lights (15-bulb example)
| Item | Price | Qty | Subtotal |
|---|---|---|---|
| Philips Hue White & Color A19 | $50 | 4 | $200 |
| IKEA TRÅDFRI White Spectrum E26 | $10 | 8 | $80 |
| innr RB 285 C (color) | $25 | 3 | $75 |
| Aqara P1 motion sensors | $30 | 4 | $120 |
| **Subtotal** | | | **$475** |

### Smart Lock
| Item | Price | Qty | Subtotal |
|---|---|---|---|
| Nuki Smart Lock Ultra | $300 | 1 | $300 |
| **Subtotal** | | | **$300** |

### Cameras
| Item | Price | Qty | Subtotal |
|---|---|---|---|
| Reolink RLC-810A (or 820A 4K) | $60 | 4 | $240 |
| Reolink Video Doorbell PoE | $100 | 1 | $100 |
| **Subtotal** | | | **$340** |

### Voice Satellites
| Item | Price | Qty | Subtotal |
|---|---|---|---|
| ESP32-S3-BOX-3 | $60 | 3 | $180 |
| M5Stack ATOM Echo | $13 | 3 | $39 |
| **Subtotal** | | | **$219** |

### Thermostat
| Item | Price | Qty | Subtotal |
|---|---|---|---|
| Honeywell Home X2S (Matter) | $80 | 1 | $80 |
| **Subtotal** | | | **$80** |

### Grand Total: ~$1,819

---

## Implementation Order

### Weekend 1: Foundation
1. Flash HAOS to USB, boot Beelink EQ14, initial config
2. Install add-ons: Mosquitto MQTT, Zigbee2MQTT, File Editor
3. Plug in ZBT-2, configure Z2M
4. Pair first lights, verify control
5. Build basic dashboard

### Weekend 2: Cameras + NVR
1. Run Cat6 to camera locations
2. Mount cameras, connect PoE switch
3. Configure Frigate with go2rtc, test RTSP streams
4. Add Coral USB, configure detector
5. Install Frigate HACS integration
6. Set up notification automations

### Weekend 3: Voice Assistant
1. Install Whisper, Piper, openWakeWord, Speech-to-Phrase add-ons
2. Configure voice pipeline
3. Flash first ESP32 satellite via web installer
4. Test end-to-end: wake word → command → response
5. Deploy remaining satellites

### Weekend 4: Lock + Thermostat + Automations
1. Install smart lock, calibrate
2. Commission lock via HA Matter
3. Install thermostat, commission via Matter
4. Build key automations (goodnight, away, doorbell, motion lights)
5. Configure phone companion apps
6. Build Lovelace dashboard

### Ongoing
- Add devices incrementally
- Tune Frigate zones and confidence thresholds over first month
- Train custom wake words
- Consider: smart garage door controller, water leak sensors, smoke detector integration, energy monitoring (Shelly EM)

---

## Pitfalls & Gotchas

1. **Zigbee range:** ZBT-2 has good range, but thick walls kill 2.4GHz. Add mains-powered bulbs/plugs as mesh routers between far devices and coordinator.

2. **Reolink RTSP stability:** Always use go2rtc as middleware. Direct RTSP to Frigate drops frames and causes detection instability.

3. **Coral USB on N100/N150:** Plug into USB 3.0 port (blue), not USB 2.0. Some N100 mini PCs share USB bandwidth between ports. Try different ports if detection lags.

4. **Voice assistant expectations:** Not Google Assistant. Faster for smart home, worse for general knowledge. Set family expectations. LLM backend improves this.

5. **Matter commissioning:** ALWAYS commission through HA's Matter integration, not Apple Home or Google Home. Commissioning through vendor app ties device to their ecosystem.

6. **Thread needs IPv6 multicast:** If using IoT VLAN, ensure router has IPv6 enabled with proper multicast configuration, or Thread devices won't join.

7. **Thermostat C-wire:** Most smart thermostats need C-wire. If missing, use venstar Add-a-Wire (~$25) or run new wire.

8. **Camera SD card:** Reolink supports up to 256GB. For longer retention, use Reolink NVR or let Frigate record to NVMe.

9. **Family adoption:** HA Companion App is the key interface. Invest time in dashboard and notifications. If not as easy as Google Home, adoption fails.

10. **Power loss:** HAOS on mini PC boots on power restore. Locks run on batteries. Put PoE switch on UPS for camera coverage during outages.

11. **H.264 vs H.265:** Set Reolink cameras to H.264 for Frigate compatibility. H.265 requires ffmpeg 8.0+ and `http-flv-enhanced` format. Stick with H.264 unless you need storage savings.

12. **ESP32-S3-BOX-3 boot loops:** Some users report boot loop issues after HA updates. Check ESPHome GitHub issue tracker before updating.

13. **Z2M vs ZHA switching:** If you start with ZHA and want to switch to Z2M later, you must re-pair ALL devices. Pick Z2M from the start for whole-home builds.

14. **PoE switch bandwidth:** 8-port PoE+ switches often have limited total PoE budget (e.g., 60W). Check that your total camera power draw fits within the budget. Cameras typically draw 5-10W each.
