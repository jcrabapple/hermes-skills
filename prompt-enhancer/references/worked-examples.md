# Worked Examples

Three full novice-to-expert transformations. Load this when the user wants the method demonstrated, asks how the rewrite differs line by line, or when a new request resembles one of these shapes (health guidance, creative brief, code utility).

Method reference: `SKILL.md` Quick Reference table (precision, decomposition, constraints, context, failure modes).

---

## 1. Health guidance: "My back hurts, what should I do?"

**Original:** "My back hurts, what should I do?"

**Expert rewrite:**

> Provide guidance on managing back pain. Cover: how to assess whether back pain warrants professional evaluation vs self-care, red flag symptoms that require urgent attention, evidence-based self-care approaches for common musculoskeletal back pain, activity modifications that help vs hurt recovery, and when to consider different types of practitioners (GP, physio, chiropractor, etc.). Focus on helping me make informed decisions rather than diagnosing.

**What changed:**

- Moved from "tell me what to do" to "help me understand the decisions in this situation" — an intent shift from prescription to decision support.
- Named the information categories that are actually useful, in a deliberate order (assess → red flags → self-care → activity → who to see).
- Declared an appropriate scope limit: informed decisions, not diagnosis.

**Patterns exercised:** precision ("evidence-based self-care approaches for common musculoskeletal back pain"), decomposition (five ordered components), constraints (no diagnosis).

**Residual ambiguity left unsurfaced:** acuity, location, and duration of the pain. These are fillable defaults at this level of guidance; asking would have been a stall. A rewrite for an acute presentation would add "sudden onset after lifting" context.

---

## 2. Creative brief: "Write me a short story"

**Original:** "Write me a short story"

**Expert rewrite:**

> Write a short story of around 2,000 words. Aim for literary fiction with a reflective tone — the kind of piece that might appear in a quality magazine. Focus on a small, specific moment that reveals something larger about a character or relationship. Prioritise voice and interiority over plot mechanics. End with resonance rather than resolution. Surprise me with the premise.

**What changed:**

- Fixed the three things that make creative output unusable: length, genre positioning, tone.
- Named craft priorities (voice, interiority, resonance over resolution) instead of aesthetic adjectives.
- Deliberately left subject matter free — "surprise me with the premise" preserves the user's real ask (something unexpected) while removing every other guess.

**Patterns exercised:** constraints (word count, register, ending shape), context (magazine-quality positioning), precision ("resonance rather than resolution" is a concrete editorial instruction).

**Teaching point:** an expert rewrite can constrain aggressively in one dimension and release entirely in another. "Surprise me" is a requirement, not an absence of one.

---

## 3. Code utility: "I need a Python script to clean up my data"

**Original:** "I need a Python script to clean up my data"

**Expert rewrite:**

> Help me write a Python script for data cleaning. I'll share a sample of the data — from that, identify the data quality issues present (missing values, duplicates, inconsistent formats, outliers, encoding problems) and write cleaning code that handles each. Use pandas. Include validation that confirms the cleaning worked. Structure the code so each cleaning step is separate and commented, making it easy to modify for my specific needs.

**What changed:**

- Established a workflow that unblocks the task: show a sample → identify issues → write code. The user no longer has to pre-diagnose their own data, which was the real obstacle.
- Specified the tool (pandas) rather than leaving the stack to guesswork.
- Added verification (validation that cleaning worked) and a structural constraint (one commented step per concern) tied to the stated need for later modification.

**Patterns exercised:** decomposition (a protocol, not a monolith), context (unknown schema handled by sampling first), failure modes (the enumerated defect classes the code must handle).

**Teaching point:** the strongest improvement here was procedural, not lexical. Naming *when* the work starts ("I'll share a sample") converts an unanswerable request into a ready one.

---

## Anti-examples

Failures of the method, for contrast.

| Failure | What it looks like | Why it is wrong |
|---|---|---|
| Requirement smuggling | Adding "write unit tests" to a data-cleaning ask | The user asked for cleaning code, not a test suite |
| Inflation | Turning example 1 into a 400-word structured protocol | Simple question, professional clarity not a clinical guideline |
| Jargon shield | Swapping "clean up data" for "implement an idempotent ETL normalisation layer" | Obscures instead of clarifies; the user cannot verify it |
| Interrogation | Replying with six clarifying questions instead of a rewrite | The job is to reduce work, not transfer it back |
| Role costume | Prefixing example 3 with "You are a world-class data engineer" | The task already implies the expertise; the phrase changes nothing |
