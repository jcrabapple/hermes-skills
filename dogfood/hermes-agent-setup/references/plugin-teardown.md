# Plugin Teardown Procedure

When removing a Hermes plugin completely (config, data, cron, scripts, state),
the plugin manager alone is not enough. A clean teardown touches several places
— missing one leaves orphan config that breaks later setups or causes silent
failures.

## Order of operations (IMPORTANT: remove cron FIRST)

1. **List cron jobs first** — `hermes cron list | grep -i <plugin-name>`. Note
   every job that fires the plugin's sync script. Remove them BEFORE deleting
   the script, otherwise a sync cron may fire mid-cleanup and re-create state
   or log repeated failures.
   ```bash
   hermes cron remove <job_id>
   ```
2. **Stop the plugin** if it's a long-running process (e.g., a daemon plugin):
   ```bash
   systemctl --user stop <plugin>.service
   ```
3. **Remove the plugin**:
   - Preferred: `hermes plugins remove <name>` (works only if plugin metadata
     is intact).
   - Fallback (if `hermes plugins remove` fails or plugin was already
     partially removed): `rm -rf ~/.hermes/plugins/<name>`.
4. **Edit `~/.hermes/config.yaml`** to remove:
   - Entry from `plugins.enabled` list (e.g., `- health-data`).
   - Any `skills.external_dirs` entry pointing into the plugin's bundled
     skills dir (e.g.,
     `- ~/.hermes/plugins/<name>/skills`).
   - **Stale entries from prior teardowns** — common gotcha. Plugin dirs get
     deleted but the `plugins.enabled` line stays. The CLI happily loads them
     on startup and fails silently. Always `grep -r "<name>" ~/.hermes/config.yaml`
     after teardown.
5. **Delete plugin-managed state** (check `ls ~/.hermes/<plugin>*` and remove):
   - Database: `~/.hermes/<plugin>.db`
   - Token files: `~/.hermes/<plugin>_token.json`,
     `~/.hermes/<plugin>_oauth_state.json`
   - Backup files: `~/.hermes/config.yaml.bak-<plugin>-*` (leftover from
     prior bad removals — don't ignore these)
6. **Delete plugin scripts**:
   - `~/.hermes/scripts/<plugin>_*.py`
   - Compiled bytecode: `~/.hermes/scripts/__pycache__/<plugin>_*.pyc`
7. **Remove the installer/setup skill** if separate from the plugin:
   - `~/.hermes/skills/<plugin>-setup/SKILL.md` and its `references/`.
8. **Verify**:
   - `hermes config check` — no orphan keys.
   - `hermes plugins list` — plugin gone.
   - `hermes <plugin> --help` — should fail with "unknown command".
   - `ls ~/.hermes/plugins/ ~/.hermes/skills/ | grep -i <plugin>` — empty.
   - `grep -E "<plugin>" ~/.hermes/config.yaml` — no matches.
   - `hermes cron list | grep -i <plugin>` — empty.

## Why this matters

A half-removed plugin causes:
- `hermes <plugin>` commands still recognized but failing (CLI subparser
  registered but plugin code missing).
- Cron jobs that reference deleted scripts, logging failures on every fire.
- Plugin loaders attempting to import deleted modules at startup.
- `skills.external_dirs` pointing to deleted dirs, blocking skill loader from
  scanning.
- Stale OAuth state files that lock a refresh token to a deleted client
  (causes `401: deleted_client` on next refresh).

## Config-file write guardrail (cross-cutting pitfall)

`write_file` and `patch` both refuse to edit `~/.hermes/config.yaml` with:

```
Refusing to write to Hermes config file: <path>
Agent cannot modify security-sensitive configuration.
```

This guard fires for any in-session edit attempt. The sanctioned paths are:

| Mutation type | Command |
|---|---|
| Scalar value | `hermes config set <key> <value>` |
| List / dict / multi-line | `hermes config edit` (opens `$EDITOR`) |
| Last resort | `cp ~/.hermes/config.yaml{,.bak} && sed -i ... ~/.hermes/config.yaml` |

The `sed` fallback needs explicit user direction — back up first, then diff
after to confirm only intended lines changed.

## Hermes CLI JSON parsing pitfall (cross-cutting)

Many `hermes *` subcommands emit Python `UserWarning`/`DeprecationWarning`/
`FutureWarning` lines to stderr that, when captured with `2>&1`, pollute the
stdout stream and break downstream `json.load(sys.stdin)` parsing.

Symptoms:

```
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```

even though the CLI itself returned exit code 0 and valid JSON further down
the stream.

Fixes:

- `hermes <cmd> 2>/dev/null | python3 -c ...` — simplest, drops warnings.
- `hermes <cmd> 2>&1 | grep -vE 'UserWarning|FutureWarning|DeprecationWarning|warn(' | python3 -c ...`
  — preserves stderr-merged stream but strips noise.
- Save to a file first, then read with `read_file` and parse the JSON body.

## Worked example: Hermes Health Apollo (June 25, 2026)

Plugin: `health-data` (Hermes Health Apollo, v0.1.0)

| Artifact | Path |
|---|---|
| Plugin dir | `~/.hermes/plugins/health-data/` |
| Installer skill | `~/.hermes/skills/hermes-health-apollo/` |
| Bundled skills | `health-coach`, `health-visuals` (under plugin's `skills/`) |
| Cron job | `health-data-sync` (id `f9a85d962360`, script `health_sync.py`) |
| DB | `~/.hermes/health.db` |
| OAuth state | `~/.hermes/google_health_oauth_state.json` |
| Stale config backup | `~/.hermes/config.yaml.bak-google-health-local-sync-20260529-075142` |
| Stale config entry | `google-health-local-sync` (plugin dir already gone) |

Config lines removed from `~/.hermes/config.yaml`:

```yaml
external_dirs:
  - ~/.hermes/plugins/health-data/skills   # full block removed
plugins:
  enabled:
  - google-health-local-sync                             # stale entry
  - health-data                                          # active plugin
```

End state: 34 cron jobs → 33, plugin list clean, `hermes health` command
gone, `hermes config check` clean, OAuth client left in user's Google Cloud
Console (manual deletion there, not a Hermes-side concern).