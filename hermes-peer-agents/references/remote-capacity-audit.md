# Remote capacity audit (migration feasibility)

For "can I move this remote service onto the local machine?" questions: run a read-only audit on the peer, structured as numbered sections (host specs/load, per-service RSS + cgroup memory, Postgres size/top tables/settings/connections, Redis/ES sizing, instance scale + queue health, network counters since boot, other services on the host). Deliver it as a single self-contained prompt file via `hermes peer run` (see SKILL.md). Reusable template lives in `templates/capacity-audit-prompt.txt`.

Analysis rules for the report:

- **App + its database must colocate.** Never propose keeping managed Postgres remote while running the app locally — per-request sequential SQL queries multiply WAN round-trip latency into sluggish pages and backed-up job queues. Same reasoning for Redis/job stores.
- **Judge RAM fit from the sum of per-unit cgroup memory** (systemctl show MemoryCurrent), which catches daemons hidepid hides from ps. Compare against the local machine's currently FREE memory, not total.
- **Read steal time / PSI on shared-tenant VPSes** (vmstat `st`, /proc/pressure/*). Visible steal means local bare metal is an upgrade, not just lateral.
- **Check buffer cache hit ratio** (blks_hit/blks_read in pg_stat_database) and `shared_buffers` on managed DBs — small managed plans are commonly undersized and explain "slow" better than the app does.
- **Estimate status/row counts from pg_class reltuples**; exact COUNT(*) on multi-GB tables times out on managed DBs (120s limit) and adds load.
- **Search indices are usually rebuildable** from the DB via the app's CLI (Mastodon: `tootctl search deploy`) — don't price in migrating the search host, just reindex after cutover.
- **Flag a `read_me`-style single-doc index on any reachable Elasticsearch** as likely bot-scan residue; port 9200 should be firewalled. Also note non-Mastodon indices on a shared ES node.
- **Network: /proc/net_dev counters are since-boot only** — divide by `uptime -s` for a sustained average, state the caveat, and check the user's ISP data cap against TX before recommending a residential move. Relays/federation bridges dominate fediverse traffic; dropping them is the bandwidth lever.
- **Pre-migration cleanup targets:** oversize non-essential tables (tombstones, preview cards, orphaned media) — purging before the dump shrinks the transfer materially. Name the app's own cleanup tools (Mastodon: `tootctl preview_cards remove`, `tootctl media remove`).
- **Ingress story beats compute fit:** a service that accepts federation/webhooks 24/7 needs a tunnel (cloudflared) or cheap front VPS so the residential IP stays hidden and outages return retryable 502/503s, not connection refused. Check what else lives on the source host (mail stacks, cron, identity services) — SMTP from the app's env pointing at localhost means the mail dependency must be re-pointed, not migrated.
