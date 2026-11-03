---
name: hermes-peer-agents
version: 1.1.0
author: jason
description: Use when tasking another Hermes agent via `hermes peer`.
metadata:
  hermes:
    tags: [hermes, peers, remote-agents, disk-cleanup, capacity-planning]
    related_skills: [hermes-agent]
  license: MIT
---

# Hermes peer agents

## When to use

Use whenever a task should be executed by another registered Hermes agent (peer) rather than locally: relaying a request to the Plex agent, collecting its findings, or verifying its claims before acting on them.

Registered peers (e.g. `plex`, Jason's Plex agent on a remote VPS) are full Hermes agents reachable via the `hermes peer` CLI. The key for each peer lives in `~/.hermes/.env` as `HERMES_PEER_<NAME>_KEY`.

## Registering a new peer

To register a remote Hermes agent (e.g. a VPS agent): have the REMOTE agent enable its `api_server` platform (`platforms.api_server.enabled: true`, `extra.host: 0.0.0.0`, a `port`) and set a strong `API_SERVER_KEY` in its `.env` (`openssl rand -hex 32`), open the port in its firewall, then locally: `hermes peer add <name> --url http://<ip>:<port> --key <key>` — the key is stored as `HERMES_PEER_<NAME>_KEY` automatically. Give the remote agent a self-contained onboarding prompt (it has no context); a bare-metal agent behind YunoHost etc. may not know its own deployment details, so keep the ask to enabling api_server only.

## Procedure

1. **Short, interactive tasks (< ~3 min):** `hermes peer dm <name> "..."` — blocks until the agent replies, prints the reply. Set the shell `timeout` above the expected work time; a 170–300s timeout on a real investigation dies mid-run with exit 124 and returns nothing.
2. **Long tasks (disk scans, multi-step work):** write the prompt to a file in the scratch dir, then launch and poll:
   ```bash
   hermes peer run <name> --idempotency-key <unique-key> < prompt.txt   # returns run_id + session_id
   hermes peer status <name> <run_id>   # 'completed' + final output, or still running
   ```
   Poll `status` in a bounded loop until it reports `completed` — use `hermes peer status <name> <run_id> --json` and parse the `status` field (the non-JSON output is fine for a human but harder to branch on). Give the polling shell command a generous timeout: a single status call can itself stall, and with a tight timeout that kills the whole foreground loop with exit 124 and no results. If a poll loop dies on timeout, just run one status call again — a stalled status call does not mean the run failed. Large audits (system-wide capacity/collection tasks) can run 20+ minutes; poll in several medium foreground calls rather than one giant one, or arm the loop with a raised timeout. If `hermes peer status` itself stalls, the api_server HTTP API works as a fallback: `curl -H "Authorization: Bearer $HERMES_PEER_<NAME>_KEY" http://<peer>/v1/runs/<run_id>` (and `/api/sessions` to see the run's session/token usage). Use a unique idempotency key per logical task so a retried launch reuses the same run instead of duplicating work.
3. **Relay, don't merge:** peer DMs go to the agent's own Bot Chat, not Jason's Discord channels. The agent does not share memory or conversation history with this session — include all needed context in every prompt, and say who is asking ("from Jason via his main Hermes agent").
   - **Approval gate mechanics:** a peer run can stall in `waiting_for_approval` on the agent's own security scanner / command-approval flow — even for read-only work. The CLI has no approve verb and `hermes peer` cannot clear it. `hermes peer status <name> <run_id> --json` shows the blocking payload: the exact command, the matching pattern (`pattern_key`, e.g. tirith `curl_pipe_shell` or a MEDIUM raw-IP-in-URL flag) and the scan description. Read it before telling Jason anything. Approval prompts for API-spawned runs do NOT appear in the agent's Discord channel, so "there's nothing awaiting there" is expected, not a contradiction. Options: (a) stop the run and relaunch with the flagged pattern avoided (cheap fix for scanner false-positives), or (b) hand the whole task to Jason for the agent's Discord session when the work is long or multi-phase — that session holds the work history and Jason can click its approvals. If a follow-up must reach the agent mid-block, give Jason a handoff message to paste in that channel: self-contained (the Discord thread has no Bot Chat context), under Discord's 2000-char limit, ending with "if you already have this task queued, treat this as the same one" so the agent doesn't run it twice.
   - **Pre-arm prompts against the scanner:** instruct the peer in the prompt itself to write downloads to a file then parse it in a separate command (never `curl … | python3`) and to keep raw IPs out of URLs in commands — the scanner blocks both and stalls the run. Also include an explicit "send no real notifications" clause.
   - **Never let a peer edit a live monitored service in place while testing.** A script that a timer runs every few minutes picks up half-tested edits between test cycles and sends real output (alerts, notifications) to Jason. Require the backup → dry-run/replay tests → install → trigger-once sequence in the prompt itself, and an explicit "send no real notifications" clause.
For "can I run this remote service locally?" feasibility questions, run a read-only capacity audit on the peer — prompt template in `templates/capacity-audit-prompt.txt`, analysis rules (DB colocation, cgroup memory, steal/PSI, cache hit ratio, bandwidth math, ingress/tunnel story) in `references/remote-capacity-audit.md`.
4. **Report back to Jason** with a summary table of findings, flag anything that needs HIS decision (retired services, personal files), and never run destructive commands on the peer without his explicit confirmation. On the Plex VPS, family members stream remotely from several states: never propose firewalling or closing inbound 32400 as containment — it cuts them off and an IP allowlist can't cover dynamic home IPs. Contain by killing processes and patching, with a short announced downtime window instead.

## Plex box facts (learned 2026-10-28)

- Fedora 42 Cloud, SELinux **enforcing**, firewalld (public zone: plex, ssh, 8642/tcp, ~18 drop rich rules). Ports 80/443 belong to Nginx Proxy Manager in Docker (docker-proxy wildcard bind): never touch it.
- Hosts `ntfy-relay.socket`/`.service` (0.0.0.0:18443 → ntfy.sh:443, allowlisted to Jason's home IP 204.111.161.219) for your-instance.example web push; SELinux booleans `systemd_socket_proxyd_bind_any`/`_connect_any` are on for it. Details and rollback: `~/dmv-community/TUNING-2026-10-28.md` §8.
- systemd units there: `DynamicUser=yes` implies NoNewPrivileges, which blocks SELinux domain transitions (the process stays `init_t` and gets name_connect denials). Typed ports (8443 http_port_t, 9443/10443 pki_*) need booleans or semanage; prefer an unreserved port.
- Phrase relay asks as recon-first with a stop condition ("if X is occupied, stop and report"). The peer honored it and caught the NPM conflict before changing anything. Still verify end-to-end from the home side yourself: its "relay is live" report preceded a proxyd that reset every connection.

## Verifying peer claims

A peer's self-report is a first draft, not ground truth. Before recommending deletion or action on its findings:

- Require read-only evidence, not inference: open handles (`lsof +D`, `fuser`), link counts, on-disk vs apparent size (`du --apparent-size` vs `du`), an observation window (`du` twice, 60s apart) for "is it still being written".
- Be suspicious of "orphaned" when mtimes are recent — recent writes mean something touched it. Verify the writer before believing the label.
- Make the peer re-verify its own earlier claim when new facts contradict it; it will correct itself when given concrete checks to run.
- Verify process provenance, not labels: a running process's exe path, `memfd:`/`(deleted)` backing, spoofed cmdline and sustained 99% CPU decide whether it is legitimate; the peer can mislabel malware as "Plex's transcoder pool" days before its true nature surfaces. When a peer's benign explanation rests only on the process name, ask for `/proc/<pid>/exe`, maps and cmdline.
- Cross-check the peer's final report against independent observable evidence when one exists (the public ntfy topic's message history, journal timestamps, file mtimes in the state dir) before signing off — a peer can report "dry-run only, no real notifications sent" while the live target shows messages it actually sent, or a dedup/digest rule that fired twice in 40 minutes. Numbers in the report (counts, "max once per X") are assertions, not facts; read the actual log/history and recompute.
- Gate any delete on a dry-run list plus Jason's confirmation. Full rules and the s3fs case study: `references/remote-disk-cleanup.md`.
