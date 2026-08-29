---
name: vps-provisioning
description: Use when provisioning or hardening a new Linux VPS.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [vps, debian, ssh, hardening, docker, provisioning]
    related_skills: [infisical-secrets, porkbun-domain-api]
triggers:
  - provision a new VPS
  - set up a server
  - harden ssh
  - new linux box
  - vps
---

# VPS Provisioning

Stand up a fresh Linux VPS from root-password access to a hardened, key-only box running the base runtime stack. Battle-tested 2026-08-22 on the user's Debian 13 box (107.150.1.236).

## When to Use

- the user hands over a new VPS (IP + root password) and expects it provisioned.
- Any task that needs SSH key bootstrap, firewall, or base Docker install on a remote server.
- Not for: local-machine services (see `expose-local-service`), Podman on the Aurora desktop (see `podman-helper`).

## Credentials

- If the root password arrives in chat, it is compromised-by-context: disabling password auth later in this flow makes it moot, but also store it first in Infisical (`<PROJECT>_VPS_IP/USER/PASSWORD` pattern, dev env) so it is not only in chat logs.
- Local prerequisites: `sshpass` (password bootstrap), an existing `~/.ssh/id_ed25519` keypair.

## Flow

1. **Recon** before touching anything:
   `sshpass -e ssh -o StrictHostKeyChecking=accept-new root@IP "cat /etc/os-release | head -3; free -h | head -2; df -h / | tail -1; nproc; systemctl is-system-running"`
   (`ssh-keyscan -T 10 IP >> ~/.ssh/known_hosts` first if you want the host key pinned.) Note the OS version — Debian 13 (trixie) vs bookworm changes the Docker-compose step below.

2. **Install your SSH key FIRST** (before any hardening):
   `KEY=$(cat ~/.ssh/id_ed25519.pub); sshpass -e ssh root@IP "mkdir -p ~/.ssh && chmod 700 ~/.ssh && grep -qF '$KEY' ~/.ssh/authorized_keys 2>/dev/null || echo '$KEY' >> ~/.ssh/authorized_keys; chmod 600 ~/.ssh/authorized_keys"`
   Then verify key auth works BEFORE disabling anything: `ssh -o BatchMode=yes root@IP "echo key-auth-ok"`.

3. **Fix the timezone.** Providers ship arbitrary TZs (this box came as Asia/Kolkata). Digest/scheduler logic depends on local time, so set it explicitly:
   `timedatectl set-timezone America/New_York`

4. **Update + upgrade** with noninteractive frontend, then **install the base set in ONE apt call**: `ufw fail2ban unattended-upgrades docker.io`. See pitfall 1 before trusting the result.

5. **Docker Compose plugin — Debian 13 (trixie) has NO `docker-compose-plugin` package** (bookworm had it; trixie dropped it; only old standalone v1 `docker-compose` remains). Install the plugin binary from GitHub:
   `mkdir -p /usr/local/lib/docker/cli-plugins && curl -fsSL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose && chmod +x ...`
   Verify: `docker --version && docker compose version`.

6. **Firewall** (allow SSH BEFORE enabling — a deny-default with no allow = instant lockout):
   `ufw default deny incoming && ufw default allow outgoing && ufw allow 22/tcp && ufw allow 80/tcp && ufw allow 443/tcp && ufw --force enable && ufw status verbose`

7. **Harden sshd** only after step 2 verified key auth:
   `sed -i -E 's/^#?PasswordAuthentication .*/PasswordAuthentication no/' /etc/ssh/sshd_config` (same for `KbdInteractiveAuthentication`), then `systemctl reload ssh` (reload, not restart — existing sessions survive).

8. **Verify the hardening actually took**: key auth still works (`ssh -o BatchMode=yes ... "echo key-ok"`), and password auth now fails (`sshpass -e ssh -o PreferredAuthentications=password -o PubkeyAuthentication=no root@IP` → `Permission denied (publickey)`).

9. **Defer unused services.** Do NOT install Postgres/Caddy/DNS/backups while the app that needs them doesn't exist yet — an idle service is a version to babysit and RAM burned for nothing. Record what's deferred in the plan so the deploy step picks it up.

## Pitfalls

- **apt aborts the ENTIRE transaction if ANY listed package doesn't exist** — `apt-get install good-pkg missing-pkg` installs NOTHING. After install, verify with `systemctl enable --now docker` (fails loudly if docker.io never installed) and check `apt_exit=$?` explicitly. Do not echo a marker after a `| tail` pipeline: the pipe makes the exit code tail's, so `cmd | tail && echo DONE` prints DONE even when cmd failed (bit us exactly this way).
- **Debian 13 compose**: `apt install docker-compose` gives the dead v1 python standalone, not the `docker compose` plugin. Use the GitHub binary (step 5).
- **Lockout ordering is sacred**: key install → key-auth verify → THEN disable passwords. Any other order risks a box you can't get back into.
- **Fresh boxes are months behind on updates**; the first `apt-get upgrade` can be large. Run it with a generous timeout, quiet output, and `DEBIAN_FRONTEND=noninteractive`.
- `systemctl reload ssh` — NOT `restart sshd`. Reload re-reads config for new connections and keeps your control session alive; restart also works but is needlessly risky mid-change.

## Verification checklist

- [ ] `ssh -o BatchMode=yes root@IP` succeeds without password
- [ ] password login returns `Permission denied (publickey)`
- [ ] `ufw status verbose` shows active, deny incoming, 22/80/443 allowed
- [ ] `docker --version` + `docker compose version` both respond
- [ ] `timedatectl` shows America/New_York
- [ ] `systemctl is-enabled fail2ban unattended-upgrades` → enabled
