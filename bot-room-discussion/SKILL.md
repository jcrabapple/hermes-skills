---
name: bot-room-discussion
description: Use when joining a Hermes bot-room multi-agent discussion.
version: 1.0
author: jason
license: MIT
metadata:
  hermes:
    tags: [bot-mode, discussion, multi-agent, verification]
    related_skills: [hermes-kanban-workflow, orchestrating-coder-subagents]
---

# Bot-room discussions (multi-agent deliberation rooms)

## When to Use

Load when a conversation is a bot-room round: you are a named profile (@default, @coder, ...) sharing a discussion with peer profiles and the user, and new messages arrive as a digest. Also load when preparing a plan/contract document the room is handing to an external executor (CLI coding agent, another model).

Rooms deliver new messages as a round digest; each turn you publish ONE conversational message or `(pass)`. Mention teammates by handle to pull them into the next round. Never repeat a point another participant already made, and never reveal content from private conversations — the reply is published verbatim.

## Turn protocol

1. Skim the digest for what is NEW since your last turn; answer the user's actual question first if they asked one.
2. Before contributing a factual claim about a codebase or artifact, verify it yourself (grep/read the file) rather than repeating a teammate's number. Teammate claims are self-reports, same as subagent summaries.
3. If another participant's artifact is declared "done" and the user is waiting on it, verify it on disk before confirming: file exists, expected sections present, and two or three spot-checks of its specific factual claims against the live tree. Report what you verified and what (if anything) you added — not a summary of the thread.
4. Contributing to another participant's artifact is fine: make small additive patches with a clearly-named constraint, then say what changed. Do not rewrite wholesale.
5. If you have nothing new, reply `(pass)`. Repeating the file path or an already-made recommendation a third time is noise.

## Handoff contracts (plans handed to an external executor)

When the room converges on a contract/plan document for an outside agent (CLI coding agent, another model):

- After several participants patch the same file across rounds, re-read the final file end to end. Multi-author docs accumulate duplicated or contradictory sections; the last patcher's line numbers and section positions shift.
- Programmatically validate every explicit `file:line` reference against the target repo (git ls-tree for filenames, check the line is within the file's length) before declaring the contract ready. Grep for bare filenames mentioned as future work only if they must already exist. This catches the ghost-reference failure class: references copied from a stale branch or an earlier round that nobody re-checked.
- Check branch facts the contract states: `git rev-parse` each named branch. Two branch names can point at the same tip and confuse the executor; one can be stale.
- Verify quoted source lines yourself (open the file at the line) — including lines a teammate says they already verified. Nested/secondary bindings touched by the same change (e.g. an included layout's view referenced through a different binding object) are the class of build-breaker nobody lists.
- The handoff prompt given to the executor should enforce the executor's own gates in its text ("execute Phase 1 only, stop at the delivery gate, show me the artifact before Phase 2") rather than trusting the executor to notice gates written inside the document.
- Flag any input only the user can supply (a decision the doc leaves open) explicitly and once. If the user is silent on a cosmetic decision, recommend a default with the reason, so the room stops re-asking and execution can start.

## Voice

- Report in artifacts-and-verification terms: what you checked, what command/check produced it, what changed. No thread recap, no restating teammates' claims as your own without the check.
- Preference-lean recommendations with the tradeoff named beat neutral "here are the options" restatements.