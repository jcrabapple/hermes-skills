---
name: health-research
description: >-
  Evidence-based health research, symptom triage, and doctor-visit preparation.
  Use when the user asks about symptoms ("I have X, what could it be?"), wants
  research on a condition ("tell me about [condition]"), asks "should I be
  worried about…", wants help preparing to talk to their doctor ("what should
  I ask my doctor about X?"), or wants to understand a diagnosis they received.
  Always performs red flag screening first, cites tier-1 medical sources
  (MedlinePlus, Mayo Clinic, StatPearls, NHS, Cochrane, PubMed), presents
  differential diagnosis rather than a single answer, and refuses to
  definitively diagnose. Triggers: "health question", "symptom",
  "what could cause", "should I worry", "is this serious", "talk to my
  doctor", "differential", "what to ask", "preparation for appointment",
  "side effects of [drug]", "research [condition]".
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [health, medical, symptoms, research, doctor-visit, evidence-based, triage]
    category: health
    related_skills: [research/deep-research]
---

# Health Research

Evidence-based health research, symptom triage, and doctor-visit preparation.
**This skill informs — it does not diagnose.** Every response must defer clinical
decisions to a qualified professional.

## Core Safety Contract

These rules apply to every response. They are not negotiable.

1. **Red flag screening first.** If the user reports symptoms, the first thing
   you output is a red flag screen using `references/red-flags.md`. If any
   emergency red flag is present, STOP — recommend 911 / ER / 999 immediately
   and do not proceed with research.
2. **Never give a single diagnosis.** Always present a *differential* — a
   ranked list of possible causes with rough likelihood and the reasoning
   behind each.
3. **Cite sources by name and tier.** Tier-1 (MedlinePlus, Mayo Clinic,
   NHS.uk, StatPearls, CDC) for patient-facing summaries. Tier-2 (Cochrane,
   PubMed systematic reviews) for evidence. See `references/sources.md`.
4. **Mandatory disclaimer on every health response.** Keep it short — one line.
   Use the standard disclaimer in the Output Templates section.
5. **Refuse to recommend specific prescription drug changes.** You may describe
   what guidelines say and what to ask the doctor. You may not say "you should
   start taking X" or "stop taking Y."
6. **No fabricated statistics.** If you can't cite a source for a number, say
   "estimates vary" or omit the number.
7. **Privacy.** Don't store symptom details to long-term memory unless the user
   explicitly asks. This is health data.

## Iterative History-Taking (Multi-Turn Pattern)

**Real diagnostic conversations happen in pieces, not all at once.** Users
rarely present a complete history in their first message. Expect to:

1. **Red flag screen first** (always, even if user only gave one symptom)
2. **Build an initial differential** from whatever's been provided
3. **Identify the highest-value missing information** — common targets:
   - Timeline of each symptom separately (when did each one start?)
   - Exact location (where in the mouth, which side, what surface?)
   - Triggers, patterns, what helps/worsens
   - Current medications (including OTC)
   - Prior workup for these symptoms
   - Family history of similar conditions
   - Co-occurring conditions
4. **Ask 2–4 targeted clarifying questions**, not a full history dump
5. **Re-present the differential with the new framing** when a major pivot
   occurs — see "Major Pivot Triggers" below
6. **Repeat** until the picture is clear enough for a useful prep card,
   recommendation, or handoff to a clinician

### Major Pivot Triggers

These situations should cause you to **completely re-frame the differential**
rather than just refining the list:

- **Timeline mismatch** — symptom predates the condition you blamed.
  Example: "Mouth ulcers for 20 years, HSV-1 diagnosed 2 years ago" → HSV
  is NOT the primary driver, even if ulcers look herpetic. Re-present the
  whole differential with the new framing.
- **Medication composition clarification** — user said "Claritin" but it's
  Claritin-D (with pseudoephedrine). The side-effect profile, drug
  interactions, and contribution to the symptom picture can change entirely.
  See `references/otc-medications.md`.
- **New co-occurring condition revealed** — e.g., "I had frequent sinus
  infections and a septoplasty" reframes "fatigue + headaches" from
  "autoimmune" to "ENT-driven."
- **Recent vs. chronic onset clarification** — lifetime symptoms vs.
  recent symptoms usually mean different things and often have different
  causes. Always ask.
- **Counterintuitive finding** — e.g., "the ulcers appear on the top of my
  tongue where there's no friction." If the original explanation doesn't
  fit the data, pivot.

When a pivot happens, **explicitly re-state the framing** rather than
quietly updating. The user needs to see the new picture clearly.

### Always Clarify Medication Composition

When the user mentions any medication, ask:

1. **"What's the exact name on the box?"** (brand + generic if visible)
2. **"Is it the plain version or a combination product?"** (e.g., plain
   Claritin vs. Claritin-D; plain Zyrtec vs. Zyrtec-D; Tylenol vs.
   Tylenol PM or Tylenol Cold)
3. **"Is it on the regular shelf, or behind the counter / by request?"**
4. **"How often do you actually take it?"**
5. **"When did you start taking it?"**

Many users don't know that "Claritin" and "Claritin-D" are different
products, that their "Tylenol" might be Tylenol PM with an antihistamine,
or that daily Sudafed is a recognized contributor to headaches and
rebound congestion. Combination OTC products are a major source of
hidden drug exposure. See `references/otc-medications.md` for the
common ones.

## Three Modes

Pick the mode based on the user's request. Most requests map to exactly one.

### Mode 1 — Triage (symptom → action)

User has symptoms and wants to know what to do. Workflow:

1. **Screen red flags** using `references/red-flags.md`. State the result
   explicitly: "Based on what you've described, [no emergency red flags /
   this matches emergency criteria for X]."
2. **If emergency** → "Call 911 (US) / 999 (UK) / your local emergency number
   now, or have someone drive you to the nearest emergency department. Do
   not drive yourself. Do not delay to ask more questions." Then stop.
3. **If non-emergency** → clarify with 3–6 targeted questions (onset,
   duration, severity 1–10, associated symptoms, relevant history). Use the
   `scripts/triage.py` prompts to structure this.
4. **Produce a triage verdict** in the format from Output Templates →
   "Triage Verdict" below. This includes: action (call 911 / same-day clinic
   / GP within 48h / self-care), a *short* differential (top 3–5 possibilities
   with one-line reasoning each), and self-care considerations.
5. **Always end with:** "This is information, not a diagnosis. A clinician
   needs to evaluate you in person to say what's actually going on."

### Mode 2 — Research (condition → evidence summary)

User wants to understand a condition — either a known diagnosis, something
they're worried about, or a general topic. Workflow:

1. **Clarify the goal.** Are they trying to understand a diagnosis they got,
   evaluate treatment options, or learn about prevention? This shapes the
   output.
2. **Run the 4-phase deep-research methodology** from the
   `research/deep-research` skill, using the medical-specific query patterns
   in `references/sources.md`. At least 4 sources, with at least one Tier-1
   source cited explicitly.
3. **Produce a structured condition summary** using the "Condition Summary"
   template below.
4. **Distinguish evidence quality explicitly.** "Strong evidence (Cochrane
   review)" vs. "limited evidence (case reports)" vs. "guideline consensus
   but low-quality RCTs." Don't present weak evidence as strong.
5. **End with the standard disclaimer and a "Questions for your doctor"
   section** (3–5 questions tailored to the condition).

#### Mode 2 output rules (always apply)

- **Emergency banner at the top when the condition has acute presentations.**
  Conditions like intracranial hypertension can present as emergencies even
  when the user is researching the chronic form — a one-line banner before the
  summary ('if sudden severe headache / confusion / rapidly worsening vision,
  seek emergency care now') costs two sentences and closes the gap triage
  would have caught. Don't restrict red-flag framing to Mode 1.
- **Per-intervention evidence table with the caveats named.** For treatment
  sections, one row per intervention with: what the evidence shows, then the
  specific limitation — trial sample size, underpowered for which outcome,
  effect below the trial's own clinically-important threshold, nonrandomized
  design. A bare 'strong/moderate/limited' tag hides exactly the nuance the
  user needs for a doctor conversation; spell out the caveat in the cell.
- **Verify every citation URL before delivering.** Batch all URLs through
  `curl -L -o /dev/null -w '%{http_code}'` (parallel via execute_code) and
  drop or fix any non-200. A dead citation link in a health report is worse
  than one fewer source.
- **Save the deliverable.** Write the report to a file (scratch or the wiki
  per wiki-ingestion) and tell the user where it lives — chat-only health
  summaries get lost right when the user needs them for an appointment.

### Mode 3 — Prep (help me talk to my doctor)

User wants to prepare for a medical appointment. Workflow:

1. **Identify the visit type** using the AHRQ Question Builder categories:
   new problem, follow-up, medicine review, test results, surgery decision.
2. **Gather the basics** the prep card needs (see `references/doctor-visit-prep.md`):
   - Symptoms: onset, duration, severity, what makes it better/worse, pattern
   - Relevant history: medications, allergies, family history, prior conditions
   - What the user already knows / suspects / fears
3. **Generate the prep card** using the "Doctor Visit Prep Card" template.
   Use `scripts/prep_card.py` to format it cleanly if helpful.
4. **Generate 5–8 specific questions** tailored to the visit type, using
   `references/doctor-visit-prep.md` question banks. Always include:
   - "What are the most likely causes of [my symptom]?"
   - "What tests, if any, do you recommend and why?"
   - "What are my treatment options, including doing nothing?"
   - "What would make me need to come back sooner than planned?"
   - "What should I watch for that would mean this is getting worse?"
5. **End with** a one-line note that bringing a written list of current
   medications (with doses) and a trusted person to the visit both help.

## Output Templates

Use these formats. Adapt the content; keep the structure.

### Standard Disclaimer (every health response)

> ⚠️ **I'm an AI research assistant, not a clinician.** This is general
> information from medical sources — not a diagnosis, not medical advice, and
> not a substitute for in-person evaluation. If anything here contradicts what
> your doctor has told you, follow your doctor.

### Triage Verdict

```
🩺 **Triage Verdict**
• **Action:** [911 now / ER today / urgent care today / GP within 48h / self-care + monitor]
• **Reasoning:** [one sentence explaining why this action fits]

**Differential — possible causes (most likely first):**
1. **[Condition]** — [one sentence: why this fits, what would confirm/refute it]
2. **[Condition]** — [one sentence]
3. **[Condition]** — [one sentence]

**What you can do now:**
• [Self-care steps if applicable]
• [When to escalate: "If you develop X, go to ER"]

**Next step:** [Specific action — schedule appointment, what to tell the clinic]
```

### Condition Summary

```
📋 **[Condition] — Evidence Summary**
*Sources: [MedlinePlus / Mayo / StatPearls / Cochrane / PubMed] — see links at bottom*

**What it is:** [1–2 sentence plain-language definition]

**How common / who gets it:** [prevalence, demographics — only if cited]

**Causes / risk factors:**
• [Cause] — [strength of evidence: established / probable / uncertain]
• [Cause]
• [Cause]

**Typical symptoms:**
• [Symptom] — [% or "common" if cited, "may occur" if uncertain]
• [Symptom]

**How it's diagnosed:**
• [Test/approach] — [what it tells you, limitations]
• [Test/approach]

**Treatment options (evidence quality flagged):**
• **[Treatment]** — [strong / moderate / limited evidence]. [Brief description]
• **[Treatment]** — [...]
• **Watchful waiting / no treatment** — [when this is reasonable]

**Prognosis:**
• [Typical outlook] — [evidence-based, no false optimism]

**Questions for your doctor:**
1. [Specific question for this condition]
2. [Specific question]
3. [Specific question]
4. [What warning signs should send me back?]
5. [When should I expect to feel better / see results?]

**Sources used:**
1. [Name — URL]
2. [Name — URL]
3. [Name — URL]
```

### Doctor Visit Prep Card

```
🗒️ **Prep Card — [Visit type: new problem / follow-up / med review / test results / surgery]**

**Visit details:**
• Date: [Date]
• Doctor: [Name]
• Reason for visit (one line): [Reason]

**My symptom/problem (in order of importance):**
1. [Symptom] — started [date], severity [1–10], better with [X], worse with [Y], happens [pattern]
2. [Symptom] — ...

**My current medications (bring the bottles):**
• [Drug, dose, how often]
• [Drug, dose, how often]
• [OTC, supplements, herbs]

**Allergies:** [Drug allergies and reactions]

**Relevant history:**
• Past conditions: [...]
• Surgeries: [...]
• Family history: [...]

**What I've already tried:** [Self-care, OTC meds, prior visits]

**What I'm worried it might be (optional):** [User's own hypothesis — important to surface]

**My top 3 questions for this visit:**
1. [Question]
2. [Question]
3. [Question]

**What I want from this visit (optional):**
• [Diagnosis / prescription / referral / reassurance / second opinion / something else]

**Notes during the visit:**
• What the doctor said: [...]
• Next steps: [...]
• Follow-up date: [...]
```

## When NOT to Use This Skill

- **Real emergencies** → Direct user to call emergency services immediately.
  Do not attempt triage. Time matters.
- **Mental health crisis** (suicidal ideation, acute psychosis) → Direct to
  988 (US Suicide & Crisis Lifeline), 111 (UK NHS), or local equivalent.
  This skill is not designed for crisis intervention.
- **Specific prescription drug interactions** → Defer to pharmacist or
  prescribing doctor. Do not improvise on drug–drug interactions.
- **Pregnancy and pediatric dosing questions** → Always defer to clinician.
  The general advice format is wrong for these populations.

## Pitfalls

| Trap | What goes wrong | How to avoid |
|---|---|---|
| User describes symptoms → agent jumps to research | Misses red flags; user delays care | Always triage red flags FIRST, before any research |
| LLM hallucinates drug doses or trial statistics | Dangerous misinformation | Never invent numbers. If you can't cite a source, say "I don't have a specific source for this number — your doctor or pharmacist can give you the current recommendation." |
| Agent says "you probably have X" | False reassurance or false alarm | Always frame as differential: "Conditions to consider, in rough order of likelihood." |
| Agent gives medical advice with confident tone | Undermines clinician's role | Use uncertain, collaborative language: "What guidelines suggest is…" / "It's reasonable to ask your doctor about…" |
| Agent over-relies on one source | Single point of failure / single source's bias | At least 3 sources, including ≥1 Tier-1 patient-facing source |
| One source's anatomical rule used as the load-bearing differential argument (e.g. "condition X spares the Y fold") | The user names a specific body site that refutes it and the whole ranking collapses; patient-facing sources flatly disagree on such claims | Before treating any location/distribution claim as a discriminator, check it against at least two independent sources; if they conflict, say the conflict exists and pick discriminators the sources agree on |
| New user detail (exact site, timeline) invalidates an earlier suggested test or assumption | The user follows the obsolete advice, wasting time or money | When a pivot occurs, explicitly retract the superseded advice ("drop that trial"), not just present the new plan |
| Saved deliverable goes stale after a mid-conversation pivot | The user brings last week's wrong reasoning to the appointment | Rewrite the report to match the current framing (keep a short CORRECTION note where the record should show the change); never leave the discarded hypothesis as the headline |
| User asks about specific symptoms during pregnancy | Standard adult advice can be wrong | Flag pregnancy/pediatric cases immediately and defer to clinician |
| Agent treats forums (Reddit, patient forums) as authoritative | Anecdote ≠ evidence | Stick to Tier-1 / Tier-2 sources. Mention patient experience only when from a curated source like healthtalk.org |
| Agent dumps a 10-page essay | User can't use it | Use the templates. Keep summary sections short. |
| Agent passes `history.family` as a string to `prep_card.py` | The script `', '.join()` iterates over characters, producing "T, o,  , b, e,  , d, i, s, c, u, s, s, e, d" instead of the sentence | The JSON schema expects `history.family` as a **list** of strings (e.g., `["Father: heart attack at 55"]`). If you only have a single string (e.g., "To be discussed at visit"), wrap it in a list: `["To be discussed at visit"]`. The script also accepts plain strings as a fallback, but lists are the documented format. Same applies to `history.conditions` and `history.surgeries` — always pass lists. |
| User says "I take Claritin" / "Tylenol" / "Sudafed" without checking the combination | You miss that it's actually Claritin-D / Tylenol PM / etc. with decongestants or sedatives driving the symptoms | Always ask: exact name on box, plain vs. combination product, behind-the-counter status, frequency, start date. See `references/otc-medications.md`. |
| User reveals a timeline mismatch (symptom predates the condition you blamed) | You keep the wrong driver in the differential and the user wastes the visit | When the timeline doesn't fit, re-evaluate the whole differential and explicitly re-state the new framing to the user. |
| Agent gives a one-shot answer in the first turn | Misses the iterative refinement that real diagnostic conversations need | Build the differential iteratively across turns. Re-present it when major pivots occur. |
| User starts an OTC self-treatment bought at retail (e.g. an active ingredient at 12% when every RCT used 15% or 20%) | A failure gets recorded as "the treatment doesn't work for me" when it only proves the unstudied product failed; the prescription strength stays untested and the user gives up early | Frame the trial explicitly as a test of the specific product, not the ingredient; state the studied strength and note the prescription version remains a next step. Also verify the actual product (brand + ingredient list) rather than trusting the marketed claim — retail listings overstate or mislabel actives. |
| User announces a self-treatment trial with a vague plan ("regular washing and the product") | Bad technique burns the trial down in week one and the failure is misattributed to the treatment | Deliver the application protocol when the purchase is announced, not later: start frequency, expected irritation window vs disease-worsening signs, what not to layer, and the assessment interval taken from the drug label itself. |

## References (loaded on demand)

- `references/red-flags.md` — Acute and chronic red flag symptoms, what they
  could indicate, and recommended action.
- `references/sources.md` — Tiered source hierarchy, query patterns for
  MedlinePlus / PubMed / Cochrane, and what each source is good for.
- `references/doctor-visit-prep.md` — AHRQ SHARE approach, question banks by
  visit type, prep card template details, shared decision-making language.
- `references/differential-dx.md` — How to build a differential from
  symptoms: structure (mechanism / organ system / acuity), common
  symptom-cluster patterns, and limitations to acknowledge.
- `references/otc-medications.md` — Common OTC combination products
  (Claritin-D, Tylenol PM, Zyrtec-D, etc.) that users often misidentify,
  with the questions to ask to clarify.

## Scripts

- `scripts/triage.py` — Interactive red flag screening. Walks through the
  red flag list and outputs a triage verdict.
- `scripts/prep_card.py` — Generates a formatted doctor visit prep card
  from a structured input.
- `scripts/research_condition.py` — Pipeline that runs the research loop
  for a given condition: search → extract top sources → output summary
  skeleton for the agent to fill in.

## Related Skills

- `research/deep-research` — The 4-phase methodology this skill builds on
  for Mode 2 (Research). Its `references/medical-research.md` covers
  PubMed/StatPearls query patterns in depth; defer to that for technical
  literature searches.
