---
name: prompt-enhancer
description: Rewrite vague requests with expert-level framing.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [Prompting, Rewriting, Framing, Delegation]
---

# Expert Prompt Enhancer

Rewrites a prompt written by a non-specialist into the form a domain expert would use to make the same request, so the user gets expert framing without learning the domain vocabulary. It preserves what is asked and improves only how it is asked; it does not author system prompts, review skills, or port prompts between model vendors. Pure prose work, no dependencies.

## When to Use

- "Improve this prompt", "make this prompt better", "refine my prompt", "rewrite this request".
- The user is hand-writing an instruction for another AI (or a colleague) and wants it to land.
- A request in the conversation is so vague that executing it would mean guessing at scope.
- A user pastes a one-liner and asks what an expert would actually ask.
- NOT for: authoring or migrating system prompts, writing `SKILL.md` files (use `writing-skills`), or vendor-specific prompt tuning for one Claude model.

## Prerequisites

None. No API keys, no scripts. The only input is the original prompt text plus any context the user already gave.

## How to Run

Infer the target from the conversation; if the user gave a prompt inside a message, that is the input. Produce the rewrite in the reply, then save the pair with `write_file` only when the user wants a record or is iterating across versions.

## Quick Reference

Expert requests differ from novice requests in five predictable ways:

| Pattern | Novice | Expert |
|---|---|---|
| **Precision** | "make it faster" | "optimise page load performance" |
| **Decomposition** | single vague request | broken into logical components |
| **Constraints** | unstated | explicit limits, trade-offs, success criteria |
| **Context** | missing | system fit, standards, prior attempts |
| **Failure modes** | ignored | anticipated and specified |

Role framing ("As a database architect, review this schema") is an optional tone lever, not a core pattern. Apply it only when one professional viewpoint sharpens the request.

Full before/after worked examples: `references/worked-examples.md` (load with `skill_view` when the user wants to see the method demonstrated or asks for examples).

## Procedure

1. **Name the domain and who professionally handles this.** That determines the terminology, standards, and mental models that apply. "My back hurts" is a primary-care triage question, not a diagnosis request.
2. **Find the core intent under the imprecise language.** Ask what the user wants to achieve or understand, not what words they used. "Clean up my data" means "identify quality defects and fix them with validation", not "run a formatter".
3. **Split the implicit into two buckets.** Gaps fillable with a reasonable default (fill them silently) versus genuine ambiguities where a wrong guess is expensive (surface those). Do not interrogate the user for things you can default.
4. **Reframe with the five patterns.** Precision, decomposition, constraints, context, failure modes. Add role framing only if it earns its place.
5. **Match complexity to the task.** A simple question needs professional clarity, not PhD complexity. A two-sentence ask should not become a 200-word spec.
6. **Deliver the rewrite, then note only the non-obvious.** If you filled a gap, or a different framing would also serve, say so in one or two lines after the rewrite.

## Constraints

- **Preserve intent absolutely.** Elevate how it is asked, never what is asked. Same goal, same deliverable, same audience.
- **Do not invent requirements.** Fill obvious gaps with reasonable defaults; never add constraints the user did not imply (a word count they never mentioned, a stack they did not name).
- **Assume rather than interrogate.** The point is to save the user work. Surface ambiguity only when guessing wrong would cost significantly more than asking.
- **Correct terminology, not impressive terminology.** Domain language clarifies. Jargon that obscures or intimidates fails the job.
- **Do not over-format the output.** A plain rewrite is the default. Explanatory notes are for non-obvious choices, not for every edit.

## Pitfalls

- **Inflation.** Turning "summarise this" into a five-part research brief. If the rewrite is more than ~4x the original for a simple ask, cut it.
- **Requirement smuggling.** The most common failure: adding "include tests", "use TypeScript", "cite sources" when the user never asked. Defaults are for gaps, not for preferences you hold.
- **Role-framing as a crutch.** "You are a world-class expert in X" adds nothing when the task already implies the expertise. Use it when a specific viewpoint changes the answer.
- **Ambiguity dumps.** Listing six clarifying questions defeats the purpose. At most one flag, and only for a decision that changes the outcome.
- **Explaining every line.** Notes after the rewrite should cover assumptions and alternatives, not narrate the transformation.
- **Losing the ask.** Reread the original last: every noun and verb it contained must survive in the rewrite.
- **Wrong menu item.** System-prompt authoring, skill authoring, and model-specific prompt migration are out of scope; route those elsewhere.

## Verification

Save the pair and check the two gates with one command through the `terminal` tool:

```bash
python3 - <<'PY'
orig = open('/tmp/prompt-orig.txt').read().split()
new  = open('/tmp/prompt-new.txt').read().split()
print(f'orig={len(orig)} new={len(new)} ratio={len(new)/max(len(orig),1):.1f}x')
PY
```

Pass conditions, both required:

1. **Intent gate** — reading only the rewrite, a stranger asks for the same thing the original asked for. Nothing new to do, nothing dropped.
2. **Ratio gate** — the rewrite stays under ~4x the original's length for a simple request. Above that, you added scope, not clarity.
