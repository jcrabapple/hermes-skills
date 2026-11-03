# Remote disk cleanup — evidence rules and the s3fs mirror case

Rules for reclaiming space on a remote agent's machine. Every delete needs: verified path classification, open-handle check, and Jason's confirmation.

## Classification checklist (before calling anything orphaned)

1. **Who created it:** grep configs (fstab, systemd units incl. `\x2d` escaped names, cron, crontabs, docker inspect mounts, app Preferences.xml). "Not referenced anywhere" is only meaningful if you also checked whether the CREATING TOOL makes it implicitly — e.g. `strings <binary> | grep <dirname>` for FUSE/cache tools.
2. **Open handles:** `lsof +D <dir>` and `fuser -vm <dir>`. A file open by a running process is live regardless of link count.
3. **Link count:** hardlinked files (nlink > 1) have a partner in the tool's real store; deleting one side can break the other. nlink=1 with no handles is the only clean-delete case.
4. **Write activity:** `du -sb` twice, ~60s apart. Growing = live. Stable + old mtime = candidate.
5. **Remote state:** for upload-staging files, confirm the remote side reports no incomplete transfers before assuming the local files are garbage.
6. **Never `rm -rf` a tool-managed directory wholesale** — delete only the individually verified files inside it.

## s3fs cache layout (use_cache=<dir>)

s3fs creates three directories under the cache path, automatically, with nothing in any config file:

- `<dir>/<bucket>/` — page cache of downloaded objects (active, evicted per `ensure_diskfree`)
- `<dir>/.<bucket>.stat` — stat/metadata cache
- `<dir>/.<bucket>.mirror` — multipart upload staging; completed uploads get hardlinked into the page cache, interrupted ones leak here as nlink=1 `.tmp` files

**Leaked .tmp files are invisible to s3fs eviction** (`ensure_diskfree` only evicts its own page cache dir), so they accumulate until manually removed and meanwhile squeeze the real cache. `s3fs --incomplete-mpu-list <bucket>` checks the remote side. Delete leaked files only: nlink=1, no open fd, mtime older than a week. Dry-run the list first.

## Low-risk root-disk reclaims (Linux server, ranked typical yield)

- Rootless podman images with 0 containers: `podman system prune -a -f` (images only — do NOT add `--volumes`; volumes may hold state for stopped-but-wanted stacks).
- journald with no limit: `journalctl --vacuum-size=500M`, then set `SystemMaxUse=500M` in journald.conf.
- App database auto-backups: keep the newest 1–2, delete older dated copies.
- Superseded kernel packages via the distro package manager (keep current + one fallback).
- Unused docker images/volumes: list first; volumes of stopped services need the owner's call (retired vs temporarily stopped).

## Do-not-touch defaults

- Large app analysis/metadata trees that regenerate expensively (e.g. Plex Media/localhost detection bundles).
- Anything that looks like user data (music collections, personal dirs).
- In-flight download/import staging dirs until the pipeline that owns them reports done.

## Verification habit

Report `df -h` before and after every cleanup batch, per filesystem, and confirm the reclaimed number matches the predicted size. On btrfs, `df` may lag after deletes.