# Mobile Device Protection & Asurion Warranty Claims Reference

## Battery Degradation & Failure Diagnostics

When analyzing smartphone charging/battery anomalies:

| Symptom | Diagnostic Root Cause | Underlying Mechanism |
|---------|----------------------|----------------------|
| **15% → 90% in minutes then abrupt shutdown** | High internal resistance / failing cell | Under charge, high internal resistance causes a rapid voltage spike. Fuel gauge reads voltage and falsely reports high %, but actual chemical capacity is low. Under load, voltage collapses instantly below threshold. |
| **Boot loop while plugged in** | Excessive voltage sag under peak current draw | Device bootup triggers maximum current draw. Defective battery cannot sustain peak current, causing system voltage to drop below hardware shutoff cutoff even while receiving external power. |
| **Random shutoffs post-car charger use** | Damaged Power Management IC (PMIC) / Charging IC | Bargain 12V car adapters without proper regulation deliver voltage spikes/dirty ripple, destroying the PMIC. Symptoms mimic or compound a failed battery. |

---

## Google Fi / Asurion Device Protection Claims Mechanics

### Coverage Structure: Dual-Plan Mechanics
Google Fi Device Protection (administered by Asurion) is split into two distinct policies in one contract:
1. **Insurance Policy:** Covers Loss, Theft, and Physical Damage (e.g., drops, liquid damage).
2. **Service Contract:** Covers Operational, Mechanical, Electrical, or Structural Failure from materials/workmanship defects, normal wear & tear, or accidental damage from handling (ADH).

### The "Battery Exclusion" Trap & Rebuttal
- **The Exclusions Trap:** Reps or users looking at Section III (Insurance Exclusions) will see "Batteries" listed as excluded.
- **The Reality:** Standalone batteries are excluded from *Insurance* (so you cannot claim insurance for a lost or standalone damaged battery). However, battery degradation/failure that prevents normal phone operation is covered under the **Service Contract** as an **Operational Failure** ("electrical failure... normal wear and tear").
- **Handling Denials:** If Asurion attempts to deny a claim as "normal battery wear," emphasize **total operational failure** (device shuts down mid-boot while plugged in, inaccurate fuel gauge rendering device unusable).

### Key Terms & Filing Rules
- **Claim Window:** Must be reported within **ninety (90) days** of the incident/failure.
- **Pre-Authorization Requirement:** **CRITICAL.** Repairs must be authorized in advance via `asurion.com/googleficlaims` or `866-745-1749`. Service performed by unauthorized repair personnel prior to claim authorization will void coverage.
- **Claim Limits:**
  - *Service Contract (Breakdown/Operational Failure):* No claim limit on post-warranty breakdown claims. Max $1,500 per claim.
  - *ADH (Accidental Damage):* Limited to two (2) ADH claims per rolling 12-month period.
- **Deductibles / Service Fees (by Device Tier):**
  - *Front Cracked Screen:* $29 (select models).
  - *Operational Failure / Replacement:* Tiered by model value (e.g., Tier 3 Galaxy S25 = $79 service fee).
- **Fulfillment & Repair Options:**
  - Asurion partners directly with **uBreakiFix by Asurion** (which are also official **Samsung Care Authorized** and **Google Authorized** service centers).
  - Filing a claim online/phone allows same-day walk-in repair at uBreakiFix for the $79 service fee instead of full out-of-pocket costs ($100–$130+).
