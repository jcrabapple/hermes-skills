# Chapter 1: Meta, Define & Plan Phases

Distilled from `skills/using-agent-skills/`, `skills/interview-me/`, `skills/idea-refine/`, `skills/spec-driven-development/`, `skills/constraint-driven-development/`, and `skills/planning-and-task-breakdown/`.

---

## 1. Meta Routing & Core Operating Rules (`using-agent-skills`)

### Phase Decision Tree
- **Unsure what user actually wants / underspecified ask** -> `interview-me`
- **Rough concept needing divergent/convergent variants** -> `idea-refine`
- **New project, feature, or multi-file change (>30 min)** -> `spec-driven-development`
- **No written quality bar or agent silencing checks** -> `constraint-driven-development`
- **Validated spec needing implementable units** -> `planning-and-task-breakdown`
- **Implementing slices** -> `incremental-implementation` + `test-driven-development` (+ `context-engineering`, `source-driven-development`, `doubt-driven-development`, `frontend-ui-engineering`, `api-and-interface-design`)
- **Runtime/bug verification** -> `browser-testing-with-devtools`, `debugging-and-error-recovery`
- **Merge gates** -> `code-review-and-quality`, `code-simplification`, `security-and-hardening`, `performance-optimization`
- **Shipping & ops** -> `git-workflow-and-versioning`, `ci-cd-and-automation`, `deprecation-and-migration`, `documentation-and-adrs`, `observability-and-instrumentation`, `shipping-and-launch`

### Six Non-Negotiable Operating Behaviors
1. **Surface Assumptions:** State explicit numbered assumptions (`ASSUMPTIONS I'M MAKING: 1... 2... 3... -> Correct me now or I'll proceed with these.`) before non-trivial work.
2. **Manage Confusion Actively:** Stop immediately on conflicting specs vs. code; name the discrepancy and wait for resolution.
3. **Push Back When Warranted:** Reject sycophancy; state concrete, quantified downsides (e.g., `+200ms latency`) and propose alternatives.
4. **Enforce Simplicity:** Ask whether 1,000 lines can be 100 and whether abstractions earn their complexity.
5. **Maintain Scope Discipline:** Never delete unfamiliar comments, refactor orthogonal systems, or add unrequested features.
6. **Verify, Don't Assume:** Clear both per-task acceptance criteria and the repo-wide Definition of Done (`references/definition-of-done.md`).

---

## 2. Intent Extraction (`interview-me`)

- **Trigger:** Ask lacks at least one of **who**, **why now**, **success metric**, or **binding constraint**; or user invokes `"interview me"` / `"grill me"`. Never run in non-interactive CI/autonomous loops.
- **Step 1 — Hypothesize + Confidence (0–100%):** State a one-sentence `HYPOTHESIS:` and `CONFIDENCE: ~X%` (if `<70%`, append a one-line reason listing what is unresolved).
- **Step 2 — One Question at a Time + Guess:** Format strictly as `Q: <single question>` followed by `GUESS: <hypothesis + reasoning>`. Never batch 3+ questions.
- **Step 3 — Probe "Want vs. Should Want":** When the user gives sophistication-signaling or convention answers (`"scalable"`, `"clean"`, `"standard"`), ask: *"If you didn't have to justify this to anyone, what would you actually want?"*
- **Step 4 — Structured Restate (5–8 lines):**
  - `Outcome`, `User`, `Why now`, `Success`, `Constraint`, and mandatory `Out of scope`.
- **Step 5 & 6 — Explicit Yes & Terminal Turn Stop Rule:**
  - Reject `"whatever you think"`, `"sounds good"`, or `"sure, let's go"` as delegation/polite exits; re-ask with two concrete choices.
  - **95% Confidence Stop Test:** *Can I predict the user's reaction to the next three questions I would ask?*
  - **Terminal Turn Rule:** Once confirmed with an explicit `"yes"`, deliver the Statement of Intent (optionally offer `docs/intent/[topic].md`), and **STOP THE TURN IMMEDIATELY** without calling tools or starting downstream specs.

---

## 3. Divergent/Convergent Ideation (`idea-refine`)

- **Phase 1 — Understand & Expand (Divergent):**
  - Restate as a crisp *"How Might We [outcome] for [user] without [constraint]?"* statement.
  - Ask 3–5 sharpening questions (who, success, constraints, prior attempts, why now).
  - Generate **5–8 variations** (never 20+ shallow ones) using lenses: **Inversion**, **Constraint removal**, **Audience shift**, **Combination**, **Simplification (10x simpler)**, **10x scale**, **Expert lens**, plus selective frameworks (**SCAMPER**, **First Principles**, **JTBD**, **Analogous Inspiration**).
- **Phase 2 — Evaluate & Converge:**
  - Cluster into 2–3 distinct directions and stress-test against:
    1. **User Value:** Painkiller (acute, frequent, existing workarounds) vs. Vitamin.
    2. **Feasibility:** Known-hard vs. novel research problems, external dependencies, time-to-value.
    3. **Differentiation (strongest to weakest):** New capability > 10x improvement > New audience > New context > Better UX > Cheaper.
  - Run an **Assumption Audit** (*Must Be True / Dealbreakers*, *Should Be True*, *Might Be True*) and a **12-month Pre-mortem**.
- **Phase 3 — Sharpen & Ship:**
  - Output one-pager (`docs/ideas/[idea-name].md` upon confirmation) with Problem Statement, Recommended Direction, Key Assumptions to Validate, MVP Scope (one job, riskiest assumption first), and mandatory **Not Doing (and Why)** list.

---

## 4. Specification Workflow (`spec-driven-development`)

- **Gated Pipeline:** `[Phase 0: Scope Check] -> SPECIFY -> PLAN -> TASKS -> IMPLEMENT` (human review gate at every transition).
- **Phase 0 — Scope Check & Capability Map:**
  - Triggered only when a single request bundles multiple independently testable capabilities (e.g., `identity`, `billing`, `notifications`, `reporting`).
  - Propose a **Capability Map** table (`Module id` in permanent kebab-case, `Responsibility`, `Depends on`, and acyclic `Build order`). Gate on human approval, then write per-module specs (`SPEC-<module-id>.md`).
- **Phase 1 — Specify (Six Core Areas in `SPEC.md`):**
  1. **Objective** (what, why, user stories, reframed quantitative success criteria, e.g., `LCP < 2.5s`, `CLS < 0.1`).
  2. **Commands** (exact executable build, test, lint, dev commands with flags).
  3. **Project Structure** (directory layout roles).
  4. **Code Style** (concrete code snippet over prose).
  5. **Testing Strategy** (framework, paths, levels, coverage).
  6. **Three-Tier Boundaries:** **Always do** (run tests, validate inputs), **Ask first** (DB schema changes, new deps, CI edits), **Never do** (commit secrets, edit vendor dirs, delete failing tests).
- **Terminal Turn Stop Rule:** After saving `SPEC.md`, summarize open questions, request approval, and **STOP THE TURN IMMEDIATELY**. Never start planning or coding in the same turn.

---

## 5. Quality Bar Contract (`constraint-driven-development`)

- **Process:**
  1. **Detect first:** Inspect `package.json`/`pyproject.toml`/`go.mod`/`Cargo.toml`, test runners, linters, coverage, CI, and agent dirs before asking anything.
  2. **Four Intake Questions (with defaults):**
     - `Q1 (Dimensions beyond floor):` Default `(a) Test coverage on new code` + `(b) Security scanning`.
     - `Q2 (Block vs. Warn mid-task):` Default `Block on floor, warn on others for 2 weeks`.
     - `Q3 (Target numbers vs. Ratchet):` Default `Measure today's baseline and hold that line (ratchet, 0.5% tolerance)`.
     - `Q4 (Slowest check budget):` Default `90s at task end, unlimited in CI`.
  3. **Write `CONSTRAINTS.md`:** Includes **Floor**, **Enforced with numbers** (every row must name a runnable command in `Checked by`), **Measured, not yet enforced** (ratchets), and **Exceptions** (requires ID, Rule, Path, Reason, Owner, and Expires `<= 90 days`). Reference `CONSTRAINTS.md` in `AGENTS.md` / `CLAUDE.md`.
- **Sane Default Thresholds:**
  - Changed-line coverage `>= 80%`; project coverage `today's value (must not fall)`; mutation score `>= 60%` (80% mature); deps `zero High+`; LCP `<= 2500ms`; CLS `<= 0.1`; axe-core `zero critical/serious`; exception lifetime `90 days`.
- **Stage Budgets:**
  - `check:fast` (BUILD / every edit, `<5s`, diff-scoped): `tsc --noEmit`, lint, `gitleaks detect --redact --no-banner`, floor guard.
  - `check:task` (VERIFY / task end, `<90s`): `check:fast` + test runner with diff coverage.
  - `check:full` (REVIEW & CI): `check:task` + `semgrep scan --config p/default` + `osv-scanner scan source -r .` + `stryker` (diff-scoped) + `lighthouse`/`axe` (if running URL exists).
- **Five Diff Moves Checked by `scripts/floor-guard.mjs` (Exit `0` clean, `1` violation, `2` git/base error):**
  1. Weakened or removed threshold/rule in `CONSTRAINTS.md`.
  2. Test made easier (`.skip`, `.todo`, `xit`, `@pytest.mark.skip`, deleted test file, or removed `expect`/`assert`/`should`).
  3. Silenced checker (`@ts-ignore`, `@ts-nocheck`, `eslint-disable`, `biome-ignore`, `# noqa`, `# type: ignore`, `istanbul ignore`, `nosemgrep`, `gitleaks:allow`, `Stryker disable`).
  4. Unfinished work (`throw new Error("Not implemented")`, empty `catch {}`, `TODO`, `pass # stub`).
  5. New `| W1 |` / `| E1 |` exception row added to `CONSTRAINTS.md`.

---

## 6. Task Decomposition (`planning-and-task-breakdown`)

- **Read-Only Plan Mode:** Map the bottom-up dependency graph (`DB schema -> API models -> API endpoints -> Frontend client -> UI`) and write `tasks/plan.md` + task list target (`tasks/todo.md` default, or designated external tracker like Linear/GitHub Issues/beads).
- **Never Overwrite Incomplete Plans:** If `tasks/plan.md` or `tasks/todo.md` already exists with unchecked tasks for different work, **STOP and ask** before touching it.
- **Vertical Slicing over Horizontal Slicing:** Each task delivers one narrow end-to-end testable user path (schema + API + UI for one action), not an entire horizontal layer.
- **Task Sizing Rules:**
  - **XS** (1 file) | **S** (1–2 files) | **M** (3–5 files) | **L** (5–8 files, split recommended) | **XL** (8+ files, **must split**).
  - Split any task taking `>1 session (~2h)`, needing `>3 acceptance bullets`, touching `2+ independent subsystems`, or containing `"and"` in its title.
  - Insert verification checkpoints after every **2–3 tasks**; schedule high-risk tasks early (fail fast).
