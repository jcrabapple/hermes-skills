# Electric Vehicles (EVs) & NACS Research Guide (2026)

## Overview
When researching electric vehicles, especially regarding charging infrastructure, range, and reliability, standard marketing claims and EPA range figures can be misleading. This reference outlines the specific sources, evaluation criteria, and technical nuances for EV deep research.

---

## 1. Key Evaluation Metrics & Sources

| Metric | Primary Source | What to Look For |
|--------|----------------|------------------|
| **Real-World Range** | Edmunds EV Range Test, Axis Intelligence Range Delta Index | Real-world highway/mixed driving distance vs EPA estimate. Note delta % (e.g. Taycan +59%, Lucid -1.6%, Tesla -2%). |
| **Charging Speed & Curves** | MotorTrend instrumented fast-charge tests, Out of Spec Reviews | 10-80% charge time (minutes), peak kW vs sustained kW curve across state-of-charge. |
| **Reliability** | Consumer Reports Annual Auto Surveys | Predicted reliability & problem areas. Note platform-wide issues (e.g. Hyundai/Kia ICCU failures, GM Ultium software/charging bugs). |
| **Owner Satisfaction** | J.D. Power U.S. Electric Vehicle Experience (EVX) Ownership Study | First-year owner satisfaction, public charging satisfaction, repurchasing intent %. |
| **Safety** | IIHS (Insurance Institute for Highway Safety) | Top Safety Pick / Top Safety Pick+ ratings, updated moderate overlap front test (rear passenger protection), pedestrian crash prevention. |

---

## 2. NACS (Tesla Supercharger) Access Landscape

As of mid-2026, North American EV automakers are transitioning to SAE J3400 (NACS):

1. **Native NACS Port (Direct Plug-In):**
   - 2025+ Hyundai (Ioniq 5/6/9), 2025+ Kia (EV6/EV9), Genesis
   - 2025+ Rivian (R1T/R1S), 2026+ Rivian (R2)
   - 2026+ GM (Cadillac Optiq), 2026+ Nissan Leaf, Toyota, Subaru, Lexus, Mercedes CLA, Lucid Gravity, BMW i5

2. **Adapter Required (CCS1 → NACS):**
   - Ford (Mustang Mach-E, F-150 Lightning) — ~$200 adapter
   - GM (Equinox EV, Blazer EV, Lyriq, Silverado EV) — ~$225 adapter
   - BMW, Mercedes-Benz, Volvo, Polestar, VW Group (ID.4, Buzz, Porsche Taycan, Macan EV)

3. **Incompatible / No Access Path:**
   - Legacy CHAdeMO (pre-2026 Nissan Leaf)
   - Selected unapproved models (Audi Q4 e-tron, VinFast VF 8)

---

## 3. Crucial Technical Pitfall: 800V Architecture on 400V/500V Superchargers

**The Voltage Bottleneck:**
- Many modern EVs (Hyundai/Kia/Genesis E-GMP, Lucid, Porsche Taycan, Audi e-tron GT) run on **800V/900V battery architectures**.
- Most existing Tesla V3 Superchargers output **max 500V**.
- When an 800V EV plugs into a 500V Supercharger, it uses onboard motor windings to boost voltage, **capping charging speed at ~125 kW** (regardless of the station's 250-325 kW rating).

**Comparison (2025 Hyundai Ioniq 5):**
- **Tesla V4 Supercharger (325 kW / 500V):** Capped at 126 kW peak → 10-80% in 32 min (90 miles in 15 min).
- **Electrify America / 800V DC Station (350 kW / 1000V):** 266 kW peak → 10-80% in 22 min (152 miles in 15 min).

**Takeaway:** Supercharger access gives 800V EV owners **network ubiquity and coverage**, but **not maximum charging speed**. High-power 800V CCS stations remain faster for long-distance road tripping until Tesla V4 1000V cabinets are widely deployed.
