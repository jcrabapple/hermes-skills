# Infisical CLI install — quirks & transcripts

This file captures the specific gotchas that bite during CLI install. The SKILL.md covers the happy path; this is what to do when the happy path doesn't work.

## The two-repo split

Infisical ships two GitHub repositories that are confusingly named:

| Repo | What it is | Versioning | Latest (July 2026) |
|---|---|---|---|
| `Infisical/infisical` | The platform (Node.js + Go server, the web UI, the Docker Compose stack) | `v0.162.x` | `v0.162.2` |
| `Infisical/cli` | The CLI binary (`infisical` command) | `v0.43.x` | `v0.43.104` |

The version numbers do NOT match. `infisical --version` returns `0.43.104`; the platform is on `0.162.2`. This is normal — different release cadences.

## Why the README install instructions 404

The main `Infisical/infisical` repo's README points users at:

```
https://github.com/Infisical/infisical/releases/latest/download/infisical_Linux_amd64.tar.gz
```

That URL **404s** because the main repo's releases have NO platform-specific binary assets. Releases only ship source tarballs/zipballs. The binary lives in `Infisical/cli`.

**Quick check before suggesting an install URL:**
```bash
gh api repos/Infisical/infisical/releases/latest --jq '.assets | length'
# Returns 0 — confirming no binary assets, do NOT use this repo for downloads
```

## Aurora / Fedora immutable: skip rpm-ostree for CLI binaries

For the CLI specifically, `rpm-ostree install infisical_*.rpm` is the wrong tool:
- Stages a deployment that requires a reboot to apply
- Adds a permanent layer to the ostree
- Overkill for a single Go binary

Use the portable tarball → `~/.local/bin/` instead:

```bash
CLI_TAG=$(curl -fsSL https://api.github.com/repos/Infisical/cli/releases/latest | jq -r .tag_name)
curl -fsSL -o /tmp/infisical.tar.gz \
  "https://github.com/Infisical/cli/releases/download/${CLI_TAG}/cli_${CLI_TAG#v}_linux_amd64.tar.gz"
tar -xzf /tmp/infisical.tar.gz -C /tmp/cli-fresh
install -m 0755 /tmp/cli-fresh/infisical ~/.local/bin/infisical
```

Verify `~/.local/bin` is on PATH first:
```bash
echo $PATH | tr ':' '\n' | grep -q "$HOME/.local/bin" || echo "NEED TO ADD TO PATH"
```

## Detecting a stale prior attempt

If `/tmp/infisical` exists with a recent mtime, a previous session likely started but didn't finish installing. Verify the binary matches the latest release before re-downloading:

```bash
/tmp/infisical --version
# If matches latest GitHub release, just install it:
install -m 0755 /tmp/infisical ~/.local/bin/infisical
```

This session's transcript showed a 116MB statically-linked binary at `/tmp/infisical` from a prior day that turned out to be exactly `v0.43.104`. Saved a re-download.

## Binary size reality check

The CLI is ~116MB statically linked (debug symbols included, not stripped). That's surprising for a CLI but expected — Go static binaries with embedded secret-detection rules and the various subcommands (agent, gateway, proxy, cert-manager, pam, kmip, relay) all compile in. Don't try to "optimize" the size; that's normal.

## Install verification matrix

```bash
which infisical                    # should print /home/<user>/.local/bin/infisical
infisical --version                # should print "infisical version 0.43.x"
infisical login --help             # should show login subcommand options
infisical workspace                # should error "not logged in" (NOT command not found)
```

If `infisical login` errors with "command not found" instead of an auth prompt, the binary isn't on PATH — re-check the install location.