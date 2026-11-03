# Cheatsheet: Engineering Laws, Thresholds & Anti-Rationalization Gates

Cross-cutting reference distilled across all 25 skills and 7 checklists in `addyosmani/agent-skills`.

---

## 1. Named Engineering Laws & Rules

| Law / Principle | Source Skill | Rule & Actionable Consequence |
|---|---|---|
| **Hyrum's Law** | `api-and-interface-design`, `deprecation-and-migration`, `git-workflow-and-versioning` | With enough users, *all* observable behaviors (error text, timing, field ordering, undocumented quirks) are depended on. Expose minimal surface area, treat observable behavioral fixes as SemVer `MAJOR`, and actively migrate consumers rather than merely announcing deprecation. |
| **The One-Version Rule** | `api-and-interface-design` | Never force consumers to choose between parallel versions of the same dependency or interface (prevents diamond dependency conflicts). Extend via optional fields rather than forking. |
| **The Beyonce Rule** | `test-driven-development`, `adoption-guide.md` | *"If you liked it, you should have put a test on it."* Infrastructure changes, migrations, and refactors are not responsible for preserving untested behavior. In brownfield code, write characterization tests before touching legacy modules. |
| **DAMP Over DRY** | `test-driven-development` | In production code, eliminate duplication (DRY). In test code, prefer **Descriptive And Meaningful Phrases (DAMP)** so each test reads as a self-contained specification without tracing shared helpers. |
| **The Prove-It Pattern** | `test-driven-development`, `test-engineer` | When a bug is reported, write a reproduction test and confirm it **FAILS** before writing any fix code. |
| **Chesterton's Fence** | `code-simplification`, `adoption-guide.md` | Never delete or simplify code until you can state why it was written (callers, edge cases, `git blame`). In legacy systems, an odd retry loop or branch may be load-bearing. |
| **The Rule of 500** | `code-simplification` | If a refactoring touches **>500 lines**, automate it with AST transforms, codemods, or scripts rather than editing by hand. |
| **Rule of Three (Abstractions)** | `incremental-implementation`, `code-review-and-quality` | Three similar lines of code beat a premature abstraction. Generalize only when the **third concrete use case** demands it. |
| **Stop-the-Line Rule** | `debugging-and-error-recovery` | On any unexpected test failure or build break, immediately stop feature work, preserve evidence, triage root cause, and add a regression guard before resuming. |
| **Shift Left & Faster is Safer** | `ci-cd-and-automation` | Run static checks (lint/types/secrets) before tests, and ship small frequent batches (1–3 day branches, ~100-line diffs) rather than large infrequent releases. |
| **Code Is a Liability & The Churn Rule** | `deprecation-and-migration` | Every line of code carries ongoing maintenance/security cost. When deprecating infrastructure you own, **you** must migrate consumers or provide backward-compatible shims (**The Churn Rule**). |
| **Lost-in-the-Middle & 75% Budget Rule** | `context-engineering` | Models recall context at the start and end of the window best (Liu et al., 2023). Put stable rules/specs first, active file/error/task last, and begin compressing history at **75% context capacity**. |
| **Personas Do Not Invoke Personas** | `orchestration-patterns.md`, `doubt-driven-development` | Only the user or a top-level slash command (`/ship`) orchestrates subagents. Max orchestration depth is `1`. |

---

## 2. Quantitative Thresholds & Budgets Table

| Dimension | Target / Threshold | Where Enforced |
|---|---|---|
| **Interview Confidence Stop** | `>= 95%` (can predict reactions to next 3 questions); explain gap if `< 70%` | `interview-me` |
| **Ideation Variations** | `5–8` variations per divergent pass (never `20+`) | `idea-refine` |
| **Task Size (Files Touched)** | **XS** `1` \| **S** `1–2` \| **M** `3–5` (target max) \| **L** `5–8` \| **XL** `8+` (must split) | `planning-and-task-breakdown` |
| **Checkpoint Cadence** | After every `2–3 tasks` | `planning-and-task-breakdown` |
| **Uncommitted Code Limit** | Max `~100 lines` before running tests | `incremental-implementation` |
| **Diff / Commit / File Size** | `~100 lines` ideal \| `~300 lines` max single change \| `~1000 lines` diff or total file size = split | `code-review-and-quality`, `git-workflow-and-versioning` |
| **Component Size** | Split UI components at `> 200 lines`; max prop-drilling depth `3 levels` | `frontend-ui-engineering` |
| **Responsive Breakpoints** | `320px`, `768px`, `1024px`, `1440px` | `frontend-ui-engineering` |
| **Accessibility Contrast & Touch** | Normal text `>= 4.5:1`, large text/UI `>= 3:1`, mobile touch targets `>= 44x44px` | `accessibility-checklist.md` |
| **Test Pyramid Split** | `~80%` Unit (Small, ms) \| `~15%` Integration (Medium, s) \| `~5%` E2E (Large, min) | `test-driven-development` |
| **Context Window Budget** | `< 2,000 lines` focused task context (`> 5,000` floods); trim at `75%` capacity | `context-engineering` |
| **Doubt Review Loop Cap** | Max `3 cycles` before escalating; `>= 2` cycles with `0` actionable findings = Doubt Theater | `doubt-driven-development` |
| **Changed-Line Coverage** | `>= 80%` on diff; project baseline ratchet (`0.5%` tolerance) | `constraint-driven-development` |
| **Mutation Score** | `>= 60%` initial (`>= 80%` mature), scoped to changed files | `constraint-driven-development` |
| **Check Stage Latency** | `check:fast` `< 5s` (every edit) \| `check:task` `< 90s` (task end) \| CI suite `< 10 min` | `constraint-driven-development`, `ci-cd-and-automation` |
| **Exception & Flag Lifetimes** | `CONSTRAINTS.md` exception `<= 90 days`; remove feature flags within `2 weeks` of 100% rollout | `constraint-driven-development`, `shipping-and-launch` |
| **Auth Security Thresholds** | `bcrypt >= 12 rounds`; auth rate limit `<= 10 req / 15m` (shared store); reset token `<= 1h`; upload `<= 5MB` | `security-and-hardening` |
| **Core Web Vitals (Good)** | **LCP** `<= 2.5s`, **INP** `<= 200ms` (long task `<= 50ms`), **CLS** `<= 0.1`, **TTFB** `< 800ms` | `performance-optimization`, `web-performance-auditor` |
| **Asset & API Perf Budgets** | Initial JS `< 200KB` gzip, CSS `< 50KB` gzip, hero img `< 200KB`, fonts `< 100KB`, API p95 `< 200ms`, LH `>= 90` | `performance-optimization` |
| **Canary Rollback Triggers** | Error rate `> 2x` baseline, p95 latency `> +50%`, new JS errors `> 0.1%` sessions, business metric `> -5%` | `shipping-and-launch` |
| **Error Budget Gate** | `> 20%` ship normal \| `0–20%` slow rollouts only \| `0%` freeze feature launches | `shipping-and-launch` |
| **Rollback RTO Targets** | Feature flag `< 1 min` \| Redeploy previous version `< 5 min` \| DB down-migration `< 15 min` | `shipping-and-launch` |

---

## 3. Master Anti-Rationalization Table

| Agent Excuse / Rationalization | Required Counter-Action |
|---|---|
| *"The ask is clear enough / they said 'whatever you think'"* | State a 1-sentence hypothesis + confidence %. Re-ask delegation with 2 concrete options. Stop turn after confirmation. |
| *"This is simple, I'll write the spec/tests after coding"* | Write at least a 2-line spec and a failing `RED` test first. Post-hoc specs and tests merely rubber-stamp implementation. |
| *"The old `tasks/plan.md` looks stale, I'll overwrite it"* | Never overwrite a plan with unchecked tasks for different work — another session may be mid-build. Stop and ask. |
| *"I'll silence this lint/type check or `.skip` the flaky test to get green"* | Blocked by the `CONSTRAINTS.md` floor (`scripts/floor-guard.mjs`). Fix the root cause or open an owned, expiring exception (`W1`). |
| *"The optimization didn't hurt, so I'll keep it"* | **Neutral is a revert.** Any optimization within run-to-run variance must be reverted and logged in `PERF.md`. |
| *"I'll just rename the DB column in this migration"* | Never rename/drop in place. Use **Expand -> Dual-Write -> Backfill -> Switch Reads -> Contract (separate deploy)**. |
| *"Accepting `Idempotency-Key` header is enough"* | Claim the key atomically via a DB unique constraint *before* side effects, hash-check the payload (`422` on mismatch), and retain longer than the longest DLQ retry window. |
