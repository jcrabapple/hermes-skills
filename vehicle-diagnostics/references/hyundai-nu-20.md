# 2017+ Hyundai Elantra 2.0 (Nu MPI Atkinson) — Moxie's car

## Known defects

- **Ignition coils fail young and intermittently.** Hyundai TSB 20-FL-001H (NHTSA PDF: https://static.nhtsa.gov/odi/tsbs/2020/MC-10172218-0001.pdf) covers P0300-P0304 misfires: ECM update (Event #583) + coil inspection/replacement. Replacement coil part number 27300-2E601 (updated shaft design); older-style coils with WHITE or BLUE top marks are the bad ones, GREEN/GREY are keepers.
- Coils often fail WITHOUT setting a code — read live misfire counters while the symptom is present, and re-check pending codes (2-trip detection loses data on key-off).
- Stock plugs are Yura ELR9IQP9+ (Hyundai 18867-09095) and are widely regarded as poor; forum consensus prefers NGK SILZKR7B11 (9723), Denso 3461, or Autolite XP5702.
- Nu engine consumes oil between changes — check the dipstick as a free diagnostic when low-speed stalling shows up without codes.

## Symptoms map

- Shaking under acceleration + rough idle + fluctuating RPM + intermittent stall → misfire: plugs (if near 105k interval) then coils.
- CEL solid, comes and goes → intermittent misfire crossing the ECU threshold; not the flash-mode cat-protection state.

## Maintenance facts

- Spark plugs: 105,000 mile interval (owner's manual), iridium.
- Plug gap: FSM spec 0.0314-0.0354" for the Atkinson 2.0. NGK SILZKR7B11 ships ~0.043" (Paul's guide says leave it); Autolite XP5702 / Denso 3461 ship 0.044" and forum practice is to re-gap to ~0.032. Verify against the FSM for the VIN.
- Plug torque: 11-18 lb-ft. Coil bolts: 10mm, snug only (cracking risk).
- Plug costs: NGK ~$12-16 each, ~$45-60/set. Shop job $270-450 (RepairPal $267-324; dealer plugs markup is ~2.5x retail). DIY: engine cover bolt (10mm), 4 coil connectors w/ grey locking tabs, 5/8" plug socket taped to extension, 30-45 min.

## DIY references (verified)

- Photo guide: https://www.paulstravelpictures.com/2017-2020-Hyundai-Elantra-Engine-Spark-Plugs-Replacement-Guide/
- Video: https://www.1aauto.com/how-to-replace-spark-plugs-2017-2020-hyundai-elantra/video/69851 (coil boots: /video/69854)
- Free FSM online: hemanual.org

## Vehicle record (Moxie's car)

- 2017 Hyundai Elantra SE, 2.0L Nu MPI, Ulsan-built, VIN KMHD74LF4HU337369, ~104k mi (Sept 2026).
- 2026-09-24: misfire/stalling diagnosed as worn plugs (NGK 9723, due at 105k) + defective coils (TSB 20-FL-001H; WHITE/BLUE top-mark coils).
- Oil found very low with no visible leak: the engine burns oil. Jason was warned about Nu oil-starvation / rod-bearing failure; keep oil checks in every follow-up.
- Open item: recall check by VIN at hyundaiusa.com (pending as of 2026-09-24).
