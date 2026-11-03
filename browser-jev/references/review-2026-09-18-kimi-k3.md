# Kimi K3 review of the Jev stack — 2026-09-18

Reviewer: moonshotai/kimi-k3 via Nous Portal inference API (OAuth token from
~/.hermes/auth.json). Two batches, ~$0.09 total. Triage by Damien: every finding
verified against code before action.

## Batch A — browser-jev port (jev_browser.py, snapshot.js, SKILL.md)

- A1 CRITICAL scroll crash (KeyError 'node', missing mouseWheel branch) — REAL,
  port divergence from upstream. FIXED: scroll branch added; verified live 0->2800px.
- A2 MEDIUM text-helper failure escaped run() — REAL. FIXED: loop errors degrade
  to blocked with history preserved.
- A3 MEDIUM autocomplete settle check used e.bottom/e.top instead of r.bottom/r.top —
  REAL, port-introduced (upstream was correct). FIXED.
- A4 LOW StalePage from re-observation escaped run() — REAL. FIXED: one re-observe
  retry per tick, then blocked.
- A5 LOW phantom HERMES_JEV_PLUGIN_DIR in error text — REAL. FIXED: override implemented.
- A6 LOW _load_env imported all of ~/.hermes/.env into os.environ — REAL. FIXED:
  only OPENROUTER_API_KEY/JEV_TEXT_MODEL.
- Suggestion: surface omitted_actions — DONE (result dict + SKILL.md).
- Verified OK: freshness guards, occlusion checks, validate_choice, password/file
  input exclusion, DONE re-verification.

## Batch B — integration (hermes_jev/client.py, jev_upstream_check.py)

- B1 MEDIUM HERMES_JEV_TIMEOUT env parse crash in client __init__ (unlike configure()) —
  REAL, third-party pinned plugin: NOT patched locally. Report upstream.
- B2 MEDIUM _configured_base_url shared across providers (OpenRouter override leaks
  into TypeSafe branch and vice versa) — REAL, third-party: report upstream.
- B3 LOW unbounded response read — third-party: report upstream.
- B4 LOW no retry/backoff on transient failures — third-party: report upstream.
- B5 LOW non-atomic watchdog state write — REAL, mine. FIXED: mkstemp + os.replace + mkdir.
- B6 LOW partial-failure exit-code semantics — accepted as-is (update still delivered).
- B7 dead custom-transport error path in urllib transport — no action.

## Test evidence after fixes

- Wikipedia regression: done, 2 steps, 3.9s.
- Scroll executor test: 6 scrolls, 0->2800px, no stale failures.
- Watchdog: silent, exit 0 after atomic-write change.
- T2 lesson: Jev claimed DONE (conf 0.49) on a visibility goal without scrolling —
  visibility goals are unverifiable; prefer URL-verifiable goals.
