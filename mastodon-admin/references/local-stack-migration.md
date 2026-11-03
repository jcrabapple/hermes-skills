# Migrating the your-instance.example Mastodon Instance to the Local Desktop Stack

Start app services (web, streaming, all sidekiq queues, scheduler) plus the backup
and maintenance timers only at cutover, not during staging — the timers would run
`tootctl` against an empty database.

## Verification script

`scripts/verify-security.sh` in `~dmv-community/scripts/` (not inside the
skill dir) asserts the live state in one run: all six systemd units active, the
airgapped containers cannot reach the internet or the host loopback, the egress-tier
containers can reach ES and the public internet but not the host/LAN/other podman
networks, and Redis rejects unauthenticated clients. Rerun it after any network or
firewall change and before flipping DNS.

## Security hardening (rootless Podman) — non-negotiable before exposing the app

Mastodon is an SSRF engine by design (federation + link-preview URL fetches, untrusted
media through ffmpeg/libvips). A default rootless Podman bridge is hostile to a host
that runs other services: pasta maps `host.containers.internal` (`169.254.1.2`) to the
host's `127.0.0.1`, so any unhardened container can reach Hermes Agent, Home Assistant,
and every other loopback service, plus the whole LAN. Verify with a curl from inside a
container — do not assume the network is closed.

Five layers, each verified independently (`scripts/verify-security.sh` in the staging
dir runs all of them; rerun it after any network change):

1. **Two-tier networks.** `dmv-internal` (`--internal`, no default gateway) hosts DB,
   Redis, ES, and streaming — nothing there needs egress. Only web/sidekiq/caddy attach
   the egress network too. Give `db`/`redis`/`es`/`streaming` services the egress
   network only if a real need appears later.
2. **Kernel nftables inside the rootless netns** (`dmv-firewall.service`, priority
   `filter - 10` ahead of netavark). Drop from DMV containers to: `169.254.0.0/16`,
   `192.168.0.0/16`, `10.0.0.0/8`, `172.16.0.0/12`, `100.64.0.0/10`, `127.0.0.0/8`;
   allow only DNS to the bridge gateway. Every `dmv-*.service` gets
   `Requires=dmv-firewall.service` so no container can start without it.
3. **Runtime hardening.** `--security-opt=no-new-privileges:true --cap-drop=ALL
   --no-hosts` on every container; `:Z` volume labels; add back only capabilities the
   entrypoint needs. **Pitfall:** caddy fails to start with `--cap-drop=ALL` and an
   "Operation not permitted" for its exec — it binds a low port via ambient caps and
   needs `--cap-add=NET_BIND_SERVICE` even though the published port is 8080.
   **Pitfall — `--no-hosts` must pair with a mounted hosts file.** Pasta maps
   `host.containers.internal` (`169.254.1.2`) to the host's loopback, so drop the
   injection, but the Mastodon image has no root `/etc/hosts` layer: Ruby's
   `Resolv::Hosts` opens it before every outbound lookup and `Errno::ENOENT`
   surfaces to users as `503 {"error": "Remote data could not be fetched"}` on
   any remote fetch. Mount a minimal read-only hosts file
   (`-v <staging>/config/hosts:/etc/hosts:ro,z` with only localhost entries) on
   every `dmv-*` container when using `--no-hosts`.
   **Pitfall — dual-network containers: egress network first.** List the
   egress-attached network BEFORE the internal one (`--network dmv-net --network
   dmv-internal`); the first network's resolver wins `/etc/resolv.conf`, and the
   internal-only resolver cannot answer public DNS, so federation and remote
   fetches time out while container-name lookups still work.
4. **Resource caps.** Hard `--memory/--cpus/--pids-limit` on all 11 containers so a
   federation spike or media bomb cannot starve Hermes or the desktop.
5. **Internal auth.** Redis `requirepass` (the VPS had none) with dangerous commands
   renamed to `""` (CONFIG/DEBUG/MODULE/REPLICAOF/SLAVEOF/FLUSHALL/FLUSHDB); PG
   scram-sha-256 with a fresh random password; no `NODE_TLS_REJECT_UNAUTHORIZED='0'`.
   Caddy maps `CF-Connecting-IP` into `X-Real-IP`/`X-Forwarded-For` with
   `TRUSTED_PROXY_IP` set so Rack::Attack logs real client IPs.

## Plan artifacts

Full migration plan and runbook live at `~dmv-community/` (local-only prep;
`CUTOVER_RUNBOOK.md` there is the authoritative step list). When Jason asks about the
migration, the local stack, or a cutover, read that runbook first — it is updated
in place, not here.

## Staging rules (do without touching production)

- Keep the local stack fully isolated from any other local Mastodon test instance:
  separate directory (`~dmv-community/`), separate Podman network, unique
  volume prefix (`dmv-*`), unique host port (`127.0.0.1:8300`), unique systemd unit
  prefix (`dmv-*`). Never reuse an existing test network, port, or volume names.
- Bake site-specific source patches into a custom image
  (`localhost/mastodon-dmv:<version>`) instead of mounting edits: the status-length
  validator override, the compose form container's maxChars, the chewy
  Elasticsearch-8 compatibility fix, and the production `config/sidekiq.yml` (queue
  weights + sidekiq-scheduler recurring jobs). Source the exact files verbatim from
  the live install (via the remote peer, not by hand) so behavior matches.
- Match the remote Postgres major version exactly (`pg_dump` of a newer server from an
  older client refuses); use a PG-17-alpine container for the dump client.
- Verify the local backing services by asking Postgres for its version/settings, Redis
  memory limits, and ES cluster health — not just pod status.

## Database cutover (scripts/cutover-restore.sh)

- The Vultr Managed DB blocks direct connections from non-trusted source IPs. The
  script probes TCP reachability first and falls back to an SSH tunnel through the
  VPS (`-L 127.0.0.1:16751:<host>:<port>`, with `--network=host` for the dump
  container). Adding the home IP to Vultr Trusted Sources avoids the tunnel.
- Use `pg_dump -Fd -j 4` (directory format) and `pg_restore -Fd -j 8` into a freshly
  created empty database, then run `ANALYZE` so planner statistics are hot on first
  boot.
- Capture the DB password via the VPS `.env.production` (scp'd, mode 600), never
  from chat history.

## Reverse proxy and tunneling

- Caddy routes `/api/v1/streaming*` to the streaming container with
  `flush_interval -1` (missing this breaks SSE); everything else to web.
- Create a dedicated Cloudflare tunnel (`cloudflared tunnel create dmv`, credentials
  JSON under `~/.cloudflared/`, ingress in `~/.cloudflared/dmv.yml`) before cutover
  and only flip DNS with `cloudflared tunnel route dns --overwrite-dns` at the end.
- Cloudflare **Bot Fight Mode must be OFF** on the zone — it challenges ActivityPub
  federation deliveries and silently breaks federation. Jason turns it off in the
  Cloudflare dashboard himself; confirm with him, don't assume.
- The Cloudflare zone ID for your-instance.example is in Infisical alongside
  `CLOUDFLARE_API_TOKEN` (DNS:Edit scope); use it for all programmatic DNS edits.

## Cutover execution (order matters)

1. **Purge before dumping:** run remote tootctl tombstone/media cleanup on the source DB
   first — the dump carries only live data, and the restore lands dramatically smaller
   (a 72 GB source restored to 24 GB fresh because tombstones and index bloat never
   cross the wire). Verify source connection count is 0 before dumping.
2. **Dump directly over SSL from source to local NVMe** (`pg_dump -Fd -j 4`, PG-17
   client) — minutes, not hours; restoring into an empty DB in parallel
   (`pg_restore -Fd -j 8` + `ANALYZE`) leaves planner statistics hot so first-query
   performance is immediate (a count query that timed out at 120s on the source
   completes in <60s with full ANALYZE running alongside).
3. Flip DNS last: `cloudflared tunnel route dns --overwrite-dns <tunnel> <domain>` for
   the root and www, then verify publicly — `/api/v2/instance` for version/config and
   `/api/v1/streaming/health` for SSE path. Confirm the admin token still authenticates
   (`verify_credentials` returns the owner account) so existing cron jobs keep working.
   Also smoke-test authenticated user endpoints (home timeline, notifications,
   trends) — an `--no-hosts`/resolver mistake only surfaces on remote-fetch
   endpoints, not on instance metadata.
4. Kick off the ES rebuild (`tootctl search deploy`) in a background systemd unit after
   cutover; expect a full rebuild to take about an hour while the instance is already live.
   Re-running it under the same `systemd-run --unit=` name after a failure requires
   `systemctl --user reset-failed <unit>` first — a failed transient unit keeps its
   fragment and the new run is refused.

   Run the full rebuild in a dedicated one-shot container, not with `podman exec dmv-web`.
   An exec'd Rails process shares Puma's 1536 MB memory cgroup and can kill the deploy
   and live web service together. Use the same image, env file, networks, and mounted
   hosts file as `dmv-web`, with a separate 2 GB limit:

   ```bash
   systemctl --user reset-failed dmv-es-deploy.service
   systemd-run --user --unit=dmv-es-deploy \
     /usr/bin/podman run --rm --name dmv-es-deployer \
     --network dmv-net --network dmv-internal --no-hosts \
     -v ~dmv-community/config/hosts:/etc/hosts:ro,z \
     --security-opt=no-new-privileges:true --cap-drop=ALL \
     --memory=2g --cpus=2 --pids-limit=256 \
     --env-file ~dmv-community/.env.production \
     -e RAILS_ENV=production localhost/mastodon-dmv:v4.7.2 \
     bin/tootctl search deploy
   ```

   A successful transient unit is garbage-collected. Verify `Indexed N records` in
   `journalctl --user -u dmv-es-deploy.service`, then require a green cluster and `30s`
   refresh intervals from `/_all/_settings?filter_path=**.refresh_interval`. An
   interrupted deploy can leave `public_statuses` at `-1`, which disables visible search
   refreshes even while cluster health remains green.

## Post-cutover decommission checklist

- Destroy the old remote search VPS immediately (nothing references it).
- On the old app VPS: disable the mastodon systemd units, and back up `/var/mail`
  (see mail section) before destroying.
- Soak 24–48h, then destroy the managed database cluster and the app VPS, and remove
  the peer (`hermes peer remove <name>`).

## Migration progress tracking

State worth persisting across sessions lives in Hermes memory (target='memory'),
not here — keep this file procedural only: the steps, commands, and pitfalls that
apply every run.

## DNS and mail

- Keep the old A record grey-clouded until cutover; move the zone to Cloudflare
  (nameservers away from the previous provider).
- **Back up `/var/mail/jcrabapple` off the VPS before decommissioning.**
- **Inbound mail via a Mailgun forwarding route, not the VPS mail stack.**
  Register the ROOT domain in Mailgun too (not just `mg.your-instance.example` — with only
  the subdomain, Mailgun's MX relays reject root-domain recipients with
  `550 5.7.1 Relaying denied`). Then create the route via the Mailgun API:
  `POST /v3/routes` with `match_recipient(".*@(mg\.)?dmv\.community")` →
  `forward("you@example.com")` + `stop()`. Point the root `MX` at
  `mxa.mailgun.org`/`mxb.mailgun.org` (prio 10), update root SPF to
  `v=spf1 include:mailgun.org ~all`, and add Mailgun's DKIM TXT record. Do these
  writes via the Mailgun and Cloudflare APIs with keys from Infisical — never by
  hand in a panel.
- **Before switching nameservers to Cloudflare, disable DNSSEC at the registrar.**
  The registry keeps publishing the previous provider's DS record until the
  registrar deletes it; a stale DS against Cloudflare's unsigned zone makes
  1.1.1.1/8.8.8.8 SERVFAIL the entire domain (total outage, not degradation).
  Verify the DS is gone with `dig @v0n0.nic.community. your-instance.example DS` before
  touching Cloudflare's nameserver config, and re-enable DNSSEC on Cloudflare only
  after the zone is live.
- **Check CAA records on imported zones.** Zones imported from an old host may
  carry a restrictive CAA (e.g. allowing only sectigo.com) that blocks Cloudflare
  Universal SSL certificate issuance. Replace or extend the CAA to allow
  `letsencrypt.org` and `pki.goog`.

## Secrets and access

- The remote agent cannot write `~/.ssh/authorized_keys` (its own guardrail) — Jason
  must add the desktop's public key to the VPS manually; then scp the stripped
  `.env.production` and merge it with `scripts/merge-secrets.sh`, keeping local
  DB/Redis/ES host settings.
- Rotate the DB password at cutover if it was ever exposed in chat.

## Verification before flipping DNS

```bash
curl -s -H "Host: your-instance.example" http://127.0.0.1:8300/api/v1/instance | jq .version,.max_toot_chars
```

Start app services (web, streaming, all sidekiq queues, scheduler) plus the backup
and maintenance timers only at cutover, not during staging — the timers would run
`tootctl` against an empty database.
