# SkillOpt & SkillOpt-Sleep Methodology

Reference notes on Microsoft's SkillOpt framework ([paper](https://arxiv.org/abs/2605.23904), [repo](https://github.com/microsoft/SkillOpt)) and how its self-improving skill loop maps to agent architectures like Hermes.

## Core SkillOpt Concept

Treat natural-language skill documents (`SKILL.md`) as the **trainable state** of a frozen LLM agent. Optimize skills through epoch-based trajectory rollouts, reflection, bounded edits, and held-out validation gates — without fine-tuning model weights.

## SkillOpt-Sleep Pipeline (Deployment Companion)

SkillOpt-Sleep operates on real coding-agent sessions (Cursor, Claude Code, Codex) through a 4-stage pipeline:

1. **Harvest & Mine:** Collect local session transcripts and mine replayable task instances where errors, retries, or workarounds occurred.
2. **Reflect & Propose:** An optimizer model analyzes trajectories against the target skill, generating bounded diff candidates (e.g. adding pitfalls, clarifying sequence, capping scope).
3. **Validation Gate:** Candidate skills are replayed against held-out or mined task benchmarks. Candidates are **accepted only if they strictly improve validation scores** over the baseline skill.
4. **Staged Adoption:** Proposed updates are placed in a staging buffer for user review (`skillopt-sleep adopt`) rather than auto-applying immediately. Rejected proposals are retained in a negative feedback buffer to prevent re-proposing failed edits.

## Mapping to Hermes Architecture

| SkillOpt Stage | Hermes Native Equivalent | Status / Integration Path |
|---|---|---|
| Session Harvesting | Session DB + `session_search` (FTS5) | Native FTS5 search |
| Failure Reflection | `skill-friction-detector` cron | Scheduled transcript scan for hard friction signals |
| Bounded Edits | `skill_manage(action='patch')` | Small diffs, pitfall additions preferred |
| Task Replay / Gate | `delegate_task` twin subagents | Run baseline vs candidate on mined task; score tool calls & errors |
| Staged Adoption | Memory/skill Write-Approval staging (#63651, #67546) | Headless staging + gateway buttons / Telegram review |
| Rejected Edit Buffer | `evals/rejected.json` or `references/` log | Inject past rejected diffs into future optimizer prompts |

## Practical Guidelines for Agent Skill Optimization

- **Prefer Pitfalls Over Overhauls:** Capping errors and documenting pitfalls provides higher ROI and lower regression risk than rewriting working commands.
- **Isolate Replay-Safe Tasks:** Replay validation is only safe on read-only/local tasks (file reads, parsing, linting, tests). Side-effectful tasks (posts, emails, deploys) cannot be safely replayed; judge those via LLM heuristic or user review.
- **Negative Feedback Buffering:** Maintain a log of failed/rejected skill patches so future optimization passes do not repeat the same edits.
