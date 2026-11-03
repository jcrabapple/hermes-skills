# Cloudflared Fleet Upgrade (binary swap + connector restart + verification)

Use when a Cloudflare advisory says the account runs vulnerable cloudflared
connectors. On this host every tunnel unit shares ONE binary
(`/usr/local/bin/cloudflared`), so one upgrade covers the whole fleet — but
every unit must still be restarted to pick it up. Verified on aurora with 21
user units.

## 1. Inventory

```bash
cloudflared --version
systemctl --user list-units 'cloudflared*' --no-pager
systemctl list-units 'cloudflared*' --all --no-pager
```

- The tunnel fleet is systemd **user** units (`cloudflared-<svc>.service`),
  one per tunnel. Derive the restart list from `list-units`, never a
  hardcoded array, so tunnels added since the last upgrade are included.
- There is no system-level tunnel connector; a not-found system
  `cloudflared.service` is stale residue — ignore it.
- Do NOT trust `/etc/systemd/system/cloudflared-update.{service,timer}` to
  keep the binary current: the timer is disabled and its ExecStart points at
  a linuxbrew Cellar path, not the live binary. Upgrades are manual.
- Check whether other hosts run cloudflared (`ssh <host> command -v
  cloudflared`) — but the authoritative answer for the ACCOUNT is step 5.

## 2. Swap the binary

```bash
tag=$(gh api repos/cloudflare/cloudflared/releases/latest --jq .tag_name)
curl -fL --retry 3 "https://github.com/cloudflare/cloudflared/releases/download/$tag/cloudflared-linux-amd64" -o "$TMPDIR/cloudflared"
chmod 0755 "$TMPDIR/cloudflared"
"$TMPDIR/cloudflared" --version        # verify the download before installing
sudo install -m 0755 "$TMPDIR/cloudflared" /usr/local/bin/cloudflared.new
sudo mv /usr/local/bin/cloudflared.new /usr/local/bin/cloudflared   # atomic swap
/usr/local/bin/cloudflared --version
```

## 3. Restart every tunnel unit

A running connector keeps the old binary until its unit restarts;
`daemon-reload` is not enough.

```bash
for unit in $(systemctl --user list-units 'cloudflared-*' --no-legend | awk '{print $1}'); do
  systemctl --user restart "$unit" && printf '%-48s %s\n' "$unit" "$(systemctl --user is-active "$unit")"
done
```

Long-lived client sessions (WebSocket, SSE, long-poll) drop at restart.
Expect aborted in-flight requests in the new logs (long-poll `/json` pulls,
inbox POSTs) and app-side reconnects — that is the restart, not a new fault.

## 4. Verify connectors re-registered

Per unit, require: `is-active` = active, ≥1 `Registered tunnel connection`
in the journal since the restart, and a version line showing the new version.

```python
registered = len(re.findall(r'Registered tunnel connection', log))
versions = re.findall(r'(?:cloudflared version|Version)\s*([0-9][0-9.]*)', log, re.I)
```

Do NOT fail the check on transient ERR lines logged at the restart moment
from the OLD process: `no more connections active and exiting`,
`icmp router terminated: context canceled`, `control stream encountered a
failure while serving`. They are the previous process shutting down.

## 5. Verify at ACCOUNT level (the check the advisory cares about)

Local units only prove this host. Tunnels can have connectors on other
machines/containers, or zero connectors. Use the Cloudflare API with the
cert.pem token (see `references/cloudflare-api-tunnel-config.md` for
extraction):

```
GET /accounts/{account_id}/cfd_tunnel?is_deleted=false
```

For each tunnel, assert every `connections[].client_version` ≥ the fixed
version. This is the authoritative "zero vulnerable connections remain"
statement. Tunnels with 0 connections (unused/test tunnels) have nothing to
upgrade. A narrowly-scoped CLOUDFLARE_API_TOKEN may list zero accounts —
fall back to the cert.pem token, don't conclude the account is empty.

## 6. Public hostname sweep

```python
hosts = set(re.findall(r'-\s*hostname:\s*(\S+)', yml_text) for yml in ~/.cloudflared/*.yml)
# probe https://{host}/ in parallel (ThreadPoolExecutor, curl -m 20)
```

Healthy = any non-tunnel-error code (200/301/302/303/401/403/404).
Failures = 000/502/503/530 (see SKILL.md Pitfalls for 530/502 meaning).
