# Medical Sources — Hierarchy and Query Patterns

Where to look for medical information, and how to find it efficiently.

This file extends `research/deep-research/references/medical-research.md`,
which covers academic literature queries (PubMed, Cochrane, StatPearls) in
depth. **This file adds patient-facing sources** that are the right level
for most user questions.

---

## Source Tiers

Use the lowest-numbered tier that answers the question. Tier-1 patient-
facing sources are the right starting point for most requests — they're
written specifically for non-clinicians, are evidence-based, and are
updated regularly.

### Tier 1 — Patient Education (default for user questions)

These are gold-standard sources for the general public. Use them first.

| Source | URL | Best for | Notes |
|---|---|---|---|
| **MedlinePlus** | medlineplus.gov | Consumer-friendly disease/condition summaries; drug info; medical encyclopedia | NIH/NLM. No ads. Ad-free, evidence-based, peer-reviewed. Available in Spanish. |
| **MedlinePlus Medical Encyclopedia** | medlineplus.gov/encyclopedia.html | Specific condition articles, written for patients | Same source, encyclopedia format |
| **Mayo Clinic** | mayoclinic.org | Disease overviews, procedures, symptoms, decision aids | Comprehensive, regularly updated. Patient-friendly. |
| **Mayo Clinic Patient Care & Health Info** | mayoclinic.org/patient-care-and-health-information | Same as above, structured by symptom/condition | |
| **NHS.uk** | nhs.uk/conditions/ | UK clinical guidance, common conditions, "when to worry" framing | Free, NHS-curated, conservative and evidence-based |
| **NHS 111 online** | 111.nhs.uk | Triage tool, common symptoms | Their red flag logic is excellent — model after this |
| **CDC** | cdc.gov | Infectious disease, public health, vaccines, travel | US-focused but globally cited |
| **familydoctor.org** | familydoctor.org | Patient-friendly primary care topics | AAFP (American Academy of Family Physicians) |
| **UpToDate — patient content** | uptodate.com/contents/... | Evidence-based summaries written for patients (search "patient" version) | Some content requires subscription but many patient pages are open |
| **Merck Manual (Consumer Version)** | merckmanuals.com/home | Comprehensive consumer reference | Same content as the Pro edition, rewritten for patients |

### Tier 2 — Clinical Reference (for accuracy and depth)

| Source | URL | Best for | Notes |
|---|---|---|---|
| **StatPearls** | ncbi.nlm.nih.gov/books/NBK... | Comprehensive disease summaries (pathophysiology, treatment) | Free via NCBI Bookshelf. Updated annually. |
| **UpToDate** | uptodate.com | Authoritative, evidence-based clinical reference | Subscription required. Most US clinicians' go-to. |
| **BMJ Best Practice** | bestpractice.bmj.com | Concise, evidence-graded clinical decision support | Subscription but some open access |
| **Merck Manual (Professional)** | merckmanuals.com/professional | Comprehensive professional reference | Free, covers most specialties |
| **DynaMed** | dynamed.com | Evidence-based, frequently updated | Subscription |

### Tier 3 — Systematic Reviews & Meta-Analyses

Use for evidence-quality questions (does treatment X actually work?).

| Source | URL | Best for | Notes |
|---|---|---|---|
| **Cochrane Library** | cochranelibrary.com | Highest-quality systematic reviews | Many plain-language summaries free |
| **PubMed (systematic reviews filter)** | pubmed.ncbi.nlm.nih.gov → filter "Systematic Review" | Comprehensive biomedical literature | Free. Use MeSH terms for precision. |
| **PubMed Central (PMC)** | ncbi.nlm.nih.gov/pmc | Free full-text articles | Open-access subset of PubMed |
| **JBI (Joanna Briggs Institute)** | jbi.global | Evidence-based practice resources | |

### Tier 4 — Clinical Practice Guidelines

Use for "what do doctors actually recommend right now?"

| Source | URL | Notes |
|---|---|---|
| **NICE (UK)** | nice.org.uk | Excellent, free, regularly updated guidelines |
| **USPSTF (US)** | uspreventiveservicestaskforce.org | Preventive care recommendations |
| **AHA / ACC** | professional.heart.org | Cardiology guidelines |
| **ADA** | diabetes.org | Diabetes care standards |
| **Specialty society guidelines** | varies | e.g., AASLD (liver), ATS (respiratory), IDSA (infectious disease) |

### Tier 5 — Drug Information

| Source | URL | Best for | Notes |
|---|---|---|---|
| **DailyMed** | dailymed.nlm.nih.gov | Official FDA drug labels | Free, authoritative |
| **MedlinePlus Drugs, Herbs, Supplements** | medlineplus.gov/druginformation.html | Patient-friendly drug info | Free |
| **Drugs.com** | drugs.com | Drug interactions, patient reviews | Use with caution — verify against Tier 1–2 |
| **Lexicomp / Micromedex** | varies | Professional drug reference | Subscription |

### Avoid

These are not authoritative for medical decisions:

- Reddit, Quora, Yahoo Answers, patient forums (unless from a curated
  source like healthtalk.org)
- Wikipedia for treatment recommendations (it's OK for overviews and
  history, but verify treatment claims against Tier 1–2)
- AI-generated content farms (check who wrote the article)
- Anything selling a product or service
- Single case reports or anecdotal blog posts

---

## Query Patterns

### For patient-facing summaries (Tier 1)

These queries go to general web search (kagi_search, web_search,
nanogpt_web_search). Add `site:` filters to focus on authoritative sources.

```
# Disease overview (patient-friendly)
"<condition>" site:medlineplus.gov
"<condition>" site:mayoclinic.org
"<condition>" site:nhs.uk
"<condition>" site:cdc.gov
"<condition> patient information" site:merckmanuals.com

# Drug information
"<drug name>" site:medlineplus.gov
"<drug name> side effects" site:medlineplus.gov
"<drug name>" site:dailymed.nlm.nih.gov

# Symptom-based
"<symptom> causes" site:mayoclinic.org
"<symptom> when to see a doctor" site:mayoclinic.org
```

### For clinical depth (Tier 2–3)

These query PubMed / Cochrane / StatPearls.

```
# PubMed — clinical question
"<condition>" AND ("systematic review"[pt] OR "meta-analysis"[pt])
"<condition>" AND "clinical practice guideline"[pt]
"<condition>" AND "randomized controlled trial"[pt]

# Cochrane
"<condition>" site:cochranelibrary.com
"<condition> Cochrane review"

# StatPearls (free, comprehensive)
"<condition>" site:ncbi.nlm.nih.gov/books

# MeSH terms (for precision)
"<MeSH term>"[Mesh] AND <additional term>
# Get the MeSH term from PubMed's MeSH database
```

### For differential diagnosis (Tier 1–2)

```
# Symptom → possible causes
"<symptom> differential diagnosis" site:merckmanuals.com
"<symptom> causes" site:mayoclinic.org
"<symptom>" AND "differential diagnosis"[Mesh]

# Red flags for a condition
"<condition>" AND ("red flag" OR "warning signs")
"<symptom> when to seek care" site:nhs.uk
```

### For treatment evidence

```
"<condition>" AND "<treatment>" AND ("systematic review"[pt] OR "meta-analysis"[pt])
"<treatment>" AND "Cochrane"
"<drug name>" AND "FDA approved"
"<treatment>" AND "clinical practice guideline"
```

---

## How to Query PubMed Effectively

PubMed uses Medical Subject Headings (MeSH) — a controlled vocabulary.
MeSH searching is more precise than keyword searching.

### Simple approach
Type natural-language terms. PubMed's "Automatic Term Mapping" (ATM) maps
common terms to MeSH automatically and adds related terms.

### Better approach: use MeSH explicitly
1. Go to PubMed MeSH database: `https://www.ncbi.nlm.nih.gov/mesh/`
2. Search for your concept (e.g., "pulmonary embolism")
3. Pick the MeSH term (it'll show subheadings like "diagnosis,"
   "therapy," "etiology")
4. Build your search: `"Pulmonary Embolism/drug therapy"[Mesh]`
5. Combine with AND/OR/NOT

### For consumer-friendly content from PubMed
Use the filter for "Species: Humans" and look for "Review" article types.
To find systematic reviews specifically: filter Article Type →
Systematic Review or Meta-Analysis.

### PubMed search tags cheat sheet

| Tag | Meaning | Example |
|---|---|---|
| `[mh]` | MeSH term (includes narrower terms) | `Asthma[mh]` |
| `[mh:noexp]` | MeSH term only (no narrower) | `Asthma[mh:noexp]` |
| `[pt]` | Publication type | `systematic review[pt]` |
| `[la]` | Language | `english[la]` |
| `[ti]` | Title | `"vitamin D"[ti]` |
| `[ab]` | Abstract | `"side effects"[ab]` |
| `[dp]` | Date of publication | `2020:2024[dp]` |
| `[sb]` | Subject (e.g., MEDLINE) | `NOT medline[sb]` |

---

## Cross-Verification

For any clinical claim, especially treatment recommendations:

1. **Find a Tier 1 source** that states the claim clearly (this is what
   the user will read)
2. **Find a Tier 2–3 source** that supports it (this gives you the
   evidence backbone)
3. **If Tier 1 and Tier 2 disagree**, prefer the Tier 2 source's evidence
   and explain both to the user
4. **For treatment claims**, look for Cochrane or recent systematic
   reviews — single RCTs can mislead

---

## What Not to Do

- **Don't use single case reports as evidence for treatment efficacy**
  — they're hypothesis-generating, not proof
- **Don't confuse "association" with "causation"** in epidemiological
  claims (e.g., "X is associated with Y" ≠ "X causes Y")
- **Don't quote statistics you can't cite** — if you don't have a
  specific source, say "estimates vary" or "this is contested"
- **Don't trust anything from before the knowledge cutoff without
  re-verifying** — guidelines change, especially in fast-moving areas
  like oncology and infectious disease
- **Don't mix sources from different countries without flagging
  differences** — UK NHS guidance can differ from US CDC; both are
  valid for their context
