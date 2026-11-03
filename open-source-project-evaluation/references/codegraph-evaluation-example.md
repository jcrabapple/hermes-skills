# Example Evaluation: CodeGraph (colbymchenry/codegraph)

**Session:** 2026-06-29
**Evaluated when user said:** "What do you think about this? Useful?" (with a GitHub URL)
**URL:** https://github.com/colbymchenry/codegraph

## Project Profile

- **Stars:** 55,665 | **Forks:** 3,439
- **Created:** 2026-01-18 (~5 months old at eval time)
- **Contributors:** 40+ humans (colbymchenry: 507 commits, all others ≤16)
- **Language:** TypeScript | **License:** MIT
- **Version:** 1.1.2 (v1.0.0 released 2.5 weeks prior)
- **Tests:** 112 test files (vitest)
- **Issues:** 1000+ (active triage — many closed within hours)

## Architecture

Tree-sitter WASM parsers (21 languages) → SQLite knowledge graph (nodes = symbols, edges = call/instantiate/inherit relationships) → 7 MCP tools exposed to coding agents. Auto-syncs on file changes (git hooks + file watcher). Daemon-based MCP server. 100% local, with optional reasoning offload to any OpenAI-compatible endpoint.

Key architectural decisions:
- **SQLite + FTS5** for storage (boring, reliable, local)
- **Worker thread recycling** to deal with WASM linear memory that can't shrink
- **Cooperative yields** during sync reconcile to prevent main-thread wedging
- **Dynamic boundary detection** for runtime dispatch (Otto event bus, Celery tasks, Redux thunks, etc.)
- **Adaptive output budgets** scaled to project size
- **Degradable reasoning offload** — silently falls back to local source on any failure

## Evaluation Approach

This evaluation used the "actually run it end-to-end" branch (step 4b). The tool was installed, indexed against a real codebase (~27k files, 636 Java source files in an Android Mastodon client), and every CLI command was exercised with real queries.

## What Running It End-to-End Surfaced

### Strengths (confirmed by running)

1. **`codegraph explore` with natural-language queries returns relevant subgraphs + source in one call.** "how does the compose post fragment submit a status" correctly identified `ComposeFragment.publish()`, `actuallyPublish()`, the `CreateStatus` API call chain, and the error handling path.
2. **Dynamic boundary detection is real.** The explore output correctly identified `E.post(new StatusCreatedEvent(...))` as Otto event bus dispatch, noted the static call graph ends there, and listed candidate handlers. This is sophisticated runtime dispatch bridging.
3. **`callers`/`callees`/`impact` are tight and accurate.** `callers publish` returned 3 callers, all correct. `impact publish` returned 5 affected symbols. These are genuinely better than grep.
4. **`node <symbol>` returns structural outlines + caller/callee trails.** 130 members of ComposeFragment with types and line numbers. For `CreateStatus`, it returned verbatim source with the HTTP POST endpoint, idempotency key, and full caller trail.
5. **Auto-generated file deprioritization** in context formatter (pushes .pb.go/mocks to bottom).
6. **Reasoning offload is opt-in and degradable.** Never throws, never sets isError. Good design.

### Real Bugs / Gaps (only caught by running)

1. **CLI file-read mode is broken.** `codegraph node -f <file>` rejects with "missing required argument 'name'" — the `--file` flag doesn't make the `name` positional argument optional. File-read mode (positioned as a drop-in Read replacement) is inaccessible from CLI. Filed as #1044.
2. **Search result scores are nonsensical.** `codegraph query "CreateStatus"` displayed percentages like `12042%` — raw FTS5 BM25 scores with a `%` suffix, unnormalized. Cosmetically broken. Filed as #1045.
3. **Explore returns excessive results on broad queries.** "publish status to mastodon API" → 260 symbols across 124 files (40% of the project's Java files), including clearly unrelated symbols (barcode scanner, OAuth, Google Play Services). The correct symbols are ranked first, but the noise tail is long. Filed as #1046, referencing #765 and #982 which cover the scoring side from different angles.
4. **XML resource inflation.** 26,453 XML files (Android resources) indexed as file nodes with zero symbol extraction — 97% of files, 0% of symbols. Inflates DB size (78 MB vs ~15 MB), indexing time, and file counts. Filed as #1047.

## Issue Filing

Four issues filed, all with:
- Exact reproduction commands
- Expected vs actual output
- Root cause analysis citing file paths
- Specific fix suggestions
- Environment details (v1.1.2, project type/size)

All checked for duplicates against existing issues before filing. Issues #1046 and #1047 reference related existing issues (#765, #982, #699, #910) to help the maintainer see connections.

## Verdict

"CodeGraph is one of the most thoughtful code intelligence tools for the MCP ecosystem. The architecture is correct (tree-sitter + SQLite + MCP), the tool design accounts for real agent behavior patterns, and the test suite is serious. For a TypeScript/Python/Rust/Go project of any size, it will genuinely reduce tool calls and context bloat. However, it's 2.5 weeks past v1.0 with a solo maintainer, 1000+ open issues, and a commercial fork on the horizon. Use it, contribute back, but don't build critical infrastructure on it without paying attention to the trajectory."

## Why This Example Matters

The Shelby example showed evaluating by reading source carefully. The Project Oracle example showed running a tool to catch CLI bugs the README hides. This example adds a third dimension: **evaluating a large, popular project (55k stars) where the read-the-source analysis was positive AND the run-it analysis was positive, but both surfaced real gaps that warranted upstream issue filing.** The key lesson: even well-architected, popular tools have rough edges that only appear when you exercise them against a real codebase. The gap between "the README says it works" and "it works on your project" is where the real evaluation lives.

It also demonstrates the **filing-issues pattern**: check for duplicates with `gh issue list --search`, draft to `/tmp/issueN.md` files, cite file:line in each report, file with `--body-file`, verify each was created. Four issues filed in one batch, all unique, all with reproduction steps.
