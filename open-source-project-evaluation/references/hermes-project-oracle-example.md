# Example Evaluation: Hermes Project Oracle (iruzen-dono/hermes-project-oracle)

**Session:** 2026-06-22
**Evaluated when user said:** "Tell me what you think about this" (with a GitHub URL)
**URL:** https://github.com/iruzen-dono/hermes-project-oracle

## Project Profile

- **Stars:** 1 | **Forks:** 0 | **Watchers:** 0
- **Created:** 2026-06-22 (today — day of eval)
- **Contributors:** 1 (Iruzen, solo dev)
- **Language:** Python (3.11+, stdlib-only) | **License:** MIT
- **Version:** 1.0.0
- **Skill co-credit:** "Iruzen & Hermes Agent" — flag for review

## Architecture

Two-stage pipeline. `oracle_scan.py` walks a project and writes a JSON report (langs, frameworks, build systems, entry points, conventions, git context). `oracle_generate.py` renders that JSON into AGENTS.md / CLAUDE.md / Obsidian notes via three template functions plus a `full` mode. `oracle_vault.py` pushes the Obsidian note. Zero external dependencies, `pathlib` everywhere, ~1,400 lines of code total across three scripts.

## What Running It End-to-End Surfaced

This is the second worked example because the *read-the-source* path would have given a much rosier picture than the *run-it* path. Both are needed.

### Strengths (confirmed by running)

1. **Speed is real.** 0.17s for 1,322 files across 97 dirs. Stdlib-only pays off.
2. **Two-stage split is the right architecture.** Scan → JSON → render templates. The JSON is human-readable, the render step is decoupled and re-runnable.
3. **Three templates in one pass** (`full` mode → AGENTS.md + CLAUDE.md + Obsidian note) is a clean UX.
4. **Honest pitfalls section in SKILL.md.** Explicitly says "le scan détecte la stack technique, pas le business — demande toujours 'c'est quoi ce projet?'". Rare for an auto-generator to admit its limits.
5. **Reasonable detection breadth on paper** — 30+ languages, framework cross-checks across `package.json` / `pyproject.toml` / `Cargo.toml` / `pom.xml`.

### Real Bugs / Gaps (only caught by running)

1. **CLI behavior bug the README hides.** README example: `--output .oracle/` (trailing slash, looks like a directory). Actually treats the path as a literal file — running it produced a *file* named `.oracle` in `/tmp/`, not a directory. README is misdocumented.
2. **Framework detection miss — but verify the miss first.** Initial reading: scanned `hermes-webui` → output `framework: non spécifié` and assumed the detector was broken. **Wrong.** A quick `grep -i flask pyproject.toml` returned no matches, and `server.py` imports `from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer` — the project is stdlib-only with no framework to detect. The detector returned an honest null. **Lesson: before reporting a detection miss as a bug, verify the project actually has the thing being missed.** "framework: non spécifié" on a stdlib project is correct output, not a coverage gap. (The detector *does* still have a real coverage gap for `pyproject.toml`-managed Python deps vs. `requirements.txt` — but that needs to be tested on a project that *has* a framework, not inferred from a null result.)
3. **Entry points: `[]`.** Real entry files at the root (`bootstrap.py`, `mcp_server.py`, `server.py`) were missed. The detector matches a hardcoded whitelist of names.
4. **Misleading structured field.** `build_systems[0].parsed.deps_sample` returned `['target-version', 'extend-exclude', 'select']` — those are `[tool.ruff]` config keys, not actual dependencies. Output looks well-formed but the semantics are wrong. (The AGENTS.md template only shows counts, not names, so the bug stays hidden unless you read the raw JSON.)
5. **Generated AGENTS.md is structural, not semantic.** It says nothing about *what the project does*. No "this is the Hermes Agent web UI", no entry points, no route summary, no mention of Flask. It's a tree + extension histogram + canned agent-rules footer. The pitfalls section acknowledges this honestly; the README's "agent understands the project instantly" pitch oversells.

## Verdict

"Well-executed v1.0.0 work from a single author with the right architecture but a thin detection layer. The two-stage scan-then-render design is good, stdlib-only is correct, and the SKILL.md pitfalls section is unusually self-aware. But the framework detector has obvious coverage holes (no `pyproject.toml` Python deps), entry-point detection is naive, and the generated AGENTS.md is a structural summary, not actual project understanding — a starting point, not a finished file. Worth watching as it matures, not installing as a default skill yet."

## Why This Example Matters

The Shelby example (May 2026) showed how to evaluate by reading source carefully — the safety-module bug, the "semantic search" that's just keyword matching. This example shows the **complement**: for runnable tools, *run them*, and use a target project the agent already understands (the workspace itself) as the test case. Reading `oracle_scan.py` would have shown you the framework-detection table and looked comprehensive. Running it against a Flask project showed the gap in two seconds.

It also shows two important patterns:
- **"Quick Start as test fixture"** — the README's example command is itself a test. A misdocumented CLI is a real bug worth calling out, not a user error to paper over.
- **Verify the negative before reporting it.** A null detection result (`framework: non spécifié`) is only a bug if the target has what the detector should be finding. `grep` first, then file. This was caught *during* the evaluation of hermes-webui — initial instinct said "framework detector is broken," but the project is stdlib-only HTTP, so the null is correct. The discipline of verifying before reporting kept the filed issues focused on real bugs (CLI flag, entry points, deps_sample).

## Cleanup Note

Scratch dirs (`/tmp/hermes-project-oracle`, `/tmp/oracle-test`, `/tmp/oracle-full`) were removed at the end. Nothing left behind in `hermes-webui/` since the scan was output-only. Always clean up `/tmp` artifacts after an evaluation run.
