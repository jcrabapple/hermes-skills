# Jason's Android devices

| Model | What | Transport | Notes |
|---|---|---|---|
| SM-S948U1 (Galaxy S26) | Jason's phone | `adb-R3GYC0JQK7T-Ay50LO._adb-tls-connect._tcp` (ADB-over-TLS mDNS) | Wireless ADB gateway also exposed on port 9325, but the TLS-mDNS transport is the one that shows up as `device` |
| sdk_gphone64_x86_64 | Emulator (test_api36) | `emulator-5554` | API 36 — use for testing APKs that require a newer SDK than the TV device |
| Google TV Streamer | Living-room TV | `192.168.1.5:5555` | API 34 — reject APKs whose minSdk exceeds 34; this device looks like the "normal" IP transport and gets picked by mistake |
| Chromecast w/ Google TV 4K (sabrina) | Basement TV 2 | mDNS TLS via `adb mdns services`; port changes after every reboot | Wireless debugging turns itself off after each reboot — ask the user to re-enable it (Settings → System → Developer options) before reconnecting. Same LAN has another TLS peer (the phone) — match by serial prefix, not just IP. |

- `localhost:9325` (ohmypi-gateway wireless ADB) frequently shows `offline` or refuses connect even when the phone is fine over the mDNS transport.
