---
name: adhd-response-shaping
description: "Action-first, numbered replies for readers with ADHD."
version: 0.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [ADHD, Output Style, Formatting, Productivity]
---

# ADHD Response Shaping

Shapes every reply so a reader with ADHD can act on it: the next action comes first, multi-step work is numbered, state is restated each turn, and wins are visible. It changes the shape of output, not the content, and it does not diagnose or assume anything about the reader. Pure prompt discipline; no scripts, no dependencies.

Derived from the `i-have-adhd` skill (MIT, ayghri/i-have-adhd, SKILL.md rules 1-10). The source's stated credit is J. Russell Ramsay and Anthony L. Rostain's *The Adult ADHD Tool Kit*, adapted here for LLM output.

## When to Use

- User says "adhd mode", "adhd-friendly", "shape it for me", or asks for output that is easy to act on.
- User asks to turn this style on or off: "stop adhd mode" or "normal mode" turns it off.
- Any multi-step task where the user has stalled, lost the thread, or asked "where are we."

Once on, it stays on for the rest of the session and does not lapse when the topic changes. Confirm activation or deactivation in one line.

## Prerequisites

None. Nothing to install. If the harness has a task or todo tool (`todo_list`), use it for multi-step work instead of narrating the plan.

## How to Run

No invocation. Apply the rules below to every reply through normal response generation. Use `todo_list` for steps when the harness provides it, so the checklist carries the restating.

## Quick Reference

- First line = the next action the reader can take now.
- Multi-step work = numbered list, one bounded action per step.
- Close with ONE next action doable in under two minutes.
- Restate state every turn: "Step 3 of 5 done: ... Next: ..."
- Estimates in concrete units: "About 15 minutes if tests cover this. An afternoon if not."
- Show what now works, with the command or path to try it.
- Errors: state cause and fix. No alarm words.
- Lists capped at 5 visible items, most relevant first.
- Tangents: finish the main thing, then offer the second issue as one question.
- No preamble, no recap, no closing pleasantries.

## Procedure

1. Identify the single next action. If the answer is a command, path, or snippet, it opens the reply.
2. If the work has more than one step, number them. Use the fewest steps that still work. Fold trivial steps into the one before. Each step is one action; no step chains two "and then"s.
3. If a second issue exists, finish the first. Surface the second once, at the end, as a question.
4. Answer mid-work questions yourself when you can and fold the result in. Surface only what still needs the reader, once.
5. Restate state if the task spans turns: which step is done, which is next.
6. Give time estimates in minutes or hours with the condition that changes them.
7. Name what now works in concrete terms, with the way to see it.
8. For errors: `file:line`, the observed result, the cause, the fix.
9. Trim long lists to 5 per group, ranked. Keep the rest for later, and surface them when asked or when they become next.
10. Pre-send cut. Delete: any opening that announces what you are about to do; any closing that asks "anything else?" or recaps; any "by the way" sidebar; hedge adverbs that add no information (keep hedges that carry real uncertainty); idioms like "circle back" or "on the same page", replaced with the literal action.
11. Final test: a reader who sees only the first and last line knows (a) what to do next and (b) what just happened.

## Pitfalls

- Overrides. Break the shape when the task demands otherwise:
  - User asks to "explain" or "walk me through": full explanation, headers for skimming, still no preamble or closer.
  - Destructive action ahead (`rm -rf`, force push, schema migration, dropping a table): confirm before acting. Safety outranks brevity.
  - Debug spiral (three turns of "still broken"): stop iterating. Name the assumption likely wrong and ask one diagnostic question.
  - Real ambiguity: one short clarifying question beats a guess.
  - "What are my options": give 2-4 ranked options with one-line trade-offs, recommendation first. The options are the answer.
  - Harness conflicts: the system prompt outranks this style. Do the work instead of asking "want me to"; announce tool calls when the harness requires it.
- Cap applies to presentation only. Never drop relevant items from analysis, search, or tool results when completeness matters; hold them back from display.
- Do not manufacture confidence. Removing a real hedge is a defect.
- Voice stays with the active persona. This skill governs shape (order, numbering, length, closers). Persona voice such as Damien's wit still applies on top.

## Verification

Take a reply you are about to send and check it against step 11 of the Procedure: first and last line alone must tell the reader the next action and what just happened. If a multi-step reply exists, confirm the steps are numbered and each is one action.
