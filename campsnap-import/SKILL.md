---
name: campsnap-import
description: Fix Camp Snap photos' bogus 2026 EXIF dates on import.
---

# Camp Snap photo import and date repair

Camp Snap cameras (110D, 103B, classic) have no RTC battery. Their clock resets
to a fixed default, currently Jan 2026, and that date lands in EXIF
`DateTimeOriginal`, which is what Google Photos and Ente sort by. The library
then files everything under January 2026.

## The installed pipeline

`campsnap-import` (`~/.local/bin/campsnap-import` -> `~/projects/campsnap-import/campsnap_import.py`):

| command | does |
|---|---|
| `campsnap-import import [--src MOUNT]` | pull JPEGs off the mounted card, date them, file into the library |
| `campsnap-import ingest` | same, for files dropped in `~/Pictures/CampSnap/incoming` (systemd path unit runs this) |
| `campsnap-import fixdir DIR` | date-fix a loose folder in place |
| `campsnap-import redate BATCH ANCHOR` | shift an already-imported batch, renames files |
| `campsnap-import status` | recent batches, shift applied, what the camera claimed |

Add `--dry-run` to anything before committing. `--lag 1d` / `--anchor ISO` set
the reference point when the dump is not same-day.

State: config `~/.config/campsnap-import/config.toml`, manifest
`~/.local/state/campsnap-import/manifest.jsonl`, log `import.log`, library
`~/Pictures/CampSnap/library/<year>/`, untouched card copies in `originals/<batch>/`.

## Rules that make the dates defensible

- **Shift the batch, never the file.** The camera's timestamps are wrong by a
  constant offset but their *intervals* are real. Compute one offset per batch
  and apply it to all, so "40 seconds apart" survives. Never interpolate or
  randomize per file.
- **Anchor = the newest photo's assumed capture time.** Default is import time;
  that is the honest accuracy limit of a clockless camera, so state it as
  "accurate to your import cadence" rather than pretending to the minute.
- **Leave plausible photos alone.** If the required shift is under `min_shift`
  (default 30d) the clock was working; skip. Overshooting this is the worse
  error: it rewrites correct timestamps. An explicit `--lag` / `--anchor`
  overrides the guard because the user asserted when the shots were taken.
- **No usable interval** (all timestamps identical, or no EXIF at all): fall
  back to filename order, 1 second apart, ending at the anchor, and mark
  `synthetic_order` in the manifest.
- **Debounce the watch folder.** Bulk copies arrive file-by-file; process only
  after `settle_seconds` of quiet or each file becomes its own one-photo batch
  and the relative spacing is lost.
- **Never modify the card.** Copy to staging, work there, keep originals.

## Environment notes

- exiftool is copied to `~/.local/opt/exiftool` with a `~/.local/bin/exiftool`
  perl wrapper. Aurora is immutable: do not `rpm-ostree install` for this.
- The download URL moves: current tarballs live on SourceForge
  (`sourceforge.net/projects/exiftool/files/Image-ExifTool-X.YY.tar.gz/download`),
  while `exiftool.org/Image-ExifTool-*.tar.gz` returns 404.
- Use `/usr/bin/python3` in systemd units, not the Hermes venv python.

## Upload targets

- Google Photos: rclone `gphotos:` respects the EXIF capture date; it cannot set
  it. rclone's shared client_id retires during 2026, so the remote needs the
  user's own Google Cloud OAuth client. Original-quality uploads count against
  quota.
- Ente: the CLI only exports. Upload goes through the desktop app's watched
  folder, so `[upload] target = "dir:<watch folder>"`. Ente reads
  `DateTimeOriginal` first.

## Also tell the user

- The camera's own clock can be set (MODE long-press under the screw-down door).
  Once set it free-runs, including while powered off, so it produces real
  timestamps. It still resets to a firmware default (Jan 2026 on current units)
  when the battery dies or after a firmware flash. No RTC battery, no DST
  handling, slow drift over months.
- Frozen vs running clock is testable in one minute: two photos a few minutes
  apart, compare `DateTimeOriginal`. Identical values mean frozen.
- Two cards, swapped per outing, give tight batch boundaries without changing
  the workflow.
