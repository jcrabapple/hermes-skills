---
name: hermes-backup-pipeline
description: "Nightly backup pipeline using hermes backup -q (quick state snapshot) + manual skills/ copy + git push to GitHub. Covers size filtering for GitHub's 100MB limit, disk quota avoidance, integrity verification, and failure notification."
triggers: "backup script, nightly backup, hermes backup, backup pipeline, git push backup, backup size too large, disk quota exceeded, script timeout"
---

# Hermes Backup Pipeline

Nightly backup script that uses `hermes backup -q` (quick state snapshot), copies skills/ manually, verifies archive integrity, and pushes to a private GitHub repo. Cron delivery is via Telegram (success/failure notifications), not email.

## Script Location

`~/.hermes/scripts/nightly_backup.py` — runs via cron at 4:30am ET.

## Architecture

```
hermes backup -q (quick state snapshot) → snapshot dir (~2.1 GB, includes state.db)
                completed in <5 seconds
                                    ↓
                    staged to staging dir (state.db filtered out)
                                    ↓
                    manual copy of skills/ (~60 MB, excl .curator_backups)
                                    ↓
                    tar.gz repackaging (excludes .curator_backups)
                                    ↓
                    SHA256 checksum + archive test-read
                                    ↓
                    git commit + push to GitHub (no LFS, <100 MB)
                                    ↓
                    7-day .tar.gz retention + stale .zip cleanup
                                    ↓
                    Telegram delivery (cron job, deliver=telegram)
```

## Key Design Decisions

### Quick State Snapshot (not full zip)

The script now uses `hermes backup -q` (quick state snapshot) instead of the full `hermes backup -o <zip>`.

**Why:** The full `hermes backup` zipped all ~7.1 GB of `~/.hermes/` (sessions=2.4 GB, state.db=2.1 GB, backups=2.3 GB, skills=93 MB) just to throw most of it away during extraction. This took 15+ minutes and hit the 900s timeout as data grew. The quick snapshot completes in <5 seconds.

**How:**
1. `hermes backup -q --label nightly` creates a state snapshot directory containing critical state files (config.yaml, .env, auth.json, state.db, cron/, gateway state, channel directory, pairing info)
2. Script parses the snapshot ID from stdout: `"State snapshot created: 20260526-114039"`
3. Files are copied from the snapshot directory to staging, filtering out state.db (2.1 GB, rebuildable)
4. `skills/` (~154 MB as of Aug 2026, mostly `.curator_backups/` snapshots) is manually copied into staging since `--quick` doesn't include it. **`.curator_backups/` is excluded** (4 weekly snapshots of the entire skills dir at ~24 MB each) — these are internal curator checkpoints, not recovery-critical. Excluding them dropped the archive from 146 MB to 30 MB.

### Selective Extraction

The quick snapshot includes `state.db` (~2.1 GB) but `_should_extract()` filters it out BEFORE writing to staging — only skills (without curator_backups) + ~100 KB (configs/auth/cron/mnemosyne) ends up in staging.

### Filtered Out (and Why)

| Item | Size | Why Exclude |
|------|------|-------------|
| `state.db` | ~2.1 GB | Session history, rebuildable |
| `sessions/` | ~2.4 GB | Rebuildable conversation history |
| `backups/` | ~2.3 GB | Already in git — recursive bloat |
| `checkpoints/` | ~33 MB | Temporary snapshots |
| `browser_screenshots/`, `audio_cache/`, `logs/` | ~8 MB | Caches, not recovery-critical |
| `skills/.curator_backups/` | ~96 MB | Internal curator checkpoints, not needed for restore |

### Included (Critical for Recovery)

- `config.yaml`, `.env`, `auth.json` — credentials and configuration
- `skills/` (without `.curator_backups/`) — all installed skills (~60 MB after exclusions)
- `cron/` — job definitions (~52 KB)
- `mnemosyne/` — memory DB (`data/mnemosyne.db` ~20 MB, backed up via SQLite online backup API so it's consistent with the live WAL) + `config.yaml`. `mnemosyne/models/` (657 MB embedding weights) is excluded — re-downloadable. Added 2026-07-24 (Step 3b in nightly_backup.py).
- Gateway state, channel directory, pairing info

### Final Size

~30 MB (as of Aug 2026, after `.curator_backups/` exclusion). Well under GitHub's 100 MB blob limit — no LFS needed.

### Integrity Verification

After tar.gz creation, `verify_backup()` runs:
- SHA256 checksum (first 12 chars logged)
- Test-reads all archive members via `tarfile.open()` (no extraction)
- If verification fails, exits with code 1 before git push

### Push (no LFS)

```python
# Single push attempt — archives are <100 MB, no LFS
push_result = git("push", "--set-upstream", "origin", "main", timeout=120)
# Fallbacks for edge cases (already-tracked, diverged history)
fallback = git("push", timeout=120)
force = git("push", "--force", "--set-upstream", "origin", "main", timeout=120)
```

## Common Pitfalls

### 0. `hermes backup -q` Hits the Subprocess Timeout

**Symptom:** `subprocess.TimeoutExpired: Command '['hermes', 'backup', '-q', '--label', 'nightly']' timed out after 300 seconds`, with a `.partial` snapshot dir left in `~/.hermes/state-snapshots/` holding a partially copied `state.db`.

**Cause:** `-q` still copies `state.db` (~1 GB) through the SQLite online-backup API. Idle box: seconds. When the 04:30 ET slot collides with the dmv-community `podman exec dmv-db pg_dump` and an `rpm-ostree` operation (load average ~28), the copy stretches past 5 minutes even though it is ~95% done at the timeout.

**Fix (applied 2026-10-28):** the subprocess timeout is **900s**, not 300s. Under that load the run takes ~10 minutes end to end (snapshot ~9 min, tar+push ~1 min). Do not shrink it back.

**Recovery after a timeout:** delete the stale `.partial` dir (`rm -rf ~/.hermes/state-snapshots/.<id>.partial`), re-run `~/.hermes/scripts/nightly_backup.py` by hand, then verify the push landed (`git -C ~/.hermes/backups ls-remote origin refs/heads/main` == local `rev-parse HEAD`, plus `gh api repos/jcrabapple/hermes-backups/contents/hermes-backup-<date>.tar.gz --jq .size`).

### 1. Disk Quota on tmpfs / composefs

The script uses `TMPDIR = ~/.hermes/backups/.tmp/` (home partition, not /tmp). Ensure `.tmp/` is in the backups repo's `.gitignore` if it's checked in.

### 2. Snapshot ID Parsing Failure

**Symptom:** `ERROR: could not parse snapshot ID from output`

**Fix:** Check `hermes backup -q --label nightly` output format. The parser expects `"State snapshot created: <ID>"` on its own line. If the output format changes, update the regex in `create_backup()`.

### 3. Archive Size Ballooning (`.curator_backups/`)

**Symptom:** Backup archive grows from ~30 MB to ~150 MB.

**Cause:** `skills/.curator_backups/` accumulates weekly curator snapshots of the entire skills directory (~24 MB each, 4+ kept). These are internal curator checkpoints, not recovery-critical.

**Fix (already applied):** Both `_should_extract()` and `tar_filter()` in `nightly_backup.py` have `.curator_backups` in their `skip_dirs` lists. If the archive grows again, check `tar -tzvf | sort -rn | head` to find the culprit and add it to `skip_dirs`.

### 4. GitHub LFS Budget Exceeded (Resolved Aug 2026)

**Background:** The backup repo used Git LFS for tar.gz archives (enabled 2026-05-31). At ~150 MB per nightly backup, the GitHub Free LFS budget (1 GB storage + 1 GB/month bandwidth) was exceeded within ~7 days, silently blocking pushes for weeks.

**Resolution (2026-08-31):**
- Excluded `.curator_backups/` from the archive, dropping it from 146 MB to **30 MB** (under GitHub's 100 MB blob limit for non-LFS files)
- Removed `.gitattributes` LFS tracking for `*.tar.gz`
- Disabled the git LFS pre-push hook
- Pruned the 6.6 GB local LFS object cache (`git lfs prune --force`)
- Reset past the broken LFS-tainted commit and force-pushed a clean commit

**Going forward:** Archives are <100 MB, tracked as regular git blobs. No LFS needed.

### 4. Git Push Hangs on HTTPS Credentials

**Symptom:** `git push origin main` hangs indefinitely (60+ seconds, eventually times out) with no error output.

**Cause:** The credential helper (e.g., `gh auth git-credential`) isn't available or didn't fire, and git is silently waiting for interactive input that never comes in a non-interactive context.

**Fix:** Temporarily embed a gh token in the remote URL, push, then revert:
```bash
git remote set-url origin "https://USER:$(gh auth token)@github.com/USER/REPO.git"
git push origin main
git remote set-url origin "https://github.com/USER/REPO.git"  # revert to clean URL
```

This works because `gh auth token` outputs a valid GitHub PAT with repo scope. Always revert the URL afterward so the token isn't left in git config.

### 5. Git History Reinit (if poisoned)

If git history needs a reset (e.g., restoring from scratch):
```bash
cd ~/.hermes/backups
REMOTE_URL=$(git remote get-url origin)
rm -rf .git
git init && git branch -m main
git remote add origin "$REMOTE_URL"
git add -A && git commit -m "Fresh start"
git push --force --set-upstream origin main
```

### 6. State Snapshot Retention

Each `hermes backup -q` creates a multi-gigabyte directory in `~/.hermes/state-snapshots/`. The backup script now retains the newest three snapshots and deletes older ones immediately after creating a verified new snapshot. This prevents the directory from growing by roughly 4-5 GB per night.

The Git retention step must use `git add -A`, not `git add <new-archive>`, so deletions of expired backup archives are committed instead of leaving a permanently dirty worktree.

## Testing Checklist

After modifying the backup script:

1. Run manually: `cd ~/.hermes/scripts && python3 nightly_backup.py`
2. Check final size: `ls -lh ~/.hermes/backups/hermes-backup-*.tar.gz | tail -1`
3. Verify push succeeded (look for "Backup complete.")
4. Confirm on GitHub: `gh repo view jcrabapple/hermes-backups --json latestRelease`
5. Clean up test snapshots: `rm -rf ~/.hermes/state-snapshots/2026*nightly-test*`

## Restoration

```bash
# Extract backup
tar -xzf hermes-backup-YYYY-MM-DD.tar.gz -C /tmp/hermes-restore

# Restore config and skills
cp /tmp/hermes-restore/config.yaml ~/.hermes/
cp -r /tmp/hermes-restore/skills/* ~/.hermes/skills/

# Restore Mnemosyne memory (stop Hermes first so the WAL isn't live)
cp -r /tmp/hermes-restore/mnemosyne ~/.hermes/
# Embedding models re-download automatically on first recall (~657 MB)
```
