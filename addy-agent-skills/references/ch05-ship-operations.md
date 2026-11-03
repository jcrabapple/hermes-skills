# Chapter 5: Ship & Production Operations

Distilled from `skills/git-workflow-and-versioning/`, `skills/ci-cd-and-automation/`, `skills/deprecation-and-migration/`, `skills/documentation-and-adrs/`, `skills/observability-and-instrumentation/`, and `skills/shipping-and-launch/`.

---

## 1. Git Workflow & Versioning (`git-workflow-and-versioning`)

- **Trunk-Based Development (Default):** Keep `main` always deployable; merge short-lived feature branches (`feature/<desc>`, `fix/<desc>`, `chore/<desc>`, `refactor/<desc>`) within **1–3 days**; use feature flags instead of long-lived branches.
- **Parallel Agent Worktrees (via `terminal`):**
  - `git worktree add ../project-feature-a feature/task-creation`
  - `git worktree remove ../project-feature-a`
- **Commit-as-Save-Point & Atomic Commits:**
  - Target `~100 lines` per commit (`~300` max for a single logical change; split `>1000`).
  - Format: `<type>: <imperative summary>` (`feat`, `fix`, `refactor`, `test`, `docs`, `chore`) + body explaining *why*. Never mix formatting/refactors with behavior changes.
- **Post-Change Structured Summary:** After any modification, emit:
  - `CHANGES MADE:` (files + intent)
  - `THINGS I DIDN'T TOUCH (intentionally):` (proves surgical scope discipline)
  - `POTENTIAL CONCERNS:` (strictness, bundle size, open tradeoffs)
- **SemVer, Tags, and Changelogs:**
  - `MAJOR` (breaking — includes any observable behavior change under Hyrum's Law), `MINOR` (backward-compatible addition), `PATCH` (backward-compatible fix).
  - Tag immutable releases (`git tag -a v1.4.0 -m "Release 1.4.0" && git push origin v1.4.0`) and derive build version from the tag.
  - Update `CHANGELOG.md` **in the same commit/PR as the change** under `Added / Changed / Fixed / Deprecated / Removed / Security`.

---

## 2. CI/CD & Quality Gate Automation (`ci-cd-and-automation`)

- **Core Laws:**
  - **Shift Left:** Static analysis -> typecheck -> unit tests -> build -> integration -> E2E -> security audit -> bundle size. No gate may be bypassed.
  - **Faster is Safer:** Small, frequent batches (3 changes per deploy vs. 30) lower blast radius.
- **Pipeline Speed (<10-minute target):**
  - When CI exceeds **10 minutes**, optimize in order: (1) cache dependencies (`npm ci` with cache), (2) parallelize independent jobs (`lint`, `typecheck`, `test`), (3) path-filter changed files, (4) shard test suites via matrix builds, (5) move slow non-critical suites to scheduled runs, (6) upgrade runner size.
- **Build Cop & Feedback Loop:** Designate a Build Cop whose sole job on red `main` is **fix or revert immediately**. Never store production secrets in CI (use isolated test secrets in GitHub Secrets/vault).

---

## 3. Deprecation & Migration (`deprecation-and-migration`)

- **Mindset:** **Code is a liability**, not an asset. Plan deprecation at design time (*"How would we remove this in 3 years?"*).
- **Advisory vs. Compulsory Deprecation & The Churn Rule:**
  - **Advisory (default):** Warnings, docs, nudges; users migrate on their own schedule.
  - **Compulsory:** Hard deadline when security risk or maintenance cost requires removal; **must** ship migration tooling.
  - **The Churn Rule:** If you own the deprecated infrastructure, you must either migrate consumers yourself or provide a backward-compatible update.
- **System Migration Patterns:** **Strangler Pattern** (`0% -> 10% canary -> 50% -> 100% -> delete old`), **Adapter Pattern** (old interface wrapping new service), **Feature Flag Migration**.
- **Zero-Downtime Database Schema Migration (Expand -> Migrate -> Contract):**
  - **Never rename or drop a column in place** in the same deploy as code changes.
  1. **Expand:** Add nullable new column (`full_name`) alongside old (`name`); deploy.
  2. **Dual-Write:** Write both `name` and `full_name`; deploy.
  3. **Backfill:** Copy `name -> full_name` in throttled batches off the hot path (never a single table-locking `UPDATE`); build large indexes with `CREATE INDEX CONCURRENTLY`.
  4. **Switch Reads:** Read from `full_name`, keep dual-writing; deploy and bake.
  5. **Contract:** Stop writing `name`, then drop `name` in a **separate, later deploy** once zero code references it. Every migration requires a tested `down` rollback before merge.
- **Zombie Code (0 commits in 6+ months, no owner, active consumers):** Assign an explicit owner or execute a concrete deprecation/removal plan immediately.

---

## 4. Documentation & ADRs (`documentation-and-adrs`)

- **Architecture Decision Records (ADRs):**
  - **Match Existing Repo Conventions First:** Check `.adr-dir`, `docs/adr/`, `docs/decisions/` (default), numbering (`ADR-001` vs `0001-`), and headings before creating a file.
  - **Required Sections:** `Status` (`Proposed | Accepted | Superseded by ADR-XXX | Deprecated`), `Date`, `Context`, `Decision`, `Alternatives Considered` (pros/cons/why rejected), and `Consequences`. Never delete old ADRs; supersede them with a new ADR.
- **Inline Comments & Prose Review Discipline:**
  - Comment the *why* and non-obvious gotchas (referencing `ADR-XXX`); delete *what* comments and commented-out code.
  - **Three-Step Prose Review:** (1) Mark load-bearing facts (names, numbers/units, commands, paths, qualifiers) and verify against code, (2) strip promotional fluff without inventing unsupported guarantees, (3) diff against original to restore any dropped caveats.

---

## 5. Observability & Instrumentation (`observability-and-instrumentation`)

- **Step 1 — Define 2–4 On-Call Questions Before Instrumenting:**
  - **Metrics** tell you *that* something is wrong; **Traces** tell you *where*; **Logs** tell you *why*.
- **Structured Logging & Attribution:**
  - Emit JSON objects with stable `event` names (`payment_failed`), consistent levels (`error` = broken invariant/investigate, `warn` = degraded/handled, `info` = business event, `debug` = off in prod).
  - **Mandatory `requestId` + `entryPoint`:** Propagate `requestId` (`x-request-id` or UUID) AND `entryPoint` (`'scheduler' | 'replay_endpoint' | 'cli'` — avoid `source.*` which collides with ECS network fields) across HTTP headers and queue payloads so shared sinks never require guesswork.
  - Never log secrets, tokens, or unredacted PII.
- **Metrics (RED & USE) & Cardinality Rules:**
  - **RED** (request services): **R**ate, **E**rrors, **D**uration (**histograms** for p50/p95/p99, never averages).
  - **USE** (resources/pools/queues): **U**tilization, **S**aturation, **E**rrors.
  - **Bounded Label Cardinality:** Allow `method`, `route` template (`/api/tasks/:id`), `status_class` (`5xx`), `provider`. **Never** use `user_id`, `email`, `request_id`, raw URL, or error text as metric labels.
- **OpenTelemetry Tracing & Symptom-Based Alerting:**
  - Initialize `@opentelemetry/sdk-node` auto-instrumentation first; add manual spans around domain work; head-sample normal traffic and tail-sample 100% of errors.
  - **Alert on user-felt symptoms, not causes:** Page on `error rate > 1% for 5m`, `p99 > 2s`, or `queue age > 10m` (not `CPU > 85%` or single pod restart).
  - **Two alert severities only:** `page` (act now) and `ticket` (act this week). Every alert must link to a **3-line minimum viable runbook** in `docs/runbooks/` (`Means:`, `First check:`, `Escalate to:`). Verify by inducing an error in staging and test-firing the alert.

---

## 6. Shipping & Launch (`shipping-and-launch`)

- **Staged Rollout Sequence:** `1. Staging (full suite + smoke) -> 2. Prod deploy (flag OFF) -> 3. Internal/team (24h bake) -> 4. Canary 5% (24–48h bake) -> 5. Gradual 25% -> 50% -> 100% -> 6. Remove flag within 2 weeks of 100%`. (Never nest feature flags; test both ON and OFF in CI.)
- **Rollout Decision Thresholds Table:**

| Metric | Advance (Green) | Hold & Investigate (Yellow) | Roll Back Immediately (Red) |
|---|---|---|---|
| **Error rate** | Within `10%` of baseline | `10–100%` above baseline | `> 2x` baseline |
| **P95 latency** | Within `20%` of baseline | `20–50%` above baseline | `> 50%` above baseline |
| **Client JS errors** | Zero new error types | New errors `< 0.1%` of sessions | New errors `> 0.1%` of sessions |
| **Business metrics** | Neutral or positive | Decline `< 5%` | Decline `> 5%` |

- **Error Budget Release Gate & Rollback Targets:**
  - Error budget `> 20%` -> ship normally; `0–20%` -> slow rollouts only, no high-risk changes; `0% (exhausted)` -> freeze feature launches and focus 100% on reliability.
  - Target rollback times: Feature flag kill switch `< 1 min`; redeploy previous version `< 5 min`; DB down-migration `< 15 min`. Verify health endpoint (`200`), error dashboard, latency dashboard, logs, and critical flow in the **first hour post-launch**.
