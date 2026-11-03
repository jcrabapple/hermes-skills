---
name: interactive-project-building
description: "Scaffold a new project from scratch and set up bounded cron-driven iterative improvement. Use when the user says 'build something creative', 'keep improving X for N hours/days', 'start a project and iterate on it', or any request for long-running autonomous project development via cron."
version: 1.4.1
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [automation, cron, iterative-development, project-scaffolding, greenfield, autonomous]
    related_skills: [writing-plans, github-workflow, cron-debugging, test-driven-development]
---

# Interactive / Iterative Project Building

Scaffold a greenfield project, push v0.1.0 to GitHub, then set up a bounded cron job that iteratively improves it — one meaningful change per tick. The cron agent works autonomously; the parent session stays free.

## When to Use

- "Build something creative and keep improving it"
- "Set up a project and iterate on it for 72 hours"
- "Create X and use cron to add features over time"
- "Build something with a mixture of agents and models"
- Any request for long-running autonomous project development

## Workflow

### Step 1: Design the Project

Pick something that:
- Is genuinely useful (not a toy)
- Has a clear CLI or API surface
- Has 15-30 features on the roadmap (enough for many iterations)
- Can be incrementally improved without breaking existing functionality
- Has testable units

Good examples: uptime monitor, task manager, log analyzer, API gateway, file organizer.

**When the user asks for new project ideas, ground them in what already exists.** Before pitching anything, inventory `~/projects/` (repo names, READMEs, deploy configs like fly.toml/docker-compose), the skills library, and running services — then pitch seams BETWEEN existing systems, not standalone apps. The user's best projects chain what they already run (e.g. a new service reading the vinyl-catalog DB and posting to Last.fm via Home Assistant). A proposal that names the user's actual repos, cron jobs, and integrations lands; a generic idea list does not.

**Before scaffolding, write the plan where future sessions will find it:** `~/projects/<name>/docs/PLAN.md` (architecture, data model, phased milestones with checkboxes, failure-mode table) plus, if hardware is involved, `docs/SHOPPING.md` (phased bill of materials with prices, what the user already owns and doesn't need to buy, ordering notes). Plan-before-scaffold is legitimate: a session can end at the plan, with the user picking up Phase 0 later. Checkboxes in the plan serve the same role as the README roadmap for later cron/agent iterations.

### Step 2: Scaffold v0.1.0

Build a complete, working first version. Not a skeleton — a real tool that does something.

```
project/
├── README.md          # Full docs with roadmap
├── pyproject.toml     # Modern Python packaging
├── .gitignore
├── src/ or project/   # Source code
├── tests/             # Passing tests
└── config.example.*   # Example config
```

Must include:
- Working CLI or API entry point
- At least 3-5 meaningful features
- 5-10 passing tests
- README with: description, install, quick start, commands, changelog, roadmap

### Step 3: Create GitHub Repo and Push

```bash
# Create repo with gh
gh repo create owner/repo-name --public --description "..." --clone

# IMPORTANT: gh --clone goes to CWD, not ~/projects/.
# If you ran from ~, the repo is at ~/repo-name.
cd ~/repo-name

# IMPORTANT: Set SSH remote BEFORE first push (HTTPS hangs in agent env)
git remote set-url origin git@github.com:owner/repo-name.git

# Install, test, commit, push
pip install -e ".[dev]"
pytest
git add -A
git commit -m "feat: initial v0.1.0"
git push -u origin master
```

### Step 4: Set Up Bounded Cron Job

Use `cronjob(action='create')` with `repeat` for bounded iteration:

```python
cronjob(
    action='create',
    name='ProjectName Hourly Improvement',
    schedule='every 1h',
    repeat=72,  # 72 hours = 72 iterations
    prompt="""<self-contained prompt — see template below>"""
)
```

### Step 5: Monitor

The cron job delivers updates back to the origin chat. Each iteration:
- Picks one improvement
- Implements it (real code, not stubs)
- Runs tests
- Commits and pushes
- Reports what was done

## Cron Prompt Template

The prompt MUST be fully self-contained. Each cron run is a fresh session with zero context.

```
You are building and improving {PROJECT_NAME}, a {DESCRIPTION} at {PATH} (GitHub: {REPO_URL}).

Your job each hour:
1. Pick ONE meaningful improvement or feature to add. Rotate between these categories:
   - New feature ({list 5-8 specific feature areas})
   - Code quality (refactoring, error handling, type hints, docstrings)
   - Tests (coverage for new features, edge cases, integration tests)
   - Documentation (README, usage examples, help text, man page)
   - UX polish (output formatting, progress indicators, error messages)
2. Implement it. Write real, working code — not stubs.
3. Run `cd {PATH} && python -m pytest tests/ -v` to verify nothing is broken.
4. Update the README changelog and roadmap if appropriate.
5. Commit: `cd {PATH} && git add -A && git commit -m "type: description"`
6. Push: `cd {PATH} && git push`
7. Summarize what you did in your response.

Rules:
- Each improvement should be self-contained and the codebase should work after each commit.
- Keep tests passing. If you add a feature, add tests for it.
- Don't break existing functionality.
- Use the README roadmap to guide feature selection when unsure.
- After {N} iterations, write a final summary of everything built.
```

## Pitfalls

- **Immediate execution verification for cron setup**: After scheduling a project-building cron job with `cronjob(action='create')`, call `cronjob(action='run', job_id=...)` to run the first tick immediately. This confirms that prompt context, path/git resolution, test execution, and target platform delivery (Discord, Telegram, etc.) work cleanly before leaving the job on its schedule.
- **API response nested attribute fallbacks**: External public APIs (e.g. music or metadata endpoints like Deezer) frequently omit parent attributes (like `artist.name` inside an album list payload) on bulk endpoints. Always pass or fallback to parent-scope context during record mapping to prevent blank/null attributes in downstream processing.
- **Verify a local DB copy holds real data before building against it**: a repo checkout often ships with dev/test rows that do not match the deployed volume (a local `vinyl.db` contained 4 `Test Artist` rows while the real collection lived on the fly.io volume). Before writing code or a schema plan that queries a local SQLite/DB file, query its row count and sample rows first; if it's fixture data, pull the real data down or note the source-of-truth location in the plan as a Phase 0 task.
- **Hardware-shopping plans need an ownership pass**: when a plan involves buying components, list what the user ALREADY has (Home Assistant instance, API accounts, soldering tools, dev boards) as an explicit 'don't need to buy' section before the shopping list — it changes the bill of materials and prevents recommending duplicates. Include component-specific ordering notes (e.g. PN532 clone boards ship with a DIP switch defaulting to I2C — set it to SPI before wiring, or buy pre-soldered headers).
- **HTTPS git push hangs**: Always use SSH remote (`git@github.com:...`) for agent-driven repos. Set it up at creation time, not after the first timeout.
- **`gh repo create --clone` path**: Clones to CWD, not `~/projects/`. If you ran from `~`, the repo is at `~/repo-name`. Either `cd ~/projects` first or move it after.
- **Cron runs have no context**: Every detail (paths, commands, repo URL) must be in the prompt. The cron agent cannot ask questions.
- **Per-feature integration pattern across iterations**: Each new feature in this style of project touches the same set of files in roughly the same order: `models.py` (new fields on the config dataclass) → standalone `pulseboard/<feature>.py` module with a pure helper + a result dataclass → `monitor.py` async wrapper that calls the existing dispatcher then the new helper → `config.py` parsing + validation block → `cli.py` optional command + loop wire-in → tests covering pure logic, parsing, validation, and one integration test that monkeypatches the dispatcher → README: feature bullet, new section with field table + YAML example, changelog entry at the top, roadmap checkbox. Bump the version (semver minor) and commit. Skipping any one of these steps tends to produce a half-integrated feature that the next iteration has to clean up. **For features that record state-change events (incidents, deploys, alerts-with-history):** also add a new SQL table in `_init_schema()` with `CREATE TABLE IF NOT EXISTS`, a UNIQUE constraint on the natural key, and at least one index on the hot query path (often a partial index `WHERE ended_at IS NULL`). The recorder must run *after* alert evaluation in the loop and *regardless of whether an alert fires* — alerts are in-memory and may be suppressed; the event log is durable and must not be coupled. Add a `previous_status()` read accessor on the alert/state manager so the recorder can know the from-state *before* the manager advances. See `references/incident-timeline.md` for the full pattern (transition-only recording, peak-severity tracking, reconstruction from history).
- **In-place mirror refreshes vs full re-clones**: When extending a web archiving, mirroring, or scraping UI (like Kage / Kageboard) to support refreshing existing mirrors:
  - Add a dedicated refresh endpoint (e.g., `POST /api/mirrors/<host>/refresh`) protected by auth.
  - Wire it to kick off the underlying engine's refresh flag (`kage clone --refresh <url>`) rather than spawning a clean clone job.
  - Stream live job progress over the existing clone WebSocket/event channels so progress bars, page counts, and log output work identically without duplicating UI code.
  - Refresh operations update assets/pages in-place, so execution cost scales with the size of the target mirror — document this clearly in user-facing roadmaps/notes.
- **Bounded vs unbounded**: Always use `repeat` with a count. Never leave an open-ended cron doing iterative development — it will eventually degrade.
- **First commit must be working**: The cron agent starts from whatever state the repo is in. If tests are broken in v0.1.0, every subsequent iteration will be debugging instead of building.
- **README is the contract**: The roadmap in README guides the cron agent's feature selection. Keep it updated with a checkbox list so the agent can track progress. After completing each feature, move the item from `[ ]` to `[x]` and add a v0.X.Y changelog entry — the agent uses these to avoid re-doing work and to understand what shipped.
- **Don't scaffold empty repos**: The cron agent needs working code to iterate on. An empty repo with just a README will produce low-quality first iterations.
- **For SSL/TLS checker features, avoid the `getpeercert()` empty-dict trap**: Python's stdlib `ssl.SSObject.getpeercert()` returns `{}` whenever `verify_mode` is `CERT_NONE` — which is the natural setting when you want to inspect (not validate) a cert. To get full cert info, fetch the raw DER with `getpeercert(binary_form=True)` and parse it with `cryptography.x509.load_der_x509_certificate()`. The `cryptography` library is a justifiable runtime dep for any project that does SSL inspection.
- **For network-touching features, write a local fixture server**: When adding checkers that hit the network (TCP, HTTP, SSL, DNS, etc.), include a test fixture that spins up a local server in-process so tests are deterministic and CI-runnable without internet. See `scripts/local_tls_test_server.py` for a reusable SSL-server pattern.
- **For DNS checkers with dnspython, three traps will bite you**: (1) `dns.rdatatype.RdataType("A")` raises `TypeError` — use `dns.rdatatype.from_text("A")` instead. (2) MX/NS/CNAME/PTR target fields are `dns.name.Name` objects, not strings — they have no `.rstrip()`, so always `str(rdata.exchange).rstrip('.')`. (3) Hardcoded IP assertions in integration tests break when public DNS changes — query the actual IP first, then use it as the expected value. See `references/dns-monitoring.md` for the full pattern.
- **For HTTP body content validation, keep the validator standalone**: Put `validate_body()` in its own module as a pure function (no httpx). The HTTP checker calls it after a successful response and merges the result into `CheckResult.details["content_checks"]`. This gives you unit tests that don't touch the network, integration tests that mock httpx, and a CLI command (e.g. `pulseboard validate`) that reuses the same dispatcher. The full design — UP→DEGRADED downgrade, sentinel-vs-None for missing JSON paths, regex error capture, per-check outcome recording — is in `references/http-content-validation.md`.
- **When integration tests assert internal `details` dict shape, you're over-constraining**: Tests should verify user-visible contract (`status`, `error` fields), not which keys appear in `details`. If a test fails because the implementation records *more* in details than the test expects, the test is wrong — the implementation is more useful. Fix the test, not the impl.
- **Embedded YAML in Python triple-quoted strings needs single-quote escaping**: When writing YAML example configs embedded in Python `"""..."""` strings, `"\"indicator\""` produces `""indicator""` (double quotes) in the actual string — invalid YAML. Use YAML single-quote syntax instead: `'"indicator"'`. This applies to any YAML value containing double quotes inside a Python triple-quoted string. Test with `yaml.safe_load(EXAMPLE_CONFIG)` to catch it early.
- **Sibling subagent file collisions during cron runs**: When a cron job uses multiple tool calls, sibling subagents (or external processes) may revert your changes to shared files. After re-applying changes, always run `git diff --stat` to verify which files still have your edits. New files (`export.py`, `test_export.py`) survive because they're untracked — only modified tracked files are at risk. **Self-caused false positive:** the `patch` tool may also emit a sibling-subagent warning when the *same* agent made concurrent writes to the same file in the same turn (e.g. patch → patch on a heavily-edited file). Don't trust the warning blindly — verify with `git status` / `git diff <file>` to see whether the file is actually in the state you wrote. If it is, the warning is a false positive and you can proceed with `git add`.
- **Data export features: keep serialization composable**: When building CSV/JSON export, design `to_rows()` to accept both raw model objects and already-converted dicts. This prevents double-conversion bugs when helpers compose (`write_export` → `to_json` → `to_rows`). Full pattern in `references/data-export.md`.
- **`write_file` truncates large content silently**: When the content parameter exceeds roughly 7-8KB, `write_file` may save only the first part and silently drop the rest — no error, no warning. The fix: write the file in chunks. Either call `write_file` multiple times with smaller payloads (one per logical section) and use `terminal(cat file1 file2 > combined)` to join, OR `write_file` for the first chunk, then `terminal(command="cat >> file.py << EOF ...")` for the rest. Always `python -c "import ast; ast.parse(open('file.py').read())"` after a large write to confirm it's syntactically valid before continuing. Hit this with a 414-line notifications.py and a 600-line test file — the second write_file only saved the first ~half.
- **Mocking httpx.AsyncClient via monkeypatch: capture the original first**: If you monkeypatch `pulseboard.module.httpx.AsyncClient` with a factory that *re-resolves* `httpx.AsyncClient` from the (now-patched) module attribute, the factory calls itself infinitely. Fix: `import httpx as _httpx; _orig = _httpx.AsyncClient` *outside* the factory, then `monkeypatch.setattr("pulseboard.module.httpx.AsyncClient", factory)` where `factory` only references the closed-over `_orig`. The factory should also short-circuit when `transport` is already in kwargs so callers can override.
- **`patch` tool with `replace_all=True` matches across loop bodies**: When the same code shape appears in two `cli` commands (e.g. watch loop and dashboard loop both calling `notifier.dispatch_sync(alert, svc)`), a `replace_all=True` patch that only intends to add code to one location will silently duplicate the addition in the other. Always include enough surrounding context in `old_string` to disambiguate the exact insertion point, or use separate non-replace_all patches for each occurrence.
- **Picking up uncommitted work from the prior cron session**: Each cron run is a fresh session, but the working tree is not — the previous run may have left modified tracked files and new untracked files. Before doing anything else: run `git status` and `git diff --stat HEAD` to see exactly what was left. Then run `pytest tests/ -v` to see what passes vs. fails. Decide deliberately: (a) finish and commit what's there, (b) revert and start over, or (c) keep the working bits and discard the broken ones. Don't blindly continue partial work — read every diff, understand what was done, and check whether test coverage actually exercises the new code (see next pitfall). A feature that "passes 23 tests" can still have zero coverage of the actual dispatch path if all 23 tests are pure-renderer unit tests.
- **Test fixtures defined but never used = zero coverage**: When a test file has a `_Recorder` / `MockTransport` / `fixture` block but no test actually calls the function that uses the transport, the feature is untested despite passing tests. Look for: helpers/fixtures that are imported or defined in the file but no test in the file invokes them. Fix: add a `TestDispatch` / `TestIntegration` class with tests that call the real entry point against the mock. Run the new tests — they often surface wrong field names, brittle URL assertions, or missing imports the previous run never caught.
- **Verify dataclass field names before writing test fixtures**: When building a test fixture that constructs a dataclass instance, the field name you assume may be wrong (`check_type` vs `service_type`, `port` vs `listen_port`, etc.). This causes `TypeError: __init__() got an unexpected keyword argument 'X'` and forces a fix. Mitigate by reading the actual dataclass definition (or using `read_file` on `models.py`) before writing the fixture. The test failure is fast and the fix is small, but it costs a full test cycle — a quick `grep` for the class definition saves it.
- **Smoke-test CLI commands with `click.testing.CliRunner`**: After wiring a new command, verify it without touching real I/O. From the project root:
  ```python
  from click.testing import CliRunner
  from pulseboard.cli import cli
  r = CliRunner().invoke(cli, ['my-command', '--help'])
  assert r.exit_code == 0
  assert 'expected-text' in r.output
  ```
  For commands that load a config, write a temp YAML to `/tmp/test-config.yaml` and pass it via `-c /tmp/test-config.yaml`. The runner catches: import errors, missing imports in the new command, help-text typos, and missing Click option declarations. Pairs well with `git status` to confirm what changed before committing.
- **Default-argument class injection defeats `monkeypatch`**: When you want a test-mockable class injected into a function, the pattern `def f(x, cls: type = smtplib.SMTP)` binds `cls` at function-definition time — `monkeypatch.setattr("module.smtplib.SMTP", FakeSMTP)` cannot reach it. Use `cls: type | None = None` and resolve inside the body: `if cls is None: cls = smtplib.SMTP`. This is the same family of bug as the `httpx.AsyncClient` recursion trap above: anything that captures a "live" class object outside the function call site will freeze at import time. Applies to SMTP, but also `boto3.client`, `redis.Redis`, `urllib3.PoolManager`, etc. — any class users will reasonably want to mock.
- **`list("c@d.com")` silently corrupts list-typed config fields**: A user typo like `smtp_to_addrs: c@d.com` in YAML parses as a string, and `list("c@d.com")` returns `['c', '@', 'd', '.', 'c', 'o', 'm']` — technically a list, but not what the user meant. Always validate list-typed config fields explicitly: `if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw): raise ConfigError(...)`. Same applies to `alert_channels`, `tags`, `dns_expected`, and any other list field that the user can mistype. Trust `list(value)` to coerce, but not to validate.
- **`dict.get("key", default)` fails when the key exists with `None` value**: YAML `services:\n` (key present, no value) parses as `{"services": None}`. `raw.get("services", [])` returns `None` — not `[]` — because the key *exists*. Iterating over `None` then raises `TypeError: 'NoneType' object is not iterable`. Fix: use `raw.get("services") or []`, which catches both missing-key (`None` from `.get()`) and present-but-`None` (the `or` clause). This applies to any dict parsed from YAML, JSON, or TOML where an empty key is semantically the same as a missing key. Notifications module already used `or []` correctly; config parsing didn't — and 5 CLI integration tests were silently broken until the fix. Grep for `.get(..., [])` in any YAML-consuming codebase to find latent instances of this bug.
- **Async dispatch + blocking I/O needs `asyncio.to_thread`**: Adding a new notification backend (or any I/O path) that uses a synchronous library (smtplib, boto3, requests, redis-py sync, pymongo) will stall the `asyncio.gather` in the dispatcher for the duration of the slow call. Wrap with `await asyncio.to_thread(blocking_fn, ...)` so the event loop stays responsive. Generalizes to: any sync client added to an async dispatcher, retry loops, log writers, file uploads.
- **Test fixtures don't cross files**: A `_Recorder` / `MockTransport` helper defined in `test_notifications.py` is NOT available in `test_email.py` via parameter name — fixtures only cross files when they're in `conftest.py`. Either move the shared fixture to `conftest.py`, define a local copy in the new test file (cheap, ~10 lines), or build the mock inline in the test that needs it. For a brand-new test file covering a new backend, a local copy is usually the right call.
- **Click subcommand options must come AFTER the subcommand, not before**: When testing a Click group with `runner.invoke(cli, ["-c", path, "incidents"])`, Click raises `NoSuchOption(-c)` because group-level options like `-c`/`--config` are bound to the *subcommand*, not the group. The correct order is `["incidents", "-c", path]`. Easy to get backwards because POSIX intuition says "global options go first"; Click groups don't work that way. If you want truly global options (rare), use `invoke_subcommand=False` patterns or pass them via `cli.main(standalone_mode=False)`. When in doubt, test with `runner.invoke(cli, ["mycommand", "--help"])` first — Click will show the option placement in the usage line.
- **Schema migration via `CREATE TABLE IF NOT EXISTS` in `_init_schema()`**: For a small iterative project you don't need Alembic or a migrations directory. Add new tables (and their indexes) to `_init_schema()` with `IF NOT EXISTS`, and bump the schema version in your own head — old DBs will pick up new tables on next launch, new DBs get everything. Pair with a UNIQUE constraint on the natural key (e.g. `(service_name, started_at)`) for free idempotency on re-records. Add a partial index on the hot query path (`WHERE ended_at IS NULL`) so "what's still broken" stays O(few) as history grows. The trade-off: you can never rename or drop columns cleanly — when that day comes, you'll want to add real migrations.
- **Self-healing data: write a reconstruction function alongside the recorder**: Any feature that records events from a live loop should also have a `reconstruct_xxx()` function that walks the raw point data and produces the same output. This pays off three ways: (1) backfilling history from a pre-feature import, (2) rebuilding after a recorder bug is fixed, (3) sanity-check the live recorder by diffing its output against the reconstruction. For state-change events, the reconstruction has to handle "trailing outage" carefully — default to *open* (we don't have a closing event), and accept a `reference_now` arg that closes the trailing one at start (used for fixed historical windows). Keep the reconstruction in the same module as the recorder so future readers see both at once.
- **Static method with default-arg `labels=None` silently drops data when called bare**: A common Python pattern that bites hard in test-driven work — `_format_labels(labels: Mapping | None = None)` looks defensive, but `self._format_labels()` (no args) hits the default, returns empty string, and all label rendering silently disappears. No exception, no warning — just a payload that looks right until a test asserts `key="value"`. Fix: always pass the attribute explicitly (`self._format_labels(self.labels)`), or make the parameter required (no default). The same trap applies to any helper that accepts a "fallback or override" parameter with a None default — `def render(self, override=None)` followed by `self.render()` (intended to mean "render self with no override") silently uses the default behavior. This is the exact class of bug behind a 42→57 test progression where labels vanished from every metric output.
- **SQLite + stdlib `HTTPServer` = cross-thread `ProgrammingError`**: `HTTPServer.handle_request()` (and `ThreadingHTTPServer` in serve_forever mode) instantiates the request handler in a *new thread per request*. A SQLite connection created in the test's main thread cannot be used in the handler thread — `sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread`. Two fixes, pick one: (a) open the connection with `check_same_thread=False` (acceptable for test fixtures where you control all access), or (b) have the *same* thread that owns the storage do the rendering — for example, a `serve_metrics()` function with a `max_requests=N` test hook that runs `handle_request()` in the caller's thread N times then exits. Option (b) is cleaner because it exercises the real production handler code, not a test-only mock. Bonus: poll for socket readiness with `socket.create_connection(("127.0.0.1", port), timeout=0.2)` in a loop instead of a blind `time.sleep` — the actual bind-and-listen race is ~1-10ms on a quiet machine but unbounded under load.
- **Atomic textfile writes: `.tmp` + `Path.replace()` for any Prometheus/exporter pattern**: When writing a metrics payload (Prometheus textfile, JSONL ingest file, anything a scraper reads on a schedule), never write to the final path directly — a scrape that races the write sees a half-written file and either crashes the scraper or ingests garbage. Pattern: `tmp = target.with_suffix(target.suffix + ".tmp"); tmp.write_text(payload, encoding="utf-8"); tmp.replace(target)`. `Path.replace()` is atomic on the same filesystem, and `tmp.unlink()` is unnecessary because `replace` consumes the source. Pair with `mkdir(parents=True, exist_ok=True)` on the parent so nested collector directories (e.g. `/var/lib/node_exporter/textfile_collector/custom/`) work without setup. Generalizes to: any "scrape this directory" or "tail this file" ingestion pipeline where the consumer doesn't have its own buffering.
- **Adding multi-line CLI commands to large files: avoid shell/Python string manipulation**: When inserting a new Click command (50+ lines with decorators, nested quotes, and f-strings) into an existing `cli.py`, do NOT use `sed` insertions, Python `str.replace()`, or write-to-temp-then-splice approaches. Each has failure modes: `sed` can't handle multi-line strings with quotes reliably, Python string replacement can match the wrong occurrence or duplicate the insertion if the marker text appears twice, and shell heredocs break on nested quotes inside Click decorators. Instead: (1) write the new command to a temp `.py` file via `write_file`, (2) verify it parses with `python -c "import ast; ast.parse(open('tmp.py').read())"`, (3) use the `patch` tool with a unique `old_string` marker (e.g., the `@cli.command()` + first `@click.option` of the *next* command) to insert the content *before* that marker. The `patch` tool handles multi-line insertion cleanly because it's a find-and-replace, not string interpolation. This session burned ~8 iterations on failed insertion attempts before the feature was wired into the CLI.
- **Cron iteration limit mid-edit: do NOT commit broken tests**: When a session deadline (iteration cap, cron shutdown, context overflow) fires while you're partway through replacing a section of code — e.g. you renamed a helper from `_start_server` to `_spawn_server` and updated three of five call sites — the instinct is to commit anyway and let the next session fix it. Resist. Committing a test file that mixes old and new API names is worse than no commit: the next session starts with a misleading test count and may try to "fix" the wrong direction (the production code is fine; only the leftover references are broken). The right move is to explicitly report the blocker at the end of the summary — "two tests still call the removed `_start_server` mock, the production code is correct, next iteration will replace the call sites" — and leave the working tree in a clean-enough state that the next session can resume without first reverting. Reporting incomplete work honestly is always better than shipping a broken commit.
- **Each iteration starts with an "orphan module" discovery check**: A mature iterative project accumulates fully-built sub-features that never got wired into the CLI or runtime (the v0.10.0 ship discovered `pulseboard.groups` — 318 lines, no tests, no CLI command, no runtime integration despite being imported). Before picking the day's improvement, run: (1) `git log --oneline -20` to see what shipped recently, (2) `grep -n "from \.<module> import" pulseboard/*.py` for each non-core module to see what's imported-but-unused, (3) `ls tests/test_*.py` and cross-reference against `pulseboard/*.py` to find modules with zero test coverage, (4) **cross-check the README against the codebase** — search the README for each non-core module name and look at the Commands table / Features list / Quick Start block; if a module isn't mentioned anywhere in user-facing docs, it's a documentation orphan even when it's a perfect-code orphan in zero ways. Each orphan is a complete shippable vertical slice waiting to happen, and shipping one per iteration guarantees progress for as long as the orphan list stays non-empty. This is more reliable than picking from the roadmap checkbox list, because the roadmap is already checked-off-as-shipped in spirit even when the wire-up never happened.
- **Two flavors of orphan — wire-up orphan vs documentation orphan**: The classic orphan is "code exists but isn't called from anywhere" (the v0.10.0 example). But there's a second flavor that's easy to miss: a feature can be **fully built, fully wired, fully tested, and still be invisible to users** because the README doesn't mention it. The v0.11.0 ship found exactly this — `pulseboard.metrics` (725 lines), a complete `pulseboard metrics` CLI command with three output modes, and **50 passing tests in `test_metrics.py`**, yet the README's Commands table didn't list it, the Features list didn't mention Prometheus, the Quick Start had no example, the roadmap checkbox for "Grafana/Prometheus metrics export" was still `[ ]`, and there was no changelog entry for it. The lesson: orphan-discovery must include the README as a searched surface, not just the code. **How to ship a documentation-orphan fix in one iteration:** (a) add a full user-facing section to the README (modes, metric family table with types+meaning+labels, scrape-config / Pushgateway / textfile examples, 3-5 PromQL recipes, tuning notes), (b) add the command to the Commands table, (c) add one or more lines to the Quick Start block showing the most common invocation, (d) tick the matching roadmap checkbox (the agent that originally built it forgot), (e) write the changelog entry at the **top** of the Changelog section (not appended below — the next session reads new entries from the top), (f) bump `pyproject.toml` semver (minor for a pure-docs change is fine; signals to package consumers that something changed), (g) verify end-to-end with `pulseboard <command> --help` and a quick render against a seeded `Storage` (don't ship docs for a feature that doesn't actually work — 30 lines of Python smoke-test is enough), (h) commit on `master` and push. A docs-only change of this size is typically 100-150 insertions and one version line — the whole point is that the *code and tests are already done*; you're just making them discoverable. This is often the highest-leverage iteration you can pick, because real working features that nobody can find are zero user value, no matter how good the code is. If the feature is observability-shaped (Prometheus, OpenMetrics, statsd, logfmt, OpenTelemetry), the `python-observability-export` skill covers the format details — load it before writing the README section so the metric-family table, label set, and Content-Type header match what the code actually emits.
- **Look for stray tracked duplicate files at every iteration**: A long-lived iterative project accumulates ghosts — old files left behind from refactors (e.g. `groups.py` at the project root after the module moved into `pulseboard/groups.py`). These are usually `git ls-files`'d but not imported anywhere, so they don't break the build but they DO bloat the line count and confuse the next iteration. Each session: run `ls -la` at the project root (not just `pulseboard/`), then for each top-level `.py` file, `git ls-files <file>` to check if it's tracked, and `grep -rn "from <name> import\|import <name>" --include="*.py" .` to confirm it has no importers. Tracked-and-unused → remove with `git rm` (stages the deletion; doesn't lose history) and include in the commit. Repeat for old directories, old config examples, and old utility scripts.
- **Docker/Podman containerization with single-volume persistence (`ENV HOME=/data`)**: When adding Docker or Podman support to a CLI/application project that stores config, SQLite databases, or generated reports under standard user paths (`~/.config/app/`, `~/.local/share/app/`), set `ENV HOME=/data` in the `Dockerfile`. Pointing `HOME` at `/data` routes all stdlib/XDG path lookups to `/data/.config` and `/data/.local`, allowing users to persist all application state, config, and output using a single container volume mount (e.g. `podman run -v app-data:/data:Z app-name scan`). Include a `.dockerignore` to keep build artifacts and tests out of the context, and provide a lightweight `docker-compose.yml` for convenience. Always test the built image end-to-end with Podman/Docker (`build`, `track`/`config`, `scan`/`run`, `report`) before committing.
- **Stdlib HTTP server SIGTERM handling in containers**: Containers receive `SIGTERM` on `podman stop` / `docker stop`. Python stdlib `http.server.ThreadingHTTPServer` / `HTTPServer` ignores `SIGTERM` by default, causing `podman stop` to hang for 10 seconds before forcefully killing the process with `SIGKILL`. Always trap `SIGTERM` in `serve()` and convert it to `KeyboardInterrupt` so the server loop terminates cleanly in under a second:
  ```python
  import signal
  def _sigterm(_sig, _frame):
      raise KeyboardInterrupt
  signal.signal(signal.SIGTERM, _sigterm)
  ```

- [ ] Advanced clone options (`--scope-prefix`, `--exclude`, `--keep-media`, `--force`)
- [ ] Pack formats: binary viewer + desktop app (`--format binary`, `--app`, `--incremental`)
- [ ] Download packed archives from the UI
- [ ] Scheduled mirror refreshes

## Reference

- `references/workflow-example.md` — full end-to-end example with the PulseBoard project
- `references/ssl-certificate-monitoring.md` — technique for adding SSL cert checks (gotchas, code shape, test fixtures)
- `references/dns-monitoring.md` — dnspython pitfalls, record type handling, answer matching, testing patterns
- `references/http-content-validation.md` — UP→DEGRADED downgrade for body checks, standalone validator, sentinel-vs-None for missing JSON paths, regex error capture
- `references/data-export.md` — CSV/JSON history export pattern, SQLite query filters, composable serialization, CLI wiring, testing strategy
- `references/threshold-monitoring.md` — per-service SLO thresholds (latency + error-rate) with warning/critical downgrade, HistoryProvider pattern, severity merging, config validation, test plan
- `references/notification-channels.md` — HTTP notification backends (Slack/Discord/Telegram/webhook): per-channel renderers + thin async senders + dispatcher, status-color palette reuse, per-service routing, Telegram-specific gotchas (chat_id as query param, ok=false in 200), MockTransport testing without respx
- `references/email-smtp-channels.md` — non-HTTP notification backends (email/SMTP via stdlib smtplib): `asyncio.to_thread` for blocking I/O, `EmailMessage` multipart rendering, `X-PulseBoard-*` headers, HTML escaping to prevent XSS via service name, `list("str")` config-validation gotcha, default-arg class injection trap, fake-SMTP testing without a network
- `references/incident-timeline.md` — durable state-change event recording: transition-only rule, peak-severity tracking, partial index for open events, reconstruction from history, format_duration helper, CLI patterns (rich table / JSON / summary), test checklist
- `references/prometheus-metrics-export.md` — stdlib Prometheus text-format exporter: format spec compliance, label escaping, HELP/TYPE dedup, atomic textfile writes, `_format_labels(None)` silent-drop trap, SQLite+HTTPServer cross-thread trap, `max_requests` test hook for clean unit testing
- `references/service-groups-dependency-tracking.md` — service groups + dependency graph pattern: config validation (cycle detection via DFS), group aggregation with worst-case roll-up, dependency impact annotation on check results (conservative downgrade, transparent details), topological sort for check ordering, CLI design (default/graph/service modes), testing strategy
- `scripts/local_tls_test_server.py` — reusable local self-signed-cert TLS server for testing SSL probes
- `references/plaid-liabilities-sync.md` — verified Plaid Liabilities shapes, quota rules (Items are lifetime; never let agents create them), token encryption, and mock-testing pattern
