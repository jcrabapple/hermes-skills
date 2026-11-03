# Chapter 4: Review & Quality Gates

Distilled from `skills/code-review-and-quality/`, `skills/code-simplification/`, `skills/security-and-hardening/`, and `skills/performance-optimization/`.

---

## 1. Five-Axis Code Review (`code-review-and-quality`)

- **Approval Standard:** Approve when a change *definitely improves overall code health*, even if imperfect. Respond within **1 business day** maximum (ideal: multiple rounds in one day).
- **Dispute Hierarchy (highest to lowest authority):** `1. Technical facts & data > 2. Style guides > 3. Engineering design principles > 4. Codebase consistency`. Never accept *"I'll clean it up later"* — require cleanup before merge or a self-assigned tracked issue.
- **The Five Review Axes:**
  1. **Correctness:** Matches spec, edge cases (`null`, empty, boundaries), error paths, off-by-one/races. **Review tests first** and run an experimental single-line condition inversion (drop `!` or swap `&&`/`||`) to verify the test suite actually fails.
  2. **Readability & Simplicity:** Descriptive names (no bare `temp`/`data`/`result`), no nested ternaries, no dead code (`_unused`, `// removed`), no new conditionals bolted onto unrelated flows.
  3. **Architecture:** Direction of dependencies (no cycles), **concept count test** (does a refactor delete branches/layers or merely relocate complexity?), no feature logic leaking into shared modules, explicit type boundaries (no gratuitous `any`/silent fallbacks).
  4. **Security:** Boundary validation, parameterized SQL, output encoding, resource-level authz, untrusted external data handling.
  5. **Performance:** No N+1 queries, bounded loops/pagination, no hot-path allocations or unnecessary UI re-renders.
- **Change Sizing & Splitting:**
  - `~100 lines changed` -> Ideal (one sitting).
  - `~300 lines changed` -> Acceptable if single logical unit.
  - `~1000 lines changed` (or growing a file past `~1000 total lines`) -> **Too large; decompose first** via **Stack**, **By file group**, **Horizontal** (shared contracts first), or **Vertical** slicing.
- **Mandatory Comment Severity Prefixes (ordered by leverage):**
  - **Critical:** Blocks merge (security flaw, data loss, broken behavior).
  - *(no prefix)*: Required change before merge.
  - **Optional:** / **Consider:** Non-blocking suggestion.
  - **Nit:** Minor polish/style; author may ignore.
  - **FYI:** Informational context only.
- **Dependency Discipline:**
  - Prefer stdlib/existing utilities; check bundle size, maintenance, `npm audit`, and license before adding.
  - Upgrade **one dependency per PR** (never bulk `"bump deps"`), read changelogs/migration notes, review transitive lockfile diffs, and never hand-edit lockfiles.

---

## 2. Code Simplification (`code-simplification`)

- **Five Core Principles:**
  1. **Preserve Behavior Exactly:** Identical outputs, error behavior, side effects, and ordering; existing tests must pass **without modification**.
  2. **Follow Project Conventions:** Match local imports, declarations, naming, error patterns, and type depth (`CLAUDE.md` / `AGENTS.md`).
  3. **Clarity Over Cleverness:** Replace dense ternary chains or nested `.reduce({...acc})` spreads with explicit guard clauses or `Map` loops.
  4. **Maintain Balance:** Avoid over-inlining helpers that name a domain concept or merging unrelated functions just to shrink line count.
  5. **Scope to What Changed:** Simplify recently modified code; never mix refactors and feature work in the same PR.
- **Chesterton's Fence & The Rule of 500:**
  - **Chesterton's Fence (Step 1):** Before removing or simplifying code, answer what calls it, what edge cases it guards, and what `git blame` shows.
  - **Concrete Signals (Step 2):** Deep nesting (`3+ levels` -> guard clauses), long functions (`50+ lines` -> split), boolean flag params (`doThing(true, false)` -> options object), duplicated blocks (`5+ lines` -> shared function), `"what"` comments (delete) vs. `"why"` comments (keep).
  - **The Rule of 500 (Step 3):** If a refactoring touches **>500 lines**, use automated AST transforms/codemods rather than manual edits.

---

## 3. Security & Hardening (`security-and-hardening`)

- **Step 0 — Threat Model First (OWASP A04):**
  1. **Map Trust Boundaries:** HTTP inputs, uploads, webhooks, third-party APIs, queues, **LLM outputs**, and local process args/shared-volume filenames. *Trust follows who wrote a value, not the channel that delivered it.*
  2. **Name Assets:** Credentials, PII, payment data, admin actions.
  3. **Apply STRIDE:** **S**poofing, **T**ampering, **R**epudiation, **I**nformation disclosure, **D**enial of service, **E**levation of privilege.
  4. **Write Abuse Cases** as the first tests.
- **Hardening Controls:**
  - **Injection / XSS / IDOR:** Parameterize all SQL/NoSQL/shell calls; rely on framework auto-escaping (or `DOMPurify.sanitize`); check **resource ownership (`task.ownerId !== req.user.id` -> `403`)** on every route.
  - **Auth & Sessions:** `bcrypt` (`>=12 rounds`), `scrypt`, or `argon2`; session secret from env; cookies `httpOnly: true`, `secure: true`, `sameSite: 'lax' | 'strict'`, bounded `maxAge`.
  - **Headers & CORS:** `helmet()` with `default-src 'self'`; explicit `ALLOWED_ORIGINS` list (never `*` with credentials); strip `passwordHash`/`resetToken` via output DTOs.
  - **Uploads:** Allowlist MIME types (`image/jpeg`, `image/png`, `image/webp`), enforce max byte size (`5MB`), verify magic bytes.
  - **SSRF Defense:** Allowlist `https:` + hostnames, resolve **all** DNS records (`dns.lookup(host, { all: true })`), reject any non-unicast IP (`127.0.0.0/8`, `169.254.169.254`, RFC1918, IPv6 unique-local via `ipaddr.parse(ip).range() !== 'unicast'`), set `redirect: 'error'`, and pin resolved IPs or use a filtering proxy against DNS rebinding TOCTOU.
  - **Destructive Path Operations:** Before `rm`/`mv`/overwrite on a derived path, resolve symlinks and verify all three: (1) under an **allowlisted root**, (2) at least **1 level below** that root, and (3) **authenticated ownership marker** verified before teardown. On failure, log and abort — never fall back to a parent/default path.
  - **Rate Limiting:** General API (`100 req / 15m`), auth routes (`10 req / 15m`), backed by a **shared store (Redis / Upstash)** whenever `>1 instance` or serverless runs.
  - **Supply Chain & Lockfiles:** Corroborate `packageManager` + lockfile + CI; block unreviewed install scripts (`--ignore-scripts` bootstrap); triage audit findings by **reachability** (never run `npm audit fix --force` blindly); check registry signatures (`npm audit signatures`). If a secret hits git remote, **rotate first, purge history second**.
  - **Privacy (GDPR/CCPA) & AI/LLM (OWASP LLM Top 10 2025):** Classify fields (`Non-personal`, `PII`, `Sensitive`), enforce purpose + TTL + end-to-end deletion (including backups/caches/indexes); treat LLM output as untrusted data (LLM05 — parse via Zod schema, never pass to `eval`/SQL/shell/`innerHTML`), isolate prompts/tenants (LLM01/02/07/08), confirm destructive tool calls (LLM06), cap tokens/recursion (LLM10).

---

## 4. Performance Optimization (`performance-optimization`)

- **Core Web Vitals & Default Budgets:**
  - **LCP:** Good `<= 2.5s` | Needs Improvement `<= 4.0s` | Poor `> 4.0s`
  - **INP:** Good `<= 200ms` | Needs Improvement `<= 500ms` | Poor `> 500ms`
  - **CLS:** Good `<= 0.1` | Needs Improvement `<= 0.25` | Poor `> 0.25`
  - **Budgets:** Initial JS `< 200KB gzipped`, CSS `< 50KB gzipped`, above-fold images `< 200KB`, fonts `< 100KB`, API p95 `< 200ms`, TTI `< 3.5s (4G)`, Lighthouse Perf `>= 90`.
- **Five-Step Loop (`MEASURE -> IDENTIFY -> FIX -> VERIFY -> GUARD`):**
  1. **Measure:** Combine Synthetic (Lighthouse, DevTools trace) + RUM (`web-vitals` `onLCP`/`onINP`/`onCLS`, CrUX p75).
  2. **Identify & Fix Specific Bottlenecks:**
     - *N+1 Queries:* Replace per-row loop queries with `include`/`JOIN`.
     - *Index Tuning:* Run `EXPLAIN ANALYZE` before and after. Fix stale stats (`rows=` off by 10x) with `ANALYZE`, not a new index. Order composite indexes `equality columns first, then range/sort`. Use partial indexes for rare values, trigram/FTS for `LIKE '%term'`, and expression indexes for `WHERE lower(col) = ?`. Revert any index that doesn't change the query plan.
     - *Connection Pools:* Single pool per process where `instances * max < db_max_connections`, `connectionTimeoutMillis: 5000`; use `pgbouncer`/RDS Proxy for serverless/autoscaling rather than raising `max`.
     - *Caching:* Include all response-varying inputs in the cache key (`tenant`, `locale`, `viewer/permissions`, `flags`); pick one invalidation strategy (TTL, event/tag, or versioned keys); prevent stampedes via `stale-while-revalidate` or single-flight promise coalescing; never cache balances/permissions/checkout inventory.
     - *Frontend:* Explicit `width`/`height` on all `<img>`, `<picture>` AVIF/WebP + `fetchpriority="high"` on LCP hero, `loading="lazy" decoding="async"` below fold, route-level `lazy()` + `<Suspense>`.
  3. **Verify (Strict Keep-or-Revert Rule):** Measure one change at a time under identical cache/load conditions. If the delta is **within run-to-run noise**, **worse**, or **breaks a test**, **REVERT IT** ("neutral is a revert"). Record both kept and reverted experiments in a `PERF.md` or PR ledger so dead ideas aren't re-run.
