---
name: nightly-system-log-review
description: "Review system and application logs for errors/warnings over the last 24 hours, filter known noise, and deliver a consolidated health report via email (AgentMail). Use when running a nightly or periodic system health check, log audit, or error review cron job."
tags: [monitoring, logging, devops, health-check, cron, agentmail, remediation]
---

# Nightly System Log Review

Review system and application logs for errors/warnings over the last 24 hours, filter environment-specific noise, and deliver a consolidated health report via AgentMail.

## Triggers

This skill applies when the user asks to: "Review logs for errors/warnings", "Nightly log review", "Check system health", "Look for issues in the logs", "Audit errors from the last 24 hours", "Send a health report".

## Standard Log Sources

Check these sources in order:

### 1. System Logs (journalctl)

```bash
journalctl --since "24 hours ago" --priority=0..3 --no-pager
```

- Priorities: 0=emerg, 1=alert, 2=crit, 3=err
- Use `grep -v` to filter out known noise (see Known Noise section)

### 2. Syslog (/var/log/syslog or /var/log/messages)

These may not exist on immutable distros (Aurora/Silverblue). Check with:

```bash
ls -la /var/log/syslog /var/log/messages 2>/dev/null
tail -500 /var/log/syslog 2>/dev/null || tail -500 /var/log/messages 2>/dev/null
```

### 3. Hermes Agent Logs

Located at `~/.hermes/logs/`:

| File | Contents |
|------|----------|
| `errors.log` | Python-level errors and warnings -- the main diagnostics file |
| `agent.log` | Full agent run logs (info, warnings, errors) |
| `tui_gateway_crash.log` | TUI gateway crash/restart stack traces |
| `update.log` | Hermes update history |
| `gateway.log` | Gateway-level network/platform logs |

Check errors.log first -- it is the most useful for daily review:

```bash
# Errors in the last 24h
grep "2026-04-27" ~/.hermes/logs/errors.log | grep -c "ERROR"
grep "2026-04-27" ~/.hermes/logs/errors.log | grep -c "WARNING"

# Unclosed sessions (resource leak indicator)
grep "2026-04-27" ~/.hermes/logs/errors.log | grep -c "Unclosed"
```

Key patterns to look for in errors.log:
- `Hindsight sync failed` -- memory service was down during an agent session
- `Unclosed client session` / `Unclosed connector` -- asyncio resource leaks
- `Telegram polling reconnect failed` -- intermittent network issues
- `API call failed after N retries. HTTP 429` -- rate limit/quota exceeded
- `Discord Slash command sync timed out` -- gateway restart cycles
- `personality is set but agent.personalities is empty/null` -- config mismatch
- `Skipping legacy unprefixed voice mode key` -- config migration noise

### Pattern Remediation

When the report flags a pattern and the user asks "what's this about?" or wants it fixed, use the following guide:

| Log Pattern | Root Cause | Fix |
|---|---|---|
| `display.personality is set but agent.personalities is empty/null` | `display.personality: technical` (or other value) is set in config.yaml but no `agent.personalities` dict exists. The TUI gateway check (server.py:900-911) skips the overlay with a warning — not a crash. | Either (a) remove the `display.personality` line if you don't need TUI personality overlay, or (b) add `agent: { personalities: { technical: "You are a technical expert" } }` to config.yaml, or (c) set `display.personality` to `none`/`default` which the code treats as no-op. |
| `Hindsight sync failed` | Hindsight memory service (container) was offline or unreachable during an agent session. Usually the container needs restarting. | Check `podman ps -a --filter name=hindsight`, restart with `podman restart <id>`, verify via health check endpoint. |
| `Hindsight 500 with embedded 401 "User not found"` | Hindsight container called OpenRouter for LLM processing (reflect, recall, retain) and OpenRouter returned 401 "User not found". Can be either (a) **transient** — OpenRouter briefly flaked, container restart resolves, or (b) **persistent** — missing `HINDSIGHT_API_LLM_BASE_URL` env var causing Hindsight to default to OpenAI's endpoint instead of OpenRouter. | **Diagnose:** Check container env vars (`podman inspect hindsight --format '{{json .Config.Env}}'`). If `HINDSIGHT_API_LLM_BASE_URL` is present and the key tests valid (`curl -s https://openrouter.ai/api/v1/models -H "Authorization: Bearer $KEY"`), it's transient — restart the container. If `HINDSIGHT_API_LLM_BASE_URL` is missing or wrong, recreate the container with correct env vars (see hindsight-self-hosting skill Gotcha #9). |
| `Unclosed client session` / `Unclosed connector` | asyncio aiohttp sessions not being closed cleanly. Usually harmless but indicates a code path that's not using `async with`. | Typically self-resolving. If persistent, grep the error count per run — high counts (>50) suggest a tool leak worth reporting upstream. |
| `Telegram polling reconnect failed` | Intermittent network blip or Telegram API timeout. | Usually self-healing on next polling cycle. If persistent (>10/day), check network connectivity and Telegram bot token validity. |
| `API call failed after N retries. HTTP 429` | Rate limit exceeded on an LLM provider (OpenAI, Anthropic, OpenRouter, etc.). | Reduce request concurrency, switch to a different tier/model, or wait for the rate window to reset. Check provider dashboard for quota usage. |
| `Discord Slash command sync timed out` | Discord gateway restart or rate limit on slash command registration. | If isolated, ignore — normal during gateway restart cycles. If persistent, check Discord bot permissions and guild count. |
| `Skipping legacy unprefixed voice mode key` | Config migration artifact — voice mode keys stored without the `voice-` prefix in an older version of Hermes. | Re-enable voice mode on the affected chats via `/voice` command to upgrade the config entry. Harmless if left alone. |

### 4. Container Logs

If running containerized services (Hindsight, Dynacat, Miniflux, etc.):

```bash
podman logs --since 24h <container-name> 2>&1 | grep -iE "error|warn|fail|panic"
```

## Known Noise (Environment-Specific)

Filter these out when reporting -- they are expected on Fedora Immutable/Aurora:

- **podman-user-generator failures**: `/usr/lib/systemd/user-generators/podman-user-generator failed with exit status 1` -- occurs every ~5 min on Aurora when podman is not enabled in user mode. Not a functional issue.
- **Dynacat RSS feed errors**: `Failed to get RSS feed url=... status code 404` -- dead/removed RSS URLs. Flag once in summary but note if persistent.
- **Dynacat YouTube feed errors**: `Failed to fetch youtube feed channel=... status code 404` -- old playlist_id-based feeds that YouTube stopped serving.
- **Dynacat feed timeouts**: `context deadline exceeded` or `connection reset by peer` -- intermittent network issues, expected.
- **Voice mode migration warnings**: `Skipping legacy unprefixed voice mode key` -- config migration artifact, re-enable voice on those chats to resolve.
- **TUI gateway SIGTERM captures**: Normal shutdown/restart behavior from systemd or updates.
- **composefs / at 100%**: Aurora/Silverblue uses a 41MB read-only composefs overlay for the root filesystem. `df -h /` always shows 100% usage — this is expected, not a problem. The real user data lives on `/var/home`. Never report composefs root as "disk full".

## Report Delivery

Use AgentMail Python SDK to send the report. Format as plain text for best deliverability:

```python
client.inboxes.messages.send(
    inbox_id="you@example.com",
    to="recipient@example.com",
    subject="Nightly Log Review - YYYY-MM-DD",
    text=report_text
)
```

### Report Structure

1. **Date and host**
2. **Summary** -- one-line health assessment (GREEN/YELLOW/RED)
3. **System-level findings** -- from journalctl
4. **Application findings** -- from Hermes logs, categorized by service
5. **Recurring patterns** -- known noise with count of occurrences
6. **One-time issues** -- singular events that may need attention
7. **Recommendations** -- any actionable items

## Health Classification

| Color | Criteria |
|-------|----------|
| GREEN | Only known noise or isolated low-severity events |
| YELLOW | Medium-severity issue (e.g., API quota hit, service restart loop) |
| RED | Service failure, hardware error, OOM, data loss, persistent crash |

## Pitfalls

- **Don't include test content in the report.** The report should be real findings only.
- **Don't send empty reports.** If genuinely nothing new, respond with `[SILENT]` to suppress delivery (for cron jobs).
- **journalctl can be very verbose.** Filter with `grep -v` aggressively for known noise before analysis.
- **Hermes logs grow large** (agent.log can be 35K+ lines). Use `tail -100` or `grep` with date filters, not full reads.
- **grep date patterns:** Use `YYYY-MM-DD` format matching the log timestamps (errors.log uses `2026-04-27`, journalctl uses `Apr 27`). Always use dynamic dates in scripts: `$(date +%Y-%m-%d)` for errors.log format, `$(date +"%b %d")` for journalctl format. Never hardcode dates — cron scripts that hardcode will only work on that one day.
- **Dynacat errors repeat every ~25-30 minutes** -- don't report each occurrence individually, summarize as "X occurrences of dead feed URLs".
- **Don't call tools not available in cron context.** In cron sessions, `delegate_task`, `memory`, `patch`, and `browser_console` are not available or not functional. If the cron job prompt instructs you to use these tools, report the prompt template as needing a fix rather than attempting unavailable tools. Email delivery should use the AgentMail Python SDK via `python3 -c` or a heredoc script to `/tmp/`.
- **git stash conflicts from auto-update.** When hermes-agent auto-updates, it may leave files in conflicted state. The stashed changes are preserved with a ref like `0dcd97d28df3d62f...b7b0`. Flag 14+ conflicted files as [HIGH] priority in the report -- recommend running `hermes update` interactively to resolve, or `git stash drop` to discard local changes.
- **Stale errors get reported as current — verify error currency before alerting.** A common failure mode: an error string appears in the 24h log window (so the LLM dutifully includes it in the report) but the last actual occurrence was hours or days ago and the underlying problem has since resolved. The reviewer greps by pattern; it does not check whether the failure is *still happening*. The fix is a one-liner: for any error you intend to escalate, check its **most recent** timestamp, not just its count.
  ```bash
  # Bad: how many times did this error appear in 24h?
  grep -c "ModuleNotFoundError" ~/.hermes/logs/errors.log
  # Good: when did it last appear?
  grep "ModuleNotFoundError" ~/.hermes/logs/errors.log | tail -1
  ```
  Report escalation only when the most recent occurrence is within a few hours of *now*. Otherwise classify as `[STALE]` (noted in summary, not in top-issues) and move on. A full verification recipe — including the live-import check that catches "package is installed but the running process can't see it" — lives in `references/stale-error-verification.md`.

  **ACTIVE/STALE/HISTORICAL classification (recommended for cron prompts):** Force the LLM to classify every error cluster before reporting:
  - **ACTIVE** — last-seen within the last 1 hour, verified by fresh grep. Real ongoing issue.
  - **STALE** — last-seen in the past 1–24h, but zero occurrences in the last 1h. Note briefly with "(appears to have resolved)". Do not recommend action unless genuinely concerning.
  - **HISTORICAL** — appeared in previous daily reviews but NOT in this 24h window. Skip entirely.

  This classification prevents the "9-day false alarm" pattern where the same stale error gets flagged every night because the prompt greps 24h without checking currency. The June 2026 `hindsight_client ModuleNotFoundError` false alarm was fixed by adding this classification to the cron prompt.

## Verification Recipes

Quick checks to run before including an error in the report. Each is one or two lines.

### Is this error still happening right now?

```bash
# Most recent occurrence of any error pattern (replace PATTERN with your regex)
grep "PATTERN" ~/.hermes/logs/errors.log | tail -1
```

If the most recent timestamp is more than ~1 hour old and no other signals are firing, the error is **stale** — note it in the summary as historical, do not escalate.

### Is the failing import actually unavailable, or is the running process stale?

When the log shows `ModuleNotFoundError: No module named 'X'` (e.g. `hindsight_client`, `httpx`, `anthropic`):

```bash
# 1. Is the package installed at all?
ls ~/.hermes/hermes-agent/venv/lib/python3.11/site-packages/X/ 2>/dev/null \
  || ls ~/.hermes/hermes-agent/venv/lib/python3.11/site-packages/X*/  2>/dev/null

# 2. Can the gateway's venv import it RIGHT NOW?
~/.hermes/hermes-agent/venv/bin/python -c "import X; print('OK:', X.__file__)"

# 3. When was the gateway process started?
ps -o lstart= -p $(pgrep -f 'hermes_cli.main gateway')
```

If (1) and (2) pass, the error is **historical** — the gateway is healthy; the failure was either transient (e.g. brief pip install race) or from a process that has since been replaced.

### Are these errors concentrated in one window or spread across the day?

```bash
# Per-hour count of a pattern (useful to spot install/restart windows)
grep "PATTERN" ~/.hermes/logs/errors.log \
  | awk '{print $1, substr($2,1,13)}' | sort | uniq -c | sort -rn | head -10
```

A burst of errors clustered around a hermes-agent or pip install timestamp (check venv `.dist-info` mtimes) is almost always the install race — it self-resolves within minutes. Don't flag the underlying module as missing.

### Service health, in one line per service

```bash
for url in http://127.0.0.1:8888/health http://127.0.0.1:9999/health; do
  echo -n "$url -> "; curl -s --max-time 3 "$url" 2>&1 | head -c 200; echo
done
```

If `/health` returns `{"status":"healthy","database":"connected"}` and the related import works in the venv, the service is fine regardless of what the error log says.

## References

- `references/stale-error-verification.md` — full diagnostic recipe and a worked example (Hindsight `ModuleNotFoundError`) showing how to detect and reclassify stale errors that the 24h log window flags as current.
