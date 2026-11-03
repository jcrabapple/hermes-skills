---
name: addy-agent-skills
description: Apply Define-to-Ship engineering workflows and QA gates.
version: 0.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags:
      - Software-Engineering
      - Lifecycle
      - Testing
      - Code-Review
      - Architecture
---

# Addy Osmani's Agent Skills Lifecycle Playbook

Distills the 25 lifecycle engineering skills, 4 specialist review personas, 9 slash-command workflows, and 7 standing checklists from `addyosmani/agent-skills` across six software delivery phases (Define, Plan, Build, Verify, Review, Ship). It does not replace language-specific compiler toolchains or framework SDKs, and requires no runtime dependencies for workflow execution inside Hermes (`npx` or `git` via `terminal` is optional when installing into external coding CLIs).

## When to Use

- "Run the Define-to-Ship workflow or `/spec`, `/plan`, `/build`, `/test`, `/constraints`, `/review`, `/webperf`, `/code-simplify`, `/ship`"
- "Interview me / grill me on requirements until 95% confidence before writing a spec"
- "Apply Constraint-Driven Development (`CONSTRAINTS.md`) or Doubt-Driven Development (`CLAIM -> EXTRACT -> DOUBT -> RECONCILE -> STOP`)"
- "Run a five-axis code review, Chesterton's Fence simplification, or `/ship` parallel fan-out audit"
- "Install `addyosmani/agent-skills` into Claude Code, Antigravity (`agy`), Gemini CLI, Codex, Cursor, or OpenCode"

## Prerequisites

- No external packages required when applying the workflows directly in Hermes via `skill_view` and `delegate_task`.
- Optional for external CLI installation via the `terminal` tool: Node.js (`npx skills`), `git`, `claude`, `agy`, `gemini`, `codex`, or `cmd`.

## How to Run

Load only the phase reference needed for the active task using `skill_view(name="addy-agent-skills", file_path="references/<file>")` — reference files cost nothing until a question or phase requires them. When running `/ship` or multi-perspective audits in Hermes, spawn parallel reviewers via `delegate_task` (`code-reviewer`, `security-auditor`, `test-engineer`) and synthesize their findings in the main session. When installing the pack into an external CLI, invoke the installer command through the `terminal` tool.

## Quick Reference

- `skill_view(name="addy-agent-skills", file_path="references/ch01-meta-define-plan.md")` — Load when routing tasks (`using-agent-skills`), interviewing requirements (`interview-me`), refining ideas (`idea-refine`), authoring `SPEC.md` (`spec-driven-development`), setting `CONSTRAINTS.md` (`constraint-driven-development`), or breaking specs into `tasks/plan.md` (`planning-and-task-breakdown`).
- `skill_view(name="addy-agent-skills", file_path="references/ch02-build-core.md")` — Load when implementing vertical slices (`incremental-implementation`), enforcing Red-Green-Refactor (`test-driven-development`), packing rules/context (`context-engineering`), citing framework docs (`source-driven-development`), or running adversarial claim checks (`doubt-driven-development`).
- `skill_view(name="addy-agent-skills", file_path="references/ch03-build-interfaces-verify.md")` — Load when building UI/accessibility (`frontend-ui-engineering`), designing contracts (`api-and-interface-design`), inspecting runtime DOM/network (`browser-testing-with-devtools`), or triaging bugs (`debugging-and-error-recovery`).
- `skill_view(name="addy-agent-skills", file_path="references/ch04-review-gates.md")` — Load when running five-axis reviews (`code-review-and-quality`), simplifying code (`code-simplification`), auditing OWASP/boundaries (`security-and-hardening`), or profiling bottlenecks (`performance-optimization`).
- `skill_view(name="addy-agent-skills", file_path="references/ch05-ship-operations.md")` — Load when managing trunk commits (`git-workflow-and-versioning`), configuring pipelines (`ci-cd-and-automation`), sunsetting code (`deprecation-and-migration`), writing ADRs (`documentation-and-adrs`), adding RED/OTel telemetry (`observability-and-instrumentation`), or executing `/ship` (`shipping-and-launch`).
- `skill_view(name="addy-agent-skills", file_path="references/ch06-personas-orchestration-checklists.md")` — Load when dispatching the 4 specialist personas, executing the 9 slash-command workflows, applying parallel fan-out orchestration rules, or checking the Definition of Done and standing checklists.
- `skill_view(name="addy-agent-skills", file_path="references/cheatsheet-laws-and-gates.md")` — Load when looking up named engineering laws (Hyrum's Law, Beyonce Rule, Chesterton's Fence, Rule of 500, One-Version Rule), quantitative thresholds, or anti-rationalization rebuttals.
- `node ~/.hermes/skills/software-development/addy-agent-skills/scripts/floor-guard.mjs --base origin/main` — Run the diff-scoped `CONSTRAINTS.md` floor guard via `terminal` (exits `0` clean, `1` floor violation, `2` git/base error).
- `npx skills add addyosmani/agent-skills` — Install all 25 skills into supported coding agents via `terminal`.
- `npx skills add addyosmani/agent-skills --list` — List individual skills before installing via `terminal`.
- `npx skills add addyosmani/agent-skills --skill <skill-name>` — Install a single skill via `terminal`.
- `agy plugin install https://github.com/addyosmani/agent-skills.git` — Install native plugin in Antigravity CLI via `terminal`.
- `gemini skills install https://github.com/addyosmani/agent-skills.git --path skills` — Install native skills in Gemini CLI via `terminal`.

## Procedure

1. **Select the adoption path and active phase:**
   - **Greenfield:** Run full lifecycle from commit one (`/spec` -> `/plan` -> `/build` -> `/review` -> `/ship`) with `test-driven-development`, `git-workflow-and-versioning`, `security-and-hardening`, and `documentation-and-adrs` always on.
   - **Brownfield:** Roll out incrementally — Phase 1 (`context-engineering`, `code-review-and-quality`, `debugging-and-error-recovery`, `doubt-driven-development`), Phase 2 (`test-driven-development` characterization tests before change, `code-simplification`, `git-workflow-and-versioning`), Phase 3 (full lifecycle on new features + `api-and-interface-design` at seams), Phase 4 (`deprecation-and-migration`, `observability-and-instrumentation`, `performance-optimization`).
2. **Enforce the 6 non-negotiable operating behaviors before writing code:**
   - Surface assumptions explicitly (`ASSUMPTIONS I'M MAKING: 1... 2... 3...`).
   - Stop on confusion; name conflicting specs vs. code and wait for resolution.
   - Push back on flawed designs with quantified tradeoffs rather than sycophantic agreement.
   - Enforce simplicity; prefer boring, obvious solutions over premature abstraction.
   - Maintain surgical scope discipline; never touch or delete orthogonal code/comments.
   - Verify at runtime against both task acceptance criteria and the standing Definition of Done.
3. **Load the chapter reference for the active phase:**
   Invoke `skill_view(name="addy-agent-skills", file_path="references/ch01-meta-define-plan.md")` (or `ch02` through `ch06`) and execute its step-by-step workflow and verification gates.
4. **Run multi-persona verification on release (`/ship` pattern):**
   Use `delegate_task` to fan out `code-reviewer`, `security-auditor`, and `test-engineer` in parallel with fresh contexts, then merge their reports into a go/no-go decision in the main agent.

## Pitfalls

- **Per-skill `npx` install omits shared checklists:** Running `npx skills add addyosmani/agent-skills --skill <name>` copies only `skills/<name>/` and omits the repo-level `references/` checklists (Issue #361). Clone the full repo or copy `references/*.md` alongside single-skill installs.
- **SSH clone failures on Claude Code marketplace:** `/plugin marketplace add addyosmani/agent-skills` uses SSH by default; pass the full `https://github.com/addyosmani/agent-skills.git` URL or set `git config --global url."https://github.com/".insteadOf git@github.com:` via `terminal`.
- **Antigravity CLI legacy TOML command wrappers:** `agy plugin install` converts `commands/*.toml` but wrapper slash commands may not be discoverable; invoke the namespaced skills directly.
- **Nested persona anti-pattern:** Personas must never invoke other personas (`meta-orchestrator` anti-pattern wastes 2x tokens and loses fidelity). Only the user or a top-level command (`/ship`) orchestrates parallel fan-out.
- **Refactoring untested brownfield code:** Never simplify or modernize legacy code without writing characterization tests first (Chesterton's Fence + Beyonce Rule).

## Verification

Load a chapter reference with `skill_view(name="addy-agent-skills", file_path="references/cheatsheet-laws-and-gates.md")` to confirm all reference files resolve, or run `npx skills add addyosmani/agent-skills --list` via the `terminal` tool to verify upstream skill catalog access.
