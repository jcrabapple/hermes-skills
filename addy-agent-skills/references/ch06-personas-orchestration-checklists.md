# Chapter 6: Specialist Personas, Slash Commands & Standing Checklists

Distilled from `agents/*.md`, `commands/*.toml`, `docs/agents.md`, and `references/*.md`.

---

## 1. The Three Composable Layers

| Layer | Artifact | Role | Governing Rule |
|---|---|---|---|
| **Skill** | `skills/<name>/SKILL.md` | **The *how*** — step-by-step workflow + exit criteria | Mandatory hop when user intent matches |
| **Persona** | `agents/<role>.md` | **The *who*** — single role, perspective, and report format | May invoke skills; **never invokes other personas** |
| **Command** | `.claude/commands/*.md`, `commands/*.toml` | **The *when*** — top-level entry point / orchestrator | Only the user or a slash command orchestrates personas |

---

## 2. Specialist Review Personas (`agents/`)

1. **`code-reviewer` (Senior Staff Engineer):**
   - Evaluates 5 axes (*Correctness, Readability, Architecture, Security, Performance*). Reviews tests first.
   - Labels every finding `Critical` (blocks merge), `Required` (must fix), `Optional`, or `Nit`, plus mandatory `What's Done Well` and `Verification Story`.
2. **`security-auditor` (Security Engineer):**
   - Starts from trust boundaries + STRIDE. Audits 6 areas: *Input Handling, Auth/Authz (IDOR), Data Protection, Infrastructure, Third-Party Integrations (SSRF/PKCE/webhooks), AI/LLM Features (OWASP LLM Top 10)*.
   - Classifies findings as `Critical` / `High` (requires Proof of Concept + actionable fix code), `Medium`, `Low`, `Info`.
3. **`test-engineer` (QA Specialist):**
   - Tests behavior at lowest valid level (Unit > Integration > E2E); applies the **Prove-It Pattern** (write failing reproduction test first).
   - Evaluates 5 scenarios per unit: *Happy path, Empty input, Boundary values, Error paths, Concurrency*. Outputs prioritized coverage gap report (`Critical`, `High`, `Medium`, `Low`).
4. **`web-performance-auditor` (Web Performance Engineer):**
   - **Quick Mode (default, no tool artifacts):** Static scan; marks scorecard `not measured` and tags every finding `potential impact`.
   - **Deep Mode (Lighthouse JSON, PageSpeed Insights JSON, CrUX API, DevTools trace, or Chrome DevTools MCP):** Populates scorecard and labels every value with its exact source (`Field (CrUX)`, `Lab (Lighthouse)`, `Trace (DevTools)`).
   - **Metric-Honesty Rule:** Never fabricate LCP/INP/CLS numbers from static code and never conflate Lab with Field data. Checks modern web platform APIs (`scheduler.yield()`, Long Animation Frames `LoAF`, Speculation Rules API, View Transitions API, `content-visibility: auto`, bfcache eligibility).

---

## 3. Nine Lifecycle Slash Commands (`commands/`)

| Command | Underlying Skill(s) / Persona | Execution Contract |
|---|---|---|
| `/spec` | `spec-driven-development` | Write `SPEC.md` (with Phase 0 capability map if multi-capability) and **stop turn** for human approval |
| `/plan` | `planning-and-task-breakdown` | Generate `tasks/plan.md` + `tasks/todo.md` (vertical slices, never overwrite incomplete plans) |
| `/build` | `incremental-implementation` + `test-driven-development` | Default: execute next single task (`RED -> GREEN -> regression -> build -> commit`) and stop |
| `/build auto` | `planning-and-task-breakdown` + `incremental-implementation` + `test-driven-development` | Requires `SPEC.md` + clean `git status --porcelain` + single unambiguous approval of `tasks/plan.md`. Commits each task individually (never `git add -A`). Halts on test/build failure, spec ambiguity, or irreversible/high-risk tasks (triggers `doubt-driven-development`) |
| `/test` | `test-driven-development` | Runs TDD / Prove-It workflow in the main session (does not spawn `test-engineer` subagent) |
| `/constraints` | `constraint-driven-development` | 4-question intake -> writes `CONSTRAINTS.md` + wires `check:fast`, `check:task`, `check:full` |
| `/review` | `code-review-and-quality` | Runs 5-axis review in the main session |
| `/webperf` | `web-performance-auditor` | Runs Quick or Deep CWV performance audit |
| `/code-simplify` | `code-simplification` | Runs Chesterton's Fence + behavior-preserving simplification pass |
| `/ship` | `shipping-and-launch` + parallel fan-out (`code-reviewer`, `security-auditor`, `test-engineer`) | **Phase A:** Spawn all 3 personas in a **single turn** (`delegate_task`) unless diff `<=2 files`, `<50 lines`, and touches no auth/payments/data/config. **Phase B:** Main agent merges reports + checks a11y, infra, docs. **Phase C:** Emits `GO | NO-GO` + mandatory rollback plan |

---

## 4. Five Endorsed Orchestration Patterns vs. Four Anti-Patterns

- **Endorsed Patterns (`references/orchestration-patterns.md`):**
  1. **Direct Invocation:** Single persona on single artifact (`user -> code-reviewer -> report`).
  2. **Single-Persona Command:** Saved workflow prompt (`/webperf`).
  3. **Parallel Fan-Out with Merge (`/ship`):** Independent read-only personas spawned in one turn (`delegate_task`), synthesized in main session.
  4. **User-Driven Sequential Pipeline:** Human runs `/spec -> /plan -> /build -> /test -> /review -> /ship` with judgment gates between phases.
  5. **Research Isolation:** Read-only subagent digests 50+ files and returns a compact summary to preserve main context budget.
  - *Note on Subagents vs. Agent Teams:* Use subagents (`delegate_task`) for verdicts on a known artifact (`/ship`); use peer-messaging Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) only for **competing-hypothesis debugging** where investigators must actively disprove each other's theories.
- **Forbidden Anti-Patterns:**
  - **A. Router Persona (`meta-orchestrator`):** Adds 2x token cost and paraphrasing loss; use slash commands/intent mapping instead.
  - **B. Persona Calling Persona:** Violates single-perspective isolation and platform subagent constraints; recommend follow-up audits in the report instead.
  - **C. Paraphrasing Sequential Orchestrator:** Drops human checkpoints and drifts across handoffs.
  - **D. Deep Persona Trees (`>1` hop):** Orchestration depth must never exceed `1` (`main/command -> persona`).

---

## 5. Standing Checklists (`references/*.md`)

- **Definition of Done (`definition-of-done.md`) vs. Acceptance Criteria:**
  - *Acceptance Criteria* = per-task (*"Did we build this thing?"*). *Definition of Done* = fixed project-wide bar (*"Is it ready?"*).
  - **5 Standing DoD Gates:** (1) *Correctness* (runtime verified, failing-then-passing tests, edge cases), (2) *Quality* (self-explanatory names, zero dead/debug code, task-scoped, lint green), (3) *Integration* (migrations/flags/backward compatibility), (4) *Documentation* (timeless docs + ADRs), (5) *Ship-readiness* (security, RED/OTel telemetry, rollback plan, human sign-off).
- **Package Manager & Install-Script Gate (`security-checklist.md`):**
  - Frozen installs: `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable` (Yarn 2+) / `--frozen-lockfile` (Yarn 1).
  - **Block lifecycle scripts before first execution:** Bootstrap with `--ignore-scripts`; enforce `strict-allow-scripts=true` + `npm install-scripts ls` (npm 11.18+/12+), `pnpm approve-builds` + `strictDepBuilds: true` (pnpm 10.3+/11+), or `enableScripts: false` + `dependenciesMeta.<pkg>.built: true` (Yarn 2+).
- **Caching & Performance Checklist (`performance-checklist.md`):**
  - Read/write patterns: **Cache-aside** (default, requires stampede coalescing), **Read-through**, **Write-through**, **Write-behind**.
  - **Negative caching:** Cache `"not found"` sentinels with a **shorter TTL** than positive hits; **never** cache origin errors.
  - Fonts: Max 2–3 families / 2–3 weights, `WOFF2` only, self-hosted, preloaded with `crossorigin`, `font-display: swap`/`optional`, `unicode-range` subsetting, metric overrides (`size-adjust`, `ascent-override`, `descent-override`).
- **Accessibility Checklist (`accessibility-checklist.md`):**
  - Touch targets `>= 44x44px`; text resizable to `200%`; `<html lang="en">`; never `tabindex > 0`; `aria-live="polite"` (`role="status"`) for updates vs. `aria-live="assertive"` (`role="alert"`) for errors.
