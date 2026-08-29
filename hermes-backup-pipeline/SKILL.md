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
                    manual copy of skills/ (~93 MB) into staging
                                    ↓
                            tar.gz repackaging (with tar_filter)
                                    ↓
                            SHA256 checksum + archive test-read
                                    ↓
                            git commit + push to GitHub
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
4. `skills/` (~93 MB) is manually copied into staging since `--quick` doesn't include it

### Selective Extraction

The quick snapshot includes `state.db` (~2.1 GB) but `_should_extract()` filters it out BEFORE writing to staging — only ~93 MB (skills) + ~100 KB (configs/auth/cron) ends up in staging.

### Filtered Out (and Why)

| Item | Size | Why Exclude |
|------|------|-------------|
| `state.db` | ~2.1 GB | Session history, rebuildable |
| `sessions/` | ~2.4 GB | Rebuildable conversation history |
| `backups/` | ~2.3 GB | Already in git — recursive bloat |
| `checkpoints/` | ~33 MB | Temporary snapshots |
| `browser_screenshots/`, `audio_cache/`, `logs/` | ~8 MB | Caches, not recovery-critical |

### Included (Critical for Recovery)

- `config.yaml`, `.env`, `auth.json` — credentials and configuration
- `skills/` — all installed skills (~93 MB)
- `cron/` — job definitions (~52 KB)
- `mnemosyne/` — memory DB (`data/mnemosyne.db` ~3 MB, backed up via SQLite online backup API so it's consistent with the live WAL) + `config.yaml`. `mnemosyne/models/` (657 MB embedding weights) is excluded — re-downloadable. Added 2026-07-24 (Step 3b in nightly_backup.py).
- Gateway state, channel directory, pairing info

### Final Size

~104 MB (as of May 2026, skills/ grew to 117MB). No longer a concern — Git LFS handles archives of any size.

### Integrity Verification

After tar.gz creation, `verify_backup()` runs:
- SHA256 checksum (first 12 chars logged)
- Test-reads all archive members via `tarfile.open()` (no extraction)
- If verification fails, exits with code 1 before git push

### Push 3-Tier Fallback

```python
# Tier 1: Normal push (first run or already tracked)
push_result = git("push", "--set-upstream", "origin", "main", timeout=120)
# Tier 2: Plain push (already tracked, upstream set)
fallback = git("push", timeout=120)
# Tier 3: Force push (diverged history after repo reinit)
force = git("push", "--force", "--set-upstream", "origin", "main", timeout=120)
```

## Common Pitfalls

### 1. Disk Quota on tmpfs / composefs

The script uses `TMPDIR = ~/.hermes/backups/.tmp/` (home partition, not /tmp). Ensure `.tmp/` is in the backups repo's `.gitignore` if it's checked in.

### 2. Snapshot ID Parsing Failure

**Symptom:** `ERROR: could not parse snapshot ID from output`

**Fix:** Check `hermes backup -q --label nightly` output format. The parser expects `"State snapshot created: <ID>"` on its own line. If the output format changes, update the regex in `create_backup()`.

### 3. Git LFS (enabled 2026-05-31)

The repo uses **Git LFS** for `*.tar.gz` archives. This means archives of any size will push cleanly — no more 100MB GitHub limit issues.

- `.gitattributes` has `*.tar.gz filter=lfs diff=lfs merge=lfs -text`
- LFS objects are cached in `.git/lfs/` (expected to be large, e.g. 600+MB with 7 backups)
- The actual git object store stays tiny (~48KB)
- `git lfs install` was run in the repo — hooks are active for future commits

If LFS breaks or you need to reinit:
```bash
cd ~/.hermes/backups
git lfs install
git lfs track "*.tar.gz"
```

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

If git history gets bloated again (e.g., LFS tracking accidentally removed):
```bash
cd ~/.hermes/backups
REMOTE_URL=$(git remote get-url origin)
rm -rf .git
git init && git branch -m main
git remote add origin "$REMOTE_URL"
git lfs install
echo "*.tar.gz filter=lfs diff=lfs merge=lfs -text" > .gitattributes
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
