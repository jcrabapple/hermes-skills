# Stripe Candidate Rewards Portal (candidate.striperewards.com) — Aug 2026

the user reviewed the Stripe US Total Rewards portal pages (saved as PDFs, 3 docs so far) during offer evaluation. Pages extract cleanly via read_file (text layer present); accordion sections may drop (see workflow notes).

## Doc 1: Rewards Philosophy
- Comp = base pay + recurring equity awards (recipient chooses annual OR quarterly cadence) + performance incentives (annual bonus or quarterly commission + PEGs).
- PEGs = Performance Equity Grants, above-and-beyond recognition, NOT guaranteed.
- Comp driven by data, specific to role, level, and location; reviewed annually ("annual talent and rewards program").
- Benefits: low-cost medical/mental/dental/vision; option with NO employee payroll deductions + HSA with company contribution; 401(k) with match; financial planning resources; up to $3,000/yr flexible benefit (student loans, child care, fitness — the "forma" wallet); up to $20,000 fertility/surrogacy/adoption; generous PTO/leaves; talent mobility (relocation/visa/immigration).
- Standard disclaimer: official plan documents govern; programs are not guarantees; Stripe can modify/terminate any time.

## Doc 2: Compensation and Equity
- Base pay: market-based, "positioned at the high end of the market"; ranges reviewed at least annually vs peer group.
- Bonus: annual target bonus = % of base pay, set by role + level, stated in the offer letter. Top performers can get "considerably higher" payouts. Sales roles: OTE (base + sales target incentive, quarterly).
- **Equity Choice / new hire choice award**: as a new Stripe, offer includes an award value (role/level/location based) — choose cash, equity, or a mix. RSUs vest per hire-date table:

  | Hire date | Vest date (following year) |
  |---|---|
  | Nov 16 – Feb 15 | Dec 15 |
  | Feb 16 – May 15 | Mar 15 |
  | May 16 – Aug 15 | Jun 15 |
  | Aug 16 – Nov 15 | Sep 15 |

  New hire award fully vests ~1 year after hire; subsequent awards vest 25%/quarter, also with cash/equity choice.
- PEGs: RSUs, vesting commencement May 15, 12.5% per quarter over 2 years. Eligible if employed any part of the year.
- RSU mechanics: keep vested shares on departure; unvested forfeited.
- 409A: quarterly conversion value (dollar → share count) from independent third-party appraisal; updated quarterly and on material events. DISTINCT from the fixed deal conversion price for acquired equity.
- Taxes: no tax at grant; income tax at vest (shares × 409A price); Stripe withholds shares to cover tax; capital gains on later sale.

## Doc 3: Benefits
- Medical: 3 plan types by location — Cigna HDHP ($2,000/$4,000 deductible, OOP max $3,425/$6,850, 10% coinsurance), Cigna PPO ($250/$750 ded, $20 office, $25 urgent, $150+10% ER), Kaiser HMO ($0 ded, OOP $1,500/$3,000, $10 office, $0 telehealth). Preventive care 100% on all. Rx included. Spouse/domestic partner/kids to 26. Hawaii: HMSA option.
- HSA (HDHP only): Stripe contributes $1,200 individual / $2,400 family (2026); employee up to $3,200/$6,350; IRS cap $4,400/$8,750 ($5,400/$9,750 for 55+). Money is yours to keep and investable.
- Dental: 2 MetLife options, preventive free. Vision: VSP base ($25 exam copay/yr, $130 frames/2yr, lenses no charge after copay, $130 contacts/yr); buy-up plan available.
- Supplemental (voluntary): accidental injury, critical illness, hospital care — tax-free cash benefits.
- Lyra Health: 15 coaching/therapy sessions per year per person, no cost (dependents included).
- EAP: 24/7/365; 8 counseling sessions per issue per year; logistics referrals (child care, legal, financial); legal library incl. wills, living wills, POA.
- Financial health: financial coaching, 401(k), life/AD&D, disability, workers' comp, business travel benefits.
- Choice/flexibility: lifestyle benefits (forma $3K), commuter program, family building ($20K), dependent care FSA, legal services, discounts, remote office equipment stipend.
- Location note: Kaiser Permanente Mid-Atlantic serves Winchester VA, so all 3 plan types likely available there (most US areas get 2).

## the user-specific application
- **Open question surfaced by Doc 2:** does an acquired employee get the new hire choice award IN ADDITION to the OR equity conversion, or does conversion substitute for it? If additive, that's a fresh comp chunk (cash/equity/mix) fully vesting ~1 yr after close. Ask via the internal FAQ channel / letter.
- Tax timeline: vested→cash at close is taxable then (~Oct-Nov); converted unvested RSUs are taxed at each vest date at the then-409A; new awards same.
- Financial coaching + EAP legal library (wills/POA) are timely given the cash conversion and 3 kids.
- Time-away specifics did not extract (accordion) — get Stripe FTO details from FAQ; OR PTO vs Stripe FTO is a "perks that don't carry over" checklist item.

## Workflow notes
- Portal pages arrive as PDFs; read_file extracts the text layer cleanly. Accordion sections may render as headings only — flag missing sections and pull them from the FAQ channel instead of guessing.
- File each doc under the vault note's "Stripe US Total Rewards Portal" section, doc by doc, and update the offer checklist status after each.
- Do NOT conflate the fixed deal conversion price (converted OR equity) with the 409A price (new awards) — different mechanisms, different tax profiles.
