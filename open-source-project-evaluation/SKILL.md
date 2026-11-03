---
name: open-source-project-evaluation
description: "Holistic evaluation of open-source projects shared by the user — assess architecture, code quality, maturity, safety, and provide a balanced critique with specific strengths and weaknesses."
version: 1.0.2
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [code-review, project-evaluation, github, open-source, architecture-review]
    related_skills: [codebase-inspection, github-repo-management, web-content-extraction]
---

# Open-Source Project Evaluation

Evaluate open-source projects when the user shares a URL and asks "what do you think?" or "review this." Provides a balanced, specific critique — not vague praise — covering architecture, code quality, security, maturity, and realistic potential.

## When to Use

- User shares a GitHub/GitLab URL and says "tell me what you think," "review this," "is this any good," "what's your take on this"
- User asks you to evaluate a tool, framework, or library
- User wants to know if a project is production-ready or worth adopting

## Evaluation Process

### 1. Read the README First

Start with the README for high-level understanding:
- Architecture / how it works
- Feature set
- Installation / getting started
- License
- Demo / screenshots

### 2. Check Project Metadata

Look at sidebar info (via web content extraction or browser):
- Stars, forks, watchers — maturity signal
- Age (created date) vs last push — is it actively maintained?
- Number of contributors — solo project or team?
- Primary language(s)
- Open issues / PRs — health indicators

### 2b. GitHub CLI Shortcuts (when `gh` is available)

If the repo is on GitHub and `gh` is authenticated, prefer `gh` API calls over browser navigation or cloning for the read-only investigation phase (steps 2–4). This is faster, doesn't require cleanup, and gives structured output you can pipe through `jq`.

**Metadata (step 2):**
```bash
gh repo view owner/repo --json stargazerCount,forkCount,createdAt,pushedAt,licenseInfo,primaryLanguage,description
```

**Contributor breakdown (bus factor):**
```bash
gh api repos/owner/repo/contributors --paginate
# Count contributions per user — a 500:1 ratio is a solo project with drive-by fixers
```

**Release cadence:**
```bash
gh release list --repo owner/repo --limit 5
# Shows version numbers + dates — v1.0.0 date tells you when "stable" shipped
```

**Issue tracker health:**
```bash
gh issue list --repo owner/repo --state all --limit 20
# Open vs closed ratio, how fast issues close, whether maintainers engage
```

**Read source files without cloning:**
```bash
# List a directory's contents
gh api repos/owner/repo/contents/src --jq '.[].name'

# Read a specific file (returns base64 — decode it)
gh api repos/owner/repo/contents/package.json --jq '.content' | base64 -d | head -80

# Grep within a file after fetching
gh api repos/owner/repo/contents/src/mcp/tools.ts --jq '.content' | base64 -d | grep -n "codegraph_"
```

This approach lets you inspect deep directory structure and read key files without a clone. Reserve `git clone --depth 1 /tmp/<project>` (step 4b) for when you need to **run** the tool — reading is faster via API.

### 2c. Org-Level Legitimacy Checks (when the repo claims to be "official" or "first-party")

When a repo's name, description, or press coverage implies it's the canonical/official tool from a major company (e.g., "Google Health CLI" in a `Google-Health-API` org), verify the org before trusting the official claim. A repo in an org named after a company is not the same as a repo published by that company.

```bash
# Check org verification status and metadata
gh api orgs/<org> | jq '{login,name,is_verified,created_at,description,blog,public_repos}'

# Check public members (bus factor at the org level)
gh api orgs/<org>/public_members

# List repos sorted by creation date — reveals org history/rebranding
gh api orgs/<org>/repos --paginate | jq -s 'sort_by(.created_at) | .[] | {name,language,created_at,stargazers_count}'
```

**What to look for:**
- `is_verified: false` — the org is NOT GitHub-verified. Genuine Google/Microsoft/Meta orgs are verified. Don't treat unverified orgs as canonically official even if the name matches.
- **Org rebranding history** — if the org's oldest repos are from a different product (e.g., 48 repos of Fitbit SDK examples dating to 2014, but the newest repo is "Google Health CLI" from 2026), the org was likely renamed or repurposed after an acquisition. This doesn't make it fake, but it means the "official" branding may be aspirational rather than authoritative.
- **Copy-paste errors in the repo description** — e.g., "Google Workspace CLI — one command-line tool for the Google Health API" is a description that starts with one product name and pivots to another. This signals the repo was created from a template and hastily updated. Sloppy metadata on a repo claiming to be official is a red flag.
- **Star count vs news cycle** — cross-reference recent star growth with web searches for press coverage. 70 stars on a repo created 8 days ago is organic if 9to5Google and MarkTechPost covered it yesterday; it's suspicious if there's no coverage at all.
- **Few contributors on an "official" repo** — a first-party Google CLI with 2 contributors and 4 commits should be treated as a beta/experimental project, not a supported product.

### 2d. Ecosystem & Integration Freshness Checks

When evaluating a tool for a specific use case that relies on plugins or extensions (e.g., docsify for Obsidian vault publishing, Backstage for specific cloud providers), check the health of key integration plugins before recommending the stack:

```bash
# Check plugin star count and recency
gh repo view <owner>/<plugin-repo> --json stargazerCount,pushedAt,createdAt,description
```

**What to look for:**
- **Unmaintained plugins** (e.g., last pushed >2 years ago, <20 stars, single maintainer) signal an abandoned integration route.
- If key plugins are unmaintained, explicitly advise against relying on them and present the two real choices: (a) a lightweight custom pre-processing / sync script, or (b) a different tool with native support (e.g., Quartz over docsify for Obsidian vaults).

### 3. Read the Build Configuration

For Python: `pyproject.toml` or `setup.py` / `setup.cfg`
For JS/TS: `package.json`
For Rust: `Cargo.toml`

What to extract:
- Version number — v0.1.0 is embryonic, v1.x is mature
- Dependencies — lightweight or heavy? Pinned or loose?
- Entry point / CLI scripts
- Python version requirement (3.10+ vs 3.12+ signals modernity)
- Test framework configured? (pytest, jest, etc.)

### 4. Read Key Source Files

Prioritize modules that tell you the most about quality:

| File | What It Reveals |
|------|----------------|
| Entry point (cli.py, main.py, index.js) | Architecture decisions, error handling, UX quality |
| Core logic file | Algorithm quality, code organization, abstractions |
| Safety/security module | Threat model awareness, how seriously they take risk |
| Config module | Configuration design, secrets handling |
| Provider/backend layer | Abstraction quality, extensibility |
| Test files | Test coverage, testing philosophy |

### 4b. If It's a Runnable Tool — Actually Run It End-to-End

Reading the source tells you what the code claims to do. Running it tells you what it actually does. For any CLI tool, scanner, linter, code generator, or dev utility, the gap between those two is where the real bugs live. Especially worth doing for:

- Tools that auto-generate content (AGENTS.md, docs, scaffolds) — read the actual output, not just the template code
- Detection/classifier tools (frameworks, languages, secrets, vulnerabilities) — give it a known-good input and see if it gets the obvious answer right
- Multi-stage pipelines (scan → generate → publish) — each stage can pass unit tests and still produce wrong output end-to-end

**How to run it safely:**
- Clone to `/tmp/<project>` with `--depth 1` (don't litter the working directory)
- Use a throwaway target project the agent already knows well — preferably one whose correct answer the agent can recognize instantly (e.g., the workspace itself). If the tool claims to detect Flask, scan a Flask project.
- Pipe JSON output through `python3 -c` to extract specific fields rather than reading megabytes of raw output
- **Clean up the scratch dir at the end** — `rm -rf /tmp/<project> /tmp/test-output`. Don't leave artifacts.

**What to look for in the run:**
- **CLI behavior bugs the README glosses over** — e.g., `--output .oracle/` looks like a directory but is treated as a literal file path. If the README's "Quick Start" command is ambiguous, that's a usability bug.
- **Background test process interference** — when spinning up web app servers (Flask, FastAPI, Express) in the background to capture screenshots or verify UI, interactive shell startup files (e.g. Aurora MOTD, `/etc/profile.d` outputs) or development reloaders (Flask debug reloader) can block or detach background sub-shells. Use a launcher script or detach stdout/stderr explicitly, and verify port binding with curl before taking UI screenshots.
- **Detection misses on obvious inputs** — a "framework detector" that can't recognize the framework of a project whose entry file imports it is broken. Always verify against the strongest case, not the edge case.
- **Generated output is structural, not semantic** — auto-generated AGENTS.md that doesn't say what the project *does* (only what languages and file counts it has) is a fingerprint, not a context file. Flag this when the README's pitch oversells what the output delivers.
- **Misleading structured fields** — e.g., a `deps_sample` field that returns config-file section keys (`['target-version', 'extend-exclude']`) instead of actual dependency names. The output looks well-formed but the semantics are wrong.
- **Coverage gaps hidden by happy-path examples** — a Python framework detector that only checks `requirements.txt` will miss every `pyproject.toml`-managed project. The README's "Quick Start" example is usually the well-supported case.

### 4c. Committed Build Artifacts and Host-App Integrations

When the repo ships a committed `dist/` bundle or plugin package you might install:

- **Rebuild the artifact from source and diff byte-for-byte.** Run the project's own build script into a scratch dir, `diff`/`cmp` the output against the committed artifact, and cite the diff line count in the review. A byte-identical rebuild is the strongest supply-chain check available on an untrusted bundle: it proves the shipped bytes are what the source produces, instead of trusting the author's "the dist matches" claim.
- **Scan the artifact for external URLs** (`grep -oE 'https?://[^"\' )]+' dist/* | sort -u`) and grep `src/` for `fetch`/`eval`/`innerHTML`/`localStorage`. Zero external URLs plus none of those calls is concrete "no network egress" evidence; cite the counts, don't just assert "it's safe".
- **For anything that integrates with a host app you run** (plugin, third-party client, dashboard page): verify every protocol name it uses against YOUR installed build's source, not the plugin's declared baseline — the host's method/event registry, the param/result contract types for the request shapes it renders, and the SDK type surface it imports. Then compare the plugin's declared `requires_*` version against your installed version. If you're off-baseline, say so explicitly in the verdict alongside which checks actually passed; a version skew with all names matching is a very different verdict from a skew with a missing method.
- **For UI-rendering plugins, audit the host's styling contract, not just the protocol.** A page that renders inside the host's PRECOMPILED Tailwind bundle fails silently on styles: a class the host never used is simply absent from that CSS (no error, the property just never applies), and `var(--undefined-var)` silently drops the whole declaration. If the project ships an audit script (classes-against-host-CSS, theme-var whitelist), run it against YOUR installed host bundle, not the author's build — and check each `var(--x)` reference either exists in the host CSS or has an inline fallback. This is the difference between "it should work" and "I verified nothing is invisible."
- **Enumerate what the plugin does NOT handle**, not just what it does (e.g. the host's server-to-client request names it declines). Unsupported flows that fail fast are real functional gaps for this user even when every supported path checks out.
- **Don't install onto the user's live system unilaterally.** Offer the install command, the runtime-contract check (`<tool> plugins validate/doctor`), and the one-line rollback, and let them say go — an opt-in swap of a page they actively use is their call even when the artifact is clean.

### 4d. Mobile / App-Store Projects: Verify the Toolchain and the Shipped Binary Yourself

For a React Native/Expo, Flutter, Electron, or similar app project, source reading alone under-tests it. Run the gates and inspect the artifact:

```bash
git clone --depth 1 https://github.com/owner/repo /tmp/repo && cd /tmp/repo
git clone --branch <release-tag> ... # eval the TAG users install, not just main
npm ci && npx tsc --noEmit && npm run lint
npx expo export -p web    # proves the web build works; serve it and load it in a browser to confirm
```

Then check whether CI ever enforces those gates:

```bash
grep -nE "lint|tsc|test" .github/workflows/*.yml
# no output = the gates the repo advertises are never run, which is how a broken
# typecheck survives 49 commits. A repo whose npm scripts fail but whose CI is
# build-and-sign only has no working quality gate.
```

**Baked-config audit on the shipped artifact.** Grep the release JS bundle (or `dist/`) for `EXPO_PUBLIC_*` env vars and hardcoded host URLs. A `EXPO_PUBLIC_BETA_SERVER_URL` compiled into the published APK means the shipped binary can reach a hosted endpoint the store listing doesn't mention — compare the store copy against the actual egress surface, and note that a source build behaves differently from the published app.

**Transitive-dependency egress.** Grep `node_modules/<dep>` for telemetry endpoints and `fetch`/`POST`, then read the call site to see when it fires. A dep's telemetry that only triggers for models in its own registry may not fire for THIS project — report the condition, not just the endpoint. Frame it as "a version bump could activate it," which is the honest risk.

**"Built but unwired" features.** Grep the whole tree for the feature's wiring, not just the framework. If a consent gate exists (`ToolManager` reads `tool.consent`) but zero tools ever SET the field, the feature is dead code and the README claim about it is hollow. This grep pattern — find the consumer, then search for producers — catches aspirational features that look real in the code.

- **Default-branch vs release divergence.** Compare `main`'s last commit date and the commit distance to the latest release tag — for ANY project that ships a runnable artifact, not just mobile apps. A default branch hundreds of commits past the latest tag or release (e.g. an rc-numbered server whose main is far ahead of the shipped binary) means the code people read on the repo is not the code users install; pin the eval to the actual release tag and note the skew in the verdict.

### 5. Evaluate Against These Dimensions

**Strengths to highlight (be specific):**
- Smart architectural decisions (e.g., provider abstraction, config design)
- Good UX choices (colored output, spinners, progressive disclosure)
- Security awareness (keyring for secrets, restrictive file perms, input sanitization)
- Clean separation of concerns
- Good documentation / onboarding
- Genuinely novel feature or approach

**Weaknesses to call out (be honest):**
- Implementation that doesn't match the marketing (e.g., "semantic search" that's just prompting)
- Fragile logic (e.g., keyword-based safety classification instead of context-aware)
- Missing core features for the domain (e.g., no streaming, no completions)
- No test suite or CI
- Single contributor with no governance
- Competes with well-funded teams — what's the differentiation?

### 6. Frame the Verdict

Give a structured take in this order:
1. What's genuinely good — specific, with evidence from the code
2. Where it falls short — specific, with evidence
3. The bottom line — what stage is it at (MVP? production-ready? academic toy?), what would it need to mature, who should use it

### 7. Offer to Dig Deeper

After your evaluation, offer to look deeper at specific aspects: provider abstractions, REPL implementation, comparison with alternatives, etc.

### 8. Offer to File Verified Bug Reports (Optional Follow-Up)

After a runnable-tool evaluation surfaces real bugs, the natural next step is to report them upstream. This is a separate, optional phase — only proceed if the user agrees (don't auto-spam the maintainer's tracker). When filing:

**Pre-flight check (do this before opening anything):**
- **Verify each bug against the source code**, not just symptoms. `grep -n` the relevant file, find the line, include the line number in the report. Bugs that cite line numbers are taken seriously; symptom-only reports are usually closed as "can't reproduce."
- **Correct your own misreadings first.** A surprising number of "bugs" are actually correct behavior the evaluator didn't understand. Re-grep, re-read, and retract earlier claims before publishing them.
- **Check for duplicates.** `gh issue list --state all --limit 50` on the target repo before creating. Don't pile on if issue #47 already covers it.
- **Confirm the bug is reproducible in 1-2 commands.** Include the exact reproduction in the issue body. "I ran X, expected Y, got Z" with output beats prose every time.

**Filing workflow (when `gh` is available):**
1. Draft each issue body to a `/tmp/issueN.md` file (markdown formatting survives intact, complex bodies are easier to edit).
2. `gh issue create --repo owner/repo --title "..." --body-file /tmp/issueN.md --label "bug"`.
3. Verify each one was created: `gh issue list --repo owner/repo --state all --json number,title,url`.
4. If you posted a test issue by mistake (auth probe, etc.), close it immediately with an explanatory comment. You usually can't delete it without `delete:issue` scope, so the author will need to purge it.

**Issue body structure (works for most maintainers):**

```markdown
## Bug: <one-line summary>

<One-sentence problem statement>

### Reproduction
<2-4 commands the maintainer can run, with sample input>

### Root cause
<Cite the file and line number, e.g. "In `scripts/oracle_scan.py:180`, the regex
matches any TOML key, including those under `[tool.*]`.">

### Suggested fix
<Concrete code change, not just "should be better">

### Impact
<What downstream behavior is affected>
```

**Common mistakes:**
- **One issue, one bug.** Don't combine "deps_sample is wrong" + "entry points are missed" into a single report. Maintainers triage per-issue; combined reports get closed with "please open separate issues."
- **Don't include proposed patches unless asked.** Some maintainers want them; some find it presumptuous. Mention "happy to send a PR" at the bottom and let them ask.
- **Don't open PRs uninvited for new repos / solo devs / v0.x projects.** They may want to discuss the design in issues first. PRs for clear-cut bug fixes (typos, off-by-one) are usually welcome; PRs for refactors or architectural changes are usually not.
- **If you retracted a finding mid-investigation, mention it.** Something like "I initially thought the framework detector missed Flask, but hermes-webui is stdlib-only — that finding was wrong. The real issue is X." Maintains credibility for the rest of the report.

**Auth gotcha (this machine):** `gh` lives off-PATH at `/var/home/linuxbrew/.linuxbrew/Cellar/gh/2.93.0/bin/gh` and must be added to PATH explicitly per command (`export PATH="/var/home/linuxbrew/.linuxbrew/Cellar/gh/2.93.0/bin:$PATH"`). `gh auth status` works without elevation but `gh issue create` may succeed even when `gh repo view --json viewerPermission` reports `READ` — that field reflects collaborator membership, not token capability. Verify with `gh auth status --show-token` (shows scopes) before assuming you lack write access.

## Reference Examples

Two worked examples show the evaluation pattern in practice:

- **`references/shelby-evaluation-example.md`** — Shelby AI terminal assistant (2026-05-07). v0.1.1 solo Python project with provider abstraction and tiered safety system. Illustrates how to evaluate a same-class tool: what README signals to extract, which source files to prioritize, how to balance strengths vs weaknesses, and how to frame the verdict for a v0.1 solo project.
- **`references/hermes-project-oracle-example.md`** — Hermes Project Oracle scanner (2026-06-22). v1.0.0 Python tool that auto-generates AGENTS.md / CLAUDE.md. Illustrates the **"actually run it end-to-end"** branch: how to use a known-good target (the workspace itself) to expose detection misses, CLI bugs the README hides, and the gap between "generates output" and "understands the project".
- **`references/codegraph-evaluation-example.md`** — CodeGraph (2026-06-29). 55k-star TypeScript tool: tree-sitter + SQLite code knowledge graph with MCP tools. Illustrates evaluating a **large, popular project** where both source reading and end-to-end running were positive but surfaced real gaps (broken CLI mode, nonsensical scores, excessive results) that warranted **filing 4 upstream issues** with reproduction steps. Shows the batch issue-filing pattern: duplicate check → draft to /tmp files → `gh issue create --body-file` → verify.
- **`references/codegraph-evaluation-example.md`** — CodeGraph MCP code intelligence tool evaluation. Illustrates inspecting MCP tool definitions, daemon architecture, prompt-hook injection, read-only GitHub inspection, maturity assessment, and validating indexing/query quality against a real Android/Java codebase.
- **`references/google-health-cli-evaluation-example.md`** — Google Health CLI (2026-07-02). Go CLI from an unverified org claiming to be first-party Google. Illustrates: (a) **org-level legitimacy checks** (is_verified, rebranding history, copy-paste description errors), (b) **lightweight digest-entry investigation** pattern — `gh api` for metadata + README without cloning, (c) cross-referencing star velocity with web search for press coverage, (d) distinguishing "agent-first" design from "includes AI agent skills" marketing copy.

## Tone Guidelines

- Direct and honest. Say "this is fragile" if it is.
- Acknowledge the stage of the project — don't criticize a v0.1 solo project for not having enterprise features.
- Be specific. "The safety system is keyword-based and fragile" is better than "the safety needs work."
- Balance critique with genuine positives — total negativity is as unhelpful as blind praise.

## Pitfalls

1. **Don't review the README alone** — READMEs sell. Read the actual code to see if the architecture matches the claims.
2. **Don't ignore the project's stage** — a v0.1 from a solo dev should be judged differently than v2.0 from a well-funded org.
3. **Don't be vague** — "the code quality is okay" is useless. "The safety module uses string matching instead of LLM classification, so `DROP TABLE users` won't trigger DANGER unless it starts the command" is useful.
4. **Don't miss the license** — MIT vs GPL vs proprietary matters for adoption.
5. **Don't skip the build config** — `pyproject.toml`/`package.json` tells you version maturity, dependency weight, and test infrastructure in seconds.
6. **Don't frame everything as a comparison** — evaluate the project on its own terms first, then offer comparisons if relevant.
7. **Don't trust the README's "Quick Start" command blindly** — copy-paste it verbatim and run it. If the example path is ambiguous (e.g., `--output .oracle/` looks like a directory but is treated as a file), that's a real usability bug, not user error. Treat the README as a test fixture.
8. **Don't stop at "it ran"** — for auto-generating tools, read the actual output. A scanner that "supports 28 languages" but emits a fingerprint that doesn't describe what the project *does* is doing half the job. The output is the product, not the script.
9. **Don't leave scratch artifacts** — `rm -rf /tmp/<project>` and `/tmp/test-output` at the end of the evaluation. Bonus: a clean working directory signals to the user that nothing leaked. **Also clean up globally-installed CLI tools** — many modern dev tools install outside `/tmp` (e.g., `curl | sh` scripts that put binaries in `~/.local/bin/` and data in `~/.<toolname>/`). After the evaluation, remove the binary AND its data directory (e.g., `rm -rf ~/.codegraph ~/.local/bin/codegraph`), and run the tool's own `uninit`/`uninstall` command if it has one (e.g., `codegraph uninit . --force` removes the project-level `.codegraph/` index). Check `du -sh ~/.<toolname>` to see how much was left behind — CodeGraph's index was 192MB for a single project.
10. **Don't file a bug report on a null detection result without verifying the input has what you expected.** A "framework: non spécifié" output is only a bug if the target project actually uses a framework. If it's stdlib-only, the null is correct. Verify with `grep` / `head` before opening an issue — and if you already opened one based on a wrong assumption, retract it explicitly in the issue body or a follow-up comment. Credibility is per-author, not per-issue.

11. **Before declaring a protocol/API feature missing, grep the whole tree, not just the central registry.** Transport-level and legacy handlers often live outside the registry (e.g. a liveness ping answered directly in the WS read loop), and a false "that method doesn't exist" claim in a review is worse than no claim. Retract it out loud if you already said it.

12. **Run the repo's own quality gates before repeating its claims.** "Strict TypeScript" in a README is unverifiable until you run `tsc --noEmit` yourself; the same for lint, format, and test scripts. Report the failures with exact file:line so the finding is checkable.

13. **Check for trademark/name collision in shipped consumer apps.** A utility library called "Opera" is fine; a Play Store consumer app sharing a name AND the dominant brand color of a well-funded incumbent in the same category is a real legal risk the maintainers may not have weighed. Name it plainly in the review.

14. **Don't trust a single vision pass on brand assets.** A wordmark PNG was misread as a famous corporate logo on one analysis; re-check logos and icons from the actual file (pixel palette, shape) or the store listing before asserting "it copies/differs from X's logo" in a review.

15. **Verify flagship features are default-on, not opt-in.** Grep the defaults/config before repeating the README's pitch: a "semantic search" engine whose embedder is lexical feature-hashing unless a flag is set at index time is a different product than the name implies, and re-indexing is the only way to flip it once data is written.

16. **Check what an agent-facing tool sends WITHOUT being asked.** Read the tool docs/source for telemetry, auto-submitted "field reports", or feedback POSTs that fire by default; find the disable env var/flag and set it during the eval, and call the default-send behavior out in the verdict — the user should know an agent tool phones home before adopting it.

17. **Run server binaries loopback-only, never on an open bind.** Bind to `127.0.0.1` with auth on (if the tool has any), use a scratch data-dir, and kill the process at the end. Never point a server-side indexer at your home directory or real project trees during an eval — index a throwaway fixture instead; the test index grows unbounded and the eval data is disposable by design.

## Evaluating a Parallel Implementation of Something You Built

When the shared project is a competing/parallel build of a system you already run (same
backend protocol, same user), the goal shifts from maturity assessment to **feature
discovery**: what did they figure out that you haven't?

1. Read their server/backend first (protocol usage, data handling), then the UI. If the
   frontend source isn't published and only a prebuilt bundle ships, read the bundle —
   the ideas live in the rendered code, not the README or screenshots.
2. For every design idea that depends on a data shape, **verify the shape against your
   own live system before writing it into a plan.** Their source can assume things yours
   doesn't send (and vice versa). Probe with a throwaway session/fixture, capture the
   real payload, record it. Example: a third-party client showed rich write-tool diffs,
   but the actual tool result was `{resolvedPath}` only — `edit` was the one carrying
   `{diff, firstChangedLine, op, oldText, newText, perFileResults[]}`.
3. For every shortlisted feature, **verify data COVERAGE on the live system, not just
   shape** — curl the live API / query the DB and count how many records actually carry
   each field the feature needs. A feature built on an always-empty column is a dead
   premise (e.g. a paid-vs-worth report over zero priced records), and one that needs a
   field with 90% coverage is nearly free to backfill. Rank and caveat accordingly.
4. **Identify the keystone field behind feature clusters.** Often one missing ID column
   (a source-system record ID the import/add path resolves but discards) gates several
   downstream features (external links, pricing, taxonomy, image galleries). Rank that
   backfill first, state what it unlocks, and change the user's own add/import skill to
   persist the ID at resolve time instead of re-deriving it later.
5. For estimation/valuation features, verify the external API's prerequisites on the
   user's own account before planning on graded or per-condition prices — some sources
   only return them when account-level settings are filled in. Label floor-style
   estimates (cheapest active listing) as floors, not value.
6. Deliver the comparison as: a ranked shortlist table (feature | why it fits THIS
   user's setup | implementation cost), an explicit skip list with per-item reasons
   tied to what the user already has, and caveats as a short block after the table —
   not a maturity verdict. The deliverable is a build queue, not a grade.
7. Structure the take as three explicit lists: (a) where your implementation already
   matches or wins — validates the current design, say so and move on; (b) a **ranked**
   shortlist worth stealing, each with the data source it needs and whether a backend
   change is required; (c) ideas explicitly rejected and why (e.g. remote plugin install
   through a public tunnel = RCE surface; worktree isolation needs a merge story).
8. Deliver the review as a committed doc in your repo (e.g. `docs/research/<name>.md`)
   so the next build phase can cite it, not as chat-only prose — when the user wants
   one; chat prose is the default, offer the committed doc as the follow-up.
9. Surface-management ideas count too: lifecycle states that separate "finished, needs
   review" from "idle", pending/dropped status for commands that wait on a boundary,
   and synthetic views built client-side from data you already receive.

## Mining a Large Agent-Harness Repo for Borrowable Ideas

When the user points at a big agent/coding-harness codebase (or a major "we open-sourced our harness" release) and asks what can be adopted into their own agent stack, the deliverable is a **ranked shortlist of ideas with implementation cost**, not a maturity verdict. The `Evaluating a Parallel Implementation of Something You Built` section above governs the shape of the take; this is the mining procedure for a large multi-module codebase:

1. **Build the module map first.** Clone shallow to the scratch dir, then size every crate/package and list each one's public exports. In a 100+-crate monorepo the module map is the only index — reading source before the map wastes the budget on crates that turn out to be HTTP plumbing.
2. **Fan out subsystems to subagents; read the core loop yourself.** Dispatch one subagent per major subsystem (sandboxing, tools, multi-agent, extensibility, skills) while personally reading the agent loop, context assembly, and compaction — the parts the user's own stack is built around. Parent-level source reads are the only findings you can cite as verified.
3. **Verify the release framing before writing the take.** "Just open sourced" claims are usually broader or narrower than the delta implies — web-search the announcement and confirm which parts are new vs. long-public, so the take doesn't pitch old news as new.
4. **Score each idea on portability, not cleverness.** An idea is borrowable when it solves a problem the user's stack demonstrably has (context re-sent every turn, regex blocklists, back-loaded compaction). Note the port shape (what maps onto the existing architecture) rather than the original implementation's language or framework.
5. **Deliver ranked**: (a) high-value/low-cost borrows, (b) architecturally interesting but expensive, (c) skip with reasons. Cite file paths from the source repo for every claim.

Deep-dive notes on verified harness patterns (diffable context sections, async risk classifier with trusted-evidence model, compaction strategies, review rubric): `references/agent-harness-mining-notes.md`.

## Evaluating Skill Repositories

When the user shares a link to a *skill collection* repo (e.g. `github.com/someone/skills`) and asks "any useful skills here?" or "what can we learn from this?", the evaluation is different from a single-project review. You're not assessing one project's quality — you're batch-scanning dozens of skills to find patterns worth adopting or adapting.

### Technique

1. **Get the full file tree in one call:**
   ```bash
   curl -s "https://api.github.com/repos/OWNER/REPO/git/trees/main?recursive=1" \
     | python3 -c "
   import json, sys
   data = json.load(sys.stdin)
   for item in data['tree']:
       if item['type'] == 'blob' and item['path'].endswith('SKILL.md'):
           print(item['path'], item['size'])
   "
   ```
   File size is a useful proxy for skill richness — a 500-byte SKILL.md is probably trivial, a 15k one is rich.

2. **Batch-fetch all SKILL.md files** via `web_extract` (5 URLs per call, using `raw.githubusercontent.com/OWNER/REPO/main/<path>` URLs). Sort by size descending so you read the richest skills first.

3. **Cross-reference against the local library** (`skills_list` in parallel). For each external skill: does a local equivalent exist? Is the external approach better, worse, or different? Is it tool/person-specific or generalizable?

4. **Categorize into three buckets:**
   - **Adopt as-is** — generalizable, fills a gap, no local equivalent → create a new skill
   - **Pattern to adapt** — technique is good but implementation is tool/person-specific → extract the pattern, patch into an existing local skill
   - **Not useful** — too tool/person-specific or duplicates an existing skill → skip

5. **Report findings** with a summary table: skill name, category, what's useful, recommendation.

6. **If the user approves**, implement adaptations: create new skills, patch existing ones, generalize personal references, and publish if appropriate.

### What makes this different from a single-project evaluation

- You're scanning 20-30 skills, not one project — batch efficiency matters
- You're looking for *patterns and techniques* to borrow, not assessing one project's maturity
- The cross-reference against the local skill library is the key step — it determines whether to adopt, adapt, or skip
- Many external skills will be tool/person-specific (cmux, Pi Agent, specific products) — the value is in extracting the underlying pattern, not the implementation

## Modernization Planning

When the user asks for a modernization plan (not just an evaluation), extend the evaluation with:

1. **Dependency audit table** — package | current version | latest | status (outdated/EOL/deprecated/CVE)
2. **Migration path** — framework A→B, build system X→Y, with rationale for each choice
3. **Strategic decision** — evaluate 2-3 paths (fork, rewrite, contribute to alternative) with a recommendation
4. **Implementation roadmap** — phased plan with week estimates and checkboxes
5. **Risk assessment table** — risk | likelihood | impact | mitigation
6. **Success criteria** — measurable checkboxes

For large/complex modernization plans, use the **MoA parallel decomposition** pattern from `deep-research` skill — dispatch parallel subagents for independent dimensions (codebase, bugs/security, upstream compat) and synthesize into one plan.

## Verification

After completing an evaluation, verify you've covered:
- [ ] README read for architecture and features
- [ ] Metadata checked (stars, age, contributors, activity)
- [ ] Build config read for version and dependency signals
- [ ] At least 3 source files read (entry point, core logic, safety/config)
- [ ] If runnable: actually run it against a known-good target and read the output
- [ ] For mobile/app-store projects: toolchain gates (tsc/lint) run, CI gate coverage checked, shipped bundle grepped for baked hosts and EXPO_PUBLIC_* vars
- [ ] Default branch compared against latest release tag (commit distance + dates)
- [ ] Specific strengths identified (not "looks good")
- [ ] Specific weaknesses identified (not "could be better")
- [ ] Verdict framed in context of the project's actual stage
- [ ] Slug/name mentioned in reply so user can refer back to the project
- [ ] Scratch directories cleaned up
- **[ ] If bugs were filed upstream, each issue cites file:line, has reproduction steps, and is one bug per issue
- **[ ] Any retracted findings were explicitly mentioned in the issue body or a follow-up comment
- **[ ] If the repo is on GitHub and `gh` is available, API calls were used for read-only inspection instead of cloning
