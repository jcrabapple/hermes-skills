# Workflow Example: PulseBoard

Real end-to-end example of the interactive-project-building pattern.

## Session Transcript (condensed)

### 1. Project Design
User: "Create a new repo and build something creative. Improve it hourly for 72 hours."

Chosen project: **PulseBoard** — personal uptime monitor CLI
- HTTP + TCP health checking
- SQLite history storage
- Rich TUI dashboard
- Webhook alerting
- YAML config

### 2. Scaffold (single session)
Created all files in one pass:
- `pyproject.toml` with click, httpx, rich, textual deps
- `pulseboard/models.py` — dataclasses for ServiceConfig, CheckResult, Status
- `pulseboard/config.py` — YAML loading with find_config() fallback chain
- `pulseboard/storage.py` — SQLite with WAL mode, summaries, pruning
- `pulseboard/monitor.py` — async HTTP/TCP checks via httpx
- `pulseboard/dashboard.py` — Rich tables with latency bars, P95/P99
- `pulseboard/alerting.py` — state change detection, webhooks
- `pulseboard/cli.py` — click group with 7 commands
- `tests/test_core.py` — 7 tests (models, storage, summary, prune)
- `README.md` — full docs with ASCII art, roadmap, changelog

### 3. Repo Creation
```bash
gh repo create jcrabapple/pulseboard --public --description "..." --clone
# Cloned to ~/pulseboard (ran from ~)

# HTTPS push timed out twice. Fixed with SSH:
git remote set-url origin git@github.com:jcrabapple/pulseboard.git
git push -u origin master  # worked
```

### 4. Cron Setup
```
cronjob(
    action='create',
    name='PulseBoard Hourly Improvement',
    schedule='every 1h',
    repeat=72,
    prompt=<self-contained prompt with all paths and instructions>
)
```

### 5. Iteration Categories
The cron agent rotates through:
1. New features (DNS, SSL, Prometheus, content validation, notifications)
2. Tests (coverage, edge cases, integration)
3. Documentation (README, examples, help text)
4. UX (output formatting, error messages)
5. Code quality (refactoring, type hints, docstrings)

## Lessons Learned

- **SSH from the start**: HTTPS push hung twice before switching to SSH. Always set SSH remote before first push.
- **Working v0.1.0 matters**: The 7 passing tests and complete CLI meant the cron agent could start adding features immediately, not debugging.
- **README roadmap drives iteration**: The checkbox roadmap in README gives the cron agent a clear queue of work items.
- **Self-contained cron prompt**: Had to include exact paths (`~/pulseboard`), exact commands (`cd ~/pulseboard && python -m pytest`), and the full workflow (implement → test → update readme → commit → push → summarize).

## Iteration Log (post-scaffold)

This is the running evidence that the cron-driven loop actually produces
shippable features, not stubs. Each iteration is self-contained: tests
pass, README is updated, commit is pushed.

### Iteration 2: SSL Certificate Monitoring (v0.2.0, 2026-07-09)

Picked from the roadmap: "SSL certificate expiry checks". Built:

- New `ServiceType.SSL` enum + `ssl_check.py` module (own file, not
  buried in `monitor.py`)
- Per-service `ssl_expiry_warning_days` (default 14) and `ssl_sni` config
- `pulseboard certs` CLI command with rich table + JSON + `--days N` filter
- Status mapping: UP / DEGRADED (within warning) / DOWN (expired/unreachable)
- Added `cryptography>=42.0` as runtime dep (justifiable — it's the
  right tool for SSL inspection)
- 10 new tests in `tests/test_ssl.py` using a local self-signed-cert
  TLS server fixture (see `scripts/local_tls_test_server.py` in this
  skill). All 18 tests pass.
- README updated: feature bullet, command in table, config example,
  v0.2.0 changelog entry, roadmap checkbox marked done.

**Key technique captured**: `ssl.SSLSocket.getpeercert()` returns `{}`
when `verify_mode` is `CERT_NONE`. Workaround: fetch
`getpeercert(binary_form=True)` and parse with
`x509.load_der_x509_certificate()`. Full details in
`references/ssl-certificate-monitoring.md`.

Commit: `493aef2 feat: SSL certificate expiry monitoring with certs command`
— 10 files changed, 704 insertions(+), 5 deletions(-), pushed to
`origin/master`.
