---
name: ambitious-model-use
description: Elevate AI tasks with altitude, depth, and range.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [Delegation, Prompting, Strategy, Research]
---

# Ambitious Model Use: Altitude, Depth, Range

Diagnoses an AI task on three axes and rewrites the brief so the work aims at the outcome behind it, uses the instruments a field-leading expert would use, and pulls in fields the user would never have assembled alone. It does not reword prompts for clarity (that is `prompt-enhancer`) and it does not add theatre: role-play without new methods is a regression, not ambition. Stdlib only; the real dependency is access to raw data and tools, which the skill makes you name and check.

## When to Use

- "Help me be much more ambitious with this" / "what should I be asking it for instead?"
- "How would a top <profession> push the model further here?"
- "Which other fields, specialists, or tools should I pull in?"
- The user is doing high-leverage work (a review, a decision, a launch) at template-refresh quality.
- NOT for: plain prompt cleanup ("rewrite this so it's clearer"), ordinary requests to look at one more thing in a code review, or critiquing an argument's reasoning.

## Prerequisites

None to diagnose or write the brief. Execution may need access the user has to grant: a computer or shell, installable tools, raw data as files or via MCP connectors. Name what is missing rather than assuming it exists.

## How to Run

Work in the reply: diagnose, write the brief from `templates/brief.md` into a scratch path, verify it with `scripts/check_brief.py` through the `terminal` tool, then present it and wait for confirmation before executing. Load `references/examples.md` with `skill_view` before drafting when the task resembles a QBR, churn analysis, or a redesign.

## Quick Reference

| Dimension | Question | Strongest for | Weak for |
|---|---|---|---|
| **Altitude** | Deliverable, or the outcome behind it? | work that ends in a meeting or a decision | open creative work |
| **Depth** | Raw data and real instruments, or digested summaries? | any task the user wants done really well | nothing much |
| **Range** | Only the field named on the surface? | creative work | routine analysis |

Leverage order when time is short: Depth first (it changes the method), then Range (it changes who is working), then Altitude (it changes what success means).

## Procedure

1. **Create a task per step, each with a completion criterion.** A brief with steps that cannot be checked is not a brief.
2. **Diagnose all three dimensions.** Altitude: is the ask a deliverable or the outcome behind it? Depth: raw data and expert instruments, or pre-digested summaries? Range: is the task confined to the field its surface names?
3. **Pick the one or two dimensions with the largest gap.** Do not rewrite all three by reflex; the largest gap buys the most.
4. **Write the rewritten brief** from `templates/brief.md`: copy it to a scratch path with `write_file` (never edit the template in place), fill every section, and apply the matching technique set below.
5. **List the access the brief needs** (computer, installable tools, raw data via files or MCP connectors) and flag what is missing rather than silently substituting a summary.
6. **Name the outside judge:** a tool, metric, or held-out dataset the model runs. The model's own judgement does not count and must not be listed.
7. **Present steps 2-6 to the user and stop.** Execute only after they confirm, then apply the Depth and Range techniques yourself while doing the work.

### Altitude

- Ask the user "what do you want to happen next?" instead of assuming the goal. Only they can answer it. This is the one place asking beats inferring.
- Move from "fix crashes" to "keep the app crash-free". Durable outcomes need workflow changes first: crash-report access, a version-to-commit map, and machines to reproduce and verify fixes.
- Decompose open-ended goals ("go make money") into outcomes the model can verify.

### Depth

Models change vocabulary without changing methods. Insist on the instruments the best practitioners use.

- Demand databases, statistical models, simulations, or domain tools instead of markdown tables.
- Set an unreasonable target and call it reasonable: 5 s load time needed, ask for 200 ms. When the model calls it impossible, restate that it is solvable and have it keep going.
- Check assumptions against raw data adversarially: "We believe X. Try to reproduce that from the raw data."
- Produce new knowledge: build a simulation that reproduces historical data, then find the earliest unknown predictive signal and test it on held-out data.

Depth meta-prompt, four questions asked before any rewrite (adapt freely):

> (1) What would a top professional in this field do here that I am not asking for? (2) What rawest material would they start from, instead of what has already been digested for me? (3) Which specific methods and tools would they use? (4) What, other than you or me, would show the result is right? Then rewrite my prompt to ask for exactly that. Deeper, not bigger.

### Range

Draw on fields that were too expensive to assemble before.

- Replace nouns with verbs: a quarterly review becomes "getting busy people to believe a story about cause and effect and to decide under uncertainty in 30 minutes".
- Assemble the crew: name the specialists you would summon if the stakes were extreme (analyst, journalist, editor, motion designer, plus a red team such as a short-seller or forensic accountant).
- Have the model do what each specialist does, with the tools each would use, including tools from outside the task's field (Blender for an interior design). Role-play makes the transcript weirder without improving the outcome.
- Run the crew as parallel sub-agents where the environment supports it, each applying one field's methods. In Hermes that is `delegate_task` with one task per specialist.

## Pitfalls

- **Bigger instead of deeper.** More sections, more tables, same methods. If the method did not change, Depth failed.
- **Vocabulary swap.** "Mixed-effects model" written where a markdown table still sits. Check that the artifact produced matches the method named, not the word.
- **Costume drama.** "Act as a panel of experts" with no new instruments. Every crew member must bring a tool or a check, not an accent.
- **Self-judging.** "The model will verify its own output" is not an outside judge. Use the same metric twice and it agrees with itself.
- **Executing before confirmation.** The user confirms the brief. Ambition that spends their budget on the wrong target is a net loss, and much of this work is expensive to run.
- **Applying Altitude to creative work.** "What do you want to happen next" flattens open creative tasks. Use Range there.
- **Assuming access.** Raw logs, installable tools, and MCP connectors often are not there. Flag the gap instead of producing a confident summary of what the data probably says.
- **One dimension only, by habit.** If the diagnosis shows two large gaps and the brief fixes one, you left leverage on the table.

## Verification

Save the filled template with `write_file` to a scratch path, then run the gate through the `terminal` tool:

```bash
python3 ~/.hermes/skills/productivity/ambitious-model-use/scripts/check_brief.py /tmp/brief.md
```

It exits 0 only when the brief has an outcome, a per-dimension diagnosis, at least one step with an explicit done-when criterion, an access list, and an outside judge that is not the model itself. Anything else is a rewrite, not an elevation.
