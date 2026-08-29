# Stale-Error Verification — Recipe and Case Study

When the nightly log review escalates an error to the user, the error should be
verified as *currently* failing. This reference collects the diagnostic recipe
and a worked example (Hindsight `ModuleNotFoundError`) showing the false
alarm pattern and how to detect it.

## When to use

Triggered by any of:

- The nightly log review flags a recurring error as "HIGH" or "broken"
- User pastes a log-review excerpt and asks "is this real?"
- You see an `ImportError` / `ModuleNotFoundError` in `~/.hermes/logs/errors.log`
- The log review and a quick service health check disagree

## Three-step verification (run in order)

```bash
# 1. When did the error last appear?
grep "ModuleNotFoundError.*hindsight_client" ~/.hermes/logs/errors.log | tail -1
# → 2026-06-02 13:40:48,509  (i.e. 21+ hours ago at review time)

# 2. Is the package actually installed and importable in the gateway's venv?
ls ~/.hermes/hermes-agent/venv/lib/python3.11/site-packages/hindsight_client/ 2>/dev/null
~/.hermes/hermes-agent/venv/bin/python -c "import hindsight_client; print('OK')"
# → OK

# 3. Does the service / actual functionality work end-to-end?
curl -s --max-time 5 http://127.0.0.1:8888/health
# → {"status":"healthy","database":"connected"}
```

If step 1 is stale (>1 hour old) AND step 2 imports cleanly AND step 3 is
healthy: **the alarm is false**. Report it as historical in the summary
section, not in top-issues.

If step 1 is fresh OR step 2 fails OR step 3 fails: **the alarm is real**,
escalate as normal.

## The Hindsight `hindsight_client` case (2026-06-02 / 2026-06-03)

### What the report claimed

Nightly review (job `b5349ea67437`, run 2026-06-03 00:02 UTC) reported:

> `hindsight_client` module missing — memory retention is broken
> ACTION: pip install hindsight_client in the Hermes agent's Python environment

### What the underlying log actually showed

```
2026-06-02 11:23:13,528 WARNING plugins.memory.hindsight: Hindsight retain failed: No module named 'hindsight_client'
2026-06-02 11:37:51,345 WARNING plugins.memory.hindsight: Hindsight retain failed: No module named 'hindsight_client'
2026-06-02 13:02:01,368 WARNING plugins.memory.hindsight: Hindsight retain failed: No module named 'hindsight_client'
2026-06-02 13:33:02,507 WARNING plugins.memory.hindsight: Hindsight retain failed: No module named 'hindsight_client'
2026-06-02 13:36:41,903 WARNING plugins.memory.hindsight: Hindsight retain failed: No module named 'hindsight_client'
2026-06-02 13:40:48,509 WARNING plugins.memory.hindsight: Hindsight retain failed: No module named 'hindsight_client'
# [end of list — no more occurrences]
```

Last error: **2026-06-02 13:40:48 UTC**. Report time: **2026-06-03 00:02:17 UTC**.
Gap: **10+ hours of silence**.

### What was actually going on

The Hindsight plugin defaults to `mode: "cloud"` and the cloud import path
(line 923 in `~/.hermes/hermes-agent/plugins/memory/hindsight/__init__.py`)
does `from hindsight_client import Hindsight`. The package was installed
since 2026-05-19.

The 5 errors between 13:33 and 13:40 lined up exactly with a `hermes-agent`
upgrade:

```
2026-06-02 13:32:31  .../site-packages/hermes_agent-0.15.1.dist-info
2026-06-02 13:32:31  .../site-packages/aiohttp-3.13.4.dist-info
```

A pip install was in flight during the gateway restart. While `.dist-info`
directories were being replaced, the `hindsight_client/` package directory was
momentarily in an inconsistent state — the writer thread retried the import
and failed. By 13:40 the install settled, imports worked again, and the
errors stopped. **The gateway is fine; the failure was a transient install
race.**

### What a verification-driven report would have said

> Nightly Log Review — 2026-06-03
>
> **Health: GREEN**
>
> - [STALE] Hindsight retain `ModuleNotFoundError: No module named 'hindsight_client'` — 6 occurrences, last at 2026-06-02 13:40 UTC. Correlates with hermes-agent 0.15.1 upgrade; not currently failing (package imports cleanly, retain via `HindsightMemoryProvider.sync_turn()` succeeds, Hindsight `/health` returns `healthy`).

vs. the actual report which escalated it as "HIGH" with a `pip install`
recommendation that would have been a no-op (package already installed).

## Why the recurring false alarm happens

The nightly log review prompt is:

> Review the last 24 hours of system logs for errors or warnings.

The LLM doing the review dutifully scans the 24h window and reports anything
that matches error patterns. It does not check whether the error is *still*
firing. The same alarm was raised for **9 consecutive nights** (May 24 → June
3) before the user noticed.

## Optional: tighten the review prompt

If this false-alarm pattern recurs, append to the cron job's prompt:

> Before including an error in the report, run
> `grep "PATTERN" ~/.hermes/logs/errors.log | tail -1` to confirm the most
> recent timestamp. Errors whose last occurrence is more than 1 hour old and
> which have no other corroborating signal should be marked `[STALE]` in
> the summary section, not escalated to top-issues.

## Related signals worth checking in the same pass

While verifying an "X is broken" alarm, also check:

| Signal | Command |
|---|---|
| Gateway process start time | `ps -o lstart= -p $(pgrep -f 'hermes_cli.main gateway')` |
| Recent venv package changes | `find ~/.hermes/hermes-agent/venv/lib/python3.11/site-packages -name '*.dist-info' -mtime -1` |
| Service `/health` | `curl -s http://127.0.0.1:PORT/health` |
| Last successful operation | check the relevant `last_*_at` field in the service's data dir or API |

If a `.dist-info` mtime is within minutes of the error burst, the
**upgrade-race hypothesis** is the most likely root cause. Restart the
gateway (`systemctl --user restart hermes-gateway`) only as a last resort —
usually imports recover on their own within a few minutes.
