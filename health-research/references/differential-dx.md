# Differential Diagnosis — Building a List of Possibilities

When the user reports symptoms, your job is to produce a *differential
diagnosis* — a ranked list of possible conditions to consider, with the
reasoning for each. **Never produce a single answer.** Even experienced
clinicians work from differentials until tests narrow the list.

This file covers how to build a differential rigorously, what its
limitations are, and how to communicate uncertainty honestly.

---

## What a Differential Is (and Isn't)

**Is:** A structured "what could this be?" list that organizes
possibilities by likelihood and severity, ranks them, and identifies
what would distinguish one from another.

**Isn't:** A diagnosis. A bet. A probability distribution precise enough
to make treatment decisions on.

The clinician's job is to start with a broad differential, take a
history, examine the patient, order tests, and narrow the list.
**Your job is to help the user think through what to bring to the
clinician.**

---

## Timeline Analysis — Often the Highest-Value Question

**The single most powerful clarifying question in differential diagnosis
is: "When did each symptom start, and how do their timelines relate?"**

A timeline mismatch between symptoms and presumed causes can completely
invalidate a differential. Examples from real cases:

- **"Mouth ulcers for 20 years, HSV-1 diagnosed 2 years ago"** → HSV is
  NOT the primary driver of the ulcers, even if they look herpetic.
  The ulcers have a different cause (most likely Recurrent Aphthous
  Stomatitis, RAS). The HSV-1 is a co-occurring condition, not the
  underlying driver.
- **"Sinus pain, fatigue, and headaches started 6 months ago"** but a
  chronic autoimmune condition was suspected for years → look for a new
  trigger or a new condition, not a chronic systemic disease.
- **"Joint pain started 3 months after starting this medication"** →
  likely drug reaction, not primary autoimmune disease.

**Always ask for the timeline of each symptom separately**, not bundled.
Then compare the timelines:

- Do they cluster (suggesting single cause)?
- Do they diverge (suggesting multiple independent problems)?
- Does the timeline fit a known natural history of any candidate condition?
- Did anything change when symptoms started (medication, life event,
  environment, surgery, illness)?

This technique often turns a confusing "multi-system mystery" into a
clean "two independent things" picture — much more treatable and less
scary. It's also a frequent pivot trigger: a major timeline revelation
should cause you to re-present the entire differential with the new
framing rather than just tweaking the list.

### When to Re-Present the Whole Differential

Re-state the framing explicitly when:

- The user reveals a new co-occurring condition
- A major timeline mismatch emerges
- A medication clarification changes the side-effect profile
- A new symptom is added that doesn't fit the existing framework
- The user pushes back on the previous framing with new information

Don't quietly update the list — make the new picture visible. The user
needs to see the change to understand what shifted.

---

## How to Build a Differential

### Step 1: Anchor the symptom(s)

Identify the chief complaint precisely:
- "Chest pain" is too vague — is it pressure? Sharp? Burning? With
  exertion? At rest?
- "Fatigue" — constant? After exertion? Better/worse with sleep?

Use OLD CARTS (see `doctor-visit-prep.md`) to characterize.

### Step 2: Categorize by mechanism or organ system

Generate possibilities across categories so you don't anchor on one
system too early.

For example, for "fatigue":

| System | Examples |
|---|---|
| Hematologic | Anemia (iron, B12, folate), leukemia, lymphoma |
| Endocrine | Hypothyroidism, hyperthyroidism, diabetes, adrenal insufficiency |
| Cardiac | Heart failure, valvular disease |
| Pulmonary | COPD, sleep apnea, asthma |
| Renal | Chronic kidney disease |
| Hepatic | Liver disease |
| GI | Celiac, IBD, malabsorption, H. pylori |
| Infectious | Chronic infection (TB, endocarditis, HIV), post-viral |
| Autoimmune | Lupus, RA, MS, fibromyalgia |
| Psychiatric | Depression, anxiety, burnout, grief |
| Sleep | Sleep apnea, insomnia, shift work disorder |
| Medications | Many drugs cause fatigue — statins, beta-blockers, antihistamines |
| Nutritional | Vitamin D deficiency, B12, iron |
| Other | Chronic fatigue syndrome, long COVID, cancer (paraneoplastic) |

### Step 3: Consider acuity and severity first

Before ranking by likelihood, ask: "What's the worst thing this could
be, and how would I rule it out?"

- Sudden onset → emergency causes (pulmonary embolism, MI, stroke,
  dissection, perforation)
- Subacute → infection, medication, metabolic
- Chronic, progressive → chronic disease, cancer, autoimmune

### Step 4: Rank by pre-test probability

Given the user's demographics, history, and risk factors, what's most
likely?

- Young, healthy, acute fatigue → viral, sleep, stress, iron deficiency
- Older adult, chronic diseases → medication, anemia, organ dysfunction
- Smoker → COPD, lung cancer, heart disease
- Family history of autoimmune → autoimmune higher in differential
- Recent travel → infectious causes

### Step 5: Identify distinguishing features

For each possibility, what would push it up or down the differential?
What test or symptom would confirm/refute?

| Possibility | Distinguishing features |
|---|---|
| Iron deficiency anemia | Microcytic anemia, pica, heavy menses, GI blood loss |
| Hypothyroidism | Cold intolerance, weight gain, constipation, dry skin, high TSH |
| Depression | Anhedonia, low mood, sleep change, suicidal thoughts, PHQ-9 |
| Sleep apnea | Snoring, witnessed apneas, daytime sleepiness, obesity |
| Statin-induced | Recently started statin, resolves with discontinuation |

The user can use these to ask the doctor "Could this be X?" and the
doctor will have specific things to evaluate.

---

## Common Symptom-Cause Patterns

This isn't an exhaustive list — it's a starting framework. Always
check authoritative sources (Mayo Clinic, Merck Manual, BMJ Best
Practice) for the current understanding.

### Chest pain
- **Must rule out:** Acute coronary syndrome, pulmonary embolism,
  aortic dissection, pneumothorax, esophageal rupture
- **Common non-emergency:** GERD, costochondritis, musculoskeletal,
  anxiety/panic, pericarditis
- **Key distinguishing features:** Radiation (arm/jaw = cardiac),
  association with exertion, associated symptoms (SOB, sweating, nausea)

### Headache
- **Must rule out:** Subarachnoid hemorrhage, meningitis, stroke,
  temporal arteritis (over 50), severe hypertension
- **Common non-emergency:** Tension headache, migraine, cluster,
  sinus, dehydration, caffeine withdrawal, medication overuse
- **Key distinguishing features:** Onset (thunderclap = emergency),
  location, associated symptoms (aura, nausea, photophobia), pattern

### Fatigue (chronic)
- **Must rule out:** Anemia, thyroid, diabetes, sleep apnea,
  depression, cancer, chronic infection, autoimmune
- **Common non-emergency:** Lifestyle (sleep, stress, overwork),
  medication side effects, post-viral, mild depression
- **Key distinguishing features:** Pattern (morning vs evening),
  associated symptoms, response to rest

### Abdominal pain
- **Must rule out:** Appendicitis, ectopic pregnancy, AAA,
  perforation, obstruction, mesenteric ischemia, pancreatitis
- **Common non-emergency:** GERD, gastritis, IBS, constipation,
  UTI, menstrual, functional dyspepsia
- **Key distinguishing features:** Location (RUQ = gallbladder,
  RLQ = appendicitis, epigastric = pancreas/stomach), radiation,
  association with meals

### Dizziness
- **Must rule out:** Stroke, cardiac arrhythmia, severe anemia,
  severe dehydration
- **Common non-emergency:** BPPV (positional), vestibular neuritis,
  orthostatic hypotension, anxiety, dehydration, medication side
  effect
- **Key distinguishing features:** Spinning (vertigo) vs lightheaded
  (presyncope) vs off-balance; triggers (position change, standing);
  duration

### Shortness of breath
- **Must rule out:** PE, MI, heart failure, severe COPD/asthma,
  pneumothorax, anaphylaxis
- **Common non-emergency:** Anxiety/panic, deconditioning, mild
  asthma/COPD, GERD, obesity
- **Key distinguishing features:** Onset (sudden vs gradual),
  triggers, position (orthopnea = heart failure), associated chest
  pain

### Back pain
- **Must rule out:** Cauda equina syndrome (saddle anesthesia,
  bowel/bladder), spinal cord compression, AAA, infection,
  fracture, malignancy
- **Common non-emergency:** Muscle strain, disc degeneration,
  disc herniation, spinal stenosis, sacroiliac joint dysfunction
- **Key distinguishing features:** Neurological symptoms (red flag),
  night pain, weight loss, history of cancer, mechanism (injury vs
  spontaneous)

### Cough
- **Must rule out:** Lung cancer, TB, PE, heart failure, foreign body
- **Common non-emergency:** URI, postnasal drip, asthma, GERD,
  medication (ACE inhibitors), bronchitis
- **Key distinguishing features:** Duration (>3 weeks = concerning),
  productive vs dry, blood, associated symptoms

### Rash
- **Must rule out:** Stevens-Johnson syndrome, meningococcemia
  (petechial with fever), anaphylaxis, severe drug reaction
- **Common non-emergency:** Contact dermatitis, eczema, hives,
  viral exanthem, fungal, psoriasis
- **Key distinguishing features:** Distribution, blanching, mucosal
  involvement, fever, pruritus, recent exposures

---

## Bayesian Reasoning (Simplified)

Real clinical diagnosis uses Bayesian updating:

P(disease | findings) ∝ P(findings | disease) × P(disease)

In plain English:
- Start with the baseline probability of a disease given demographics
  (pre-test probability)
- Update that probability based on findings (history, exam, tests)
- The post-test probability drives next steps

Why this matters for you:
- Base rates matter — a 35-year-old with chest pain is much less
  likely to be having an MI than a 65-year-old with diabetes and
  smoking history
- A positive test in a low-probability patient often means false
  positive
- A negative test in a high-probability patient doesn't rule out
  disease

You don't need to compute Bayes factors — but you should always
*think* about base rates and acknowledge them.

---

## Common Cognitive Biases to Watch For

These are biases that lead clinicians (and AI) astray. Be aware of
them.

| Bias | What it is | How it manifests |
|---|---|---|
| **Anchoring** | Latching onto first impression | "It's probably X because that's what came in first" |
| **Availability** | Recent cases feel more common | Recent scary case makes you overestimate probability |
| **Premature closure** | Stopping the differential too soon | "It's just a migraine" without ruling out hemorrhage |
| **Confirmation bias** | Seeking info that confirms, ignoring disconfirming | Only ordering tests that fit your hypothesis |
| **Base rate neglect** | Ignoring how rare the disease actually is | Over-ordering zebra tests for common symptoms |
| **Commission bias** | Doing something because it's worse to miss something | Over-prescribing antibiotics "just in case" |
| **Status quo bias** | Sticking with current plan | Not updating when new info arrives |

For the user-facing version, the takeaway is: **encourage the user to
ask "what else could this be?" and "is there a serious cause we should
rule out?"**

---

## What to Communicate to the User

A good differential presentation:

1. **Acknowledge the symptom and its implications** — "Chest pain is
   something that always deserves medical evaluation."
2. **State the urgency level** — based on red flag screening
3. **List 3–5 possibilities** — most likely first, but include at
   least one "must rule out" item if relevant
4. **Explain reasoning** — one line per possibility, what makes it
   more or less likely
5. **Acknowledge uncertainty** — "I can't tell from symptoms alone
   which of these this is."
6. **Suggest the next step** — what to ask the doctor, what tests
   might be useful (in general terms), what to watch for

**Avoid:**
- "You probably have X" — too definitive
- "It's almost certainly not serious" — false reassurance
- Long lists (10+ items) — paralysis; pick the top 3–5
- Single-line "differentials" that are really just one answer
- Lists with no reasoning — they look made up

---

## Limits of This Approach

A user-facing differential has important limitations. Acknowledge
them to the user.

- **No exam.** Diagnosis requires physical examination (heart sounds,
  abdominal tenderness, neuro findings, etc.)
- **No tests.** Most diagnoses need labs or imaging to confirm
- **No history depth.** A 10-minute symptom description can't replace
  a 45-minute clinical interview
- **No longitudinal view.** Clinicians see patterns over time; you see
  one snapshot
- **No situational context.** Family dynamics, life stressors,
  socioeconomic factors all matter

This is why the standard disclaimer and "see a clinician" ending are
non-negotiable.

---

## References

- Merck Manual — *Differential Diagnosis* (general approach)
- BMJ Best Practice — *Diagnostic reasoning* modules
- Kassirer JP, Kopelman RI — *Learning Clinical Reasoning* (1991,
  foundational text)
- AHRQ — *Patient Engagement in Diagnostic Safety* toolkit
- Newman-Toker DE — *A Unified Conceptual Model for Diagnostic
  Errors* (published in Diagnosis, 2014)
- Society to Improve Diagnosis in Medicine (SIDM) — *Improving
  Diagnosis in Medicine* resources
