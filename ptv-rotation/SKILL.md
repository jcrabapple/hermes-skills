---
name: ptv-rotation
description: Use when updating the PunkTV rotation (your-instance.example).
version: 1.0.0
author: Jason Crabtree
license: MIT
category: web
metadata:
  hermes:
    tags: [punktv, video, rotation, youtube, deploy]
---

# PunkTV rotation updates

## When to Use

Load whenever the user asks to add, remove, or swap artists/tracks in the PunkTV
rotation, or to diagnose the schedule/build/deploy for your-instance.example.

PunkTV is a static, schedule-driven YouTube video station at your-instance.example.
Repo: `~/projects/ptv` (branch `feat/launch`, pushed to GitHub). Release home:
`~/ptv` with `current` symlink + systemd user units (`ptv-static.service`,
`cloudflared-ptv.service`, `ptv-health.timer`) and Caddy admin on 127.0.0.1:8898.
Authoritative project rules live in the repo: `docs/ptv-plan.md` and
`docs/ops.md`; every rotation change is recorded in
`docs/rotation-update-<date>.md`. Read ops.md first — it states the current
release, schedule version, rollback target, and open warnings.

## Procedure for adding tracks

1. **Read state.** Read `docs/ops.md` and the latest rotation-update doc. Note
   current schedule version, epoch (preserved across releases — never invent a
   new one on a rotation change), active/reserve counts, and known warnings.
2. **Check what already exists.** Grep `content/manifest.json` for the requested
   artists before sourcing anything — a track may already be active (say so and
   keep it) or already a candidate/reserve (promote instead of re-verifying).
3. **Source candidates.** Use web_search for official uploads (band channel,
   label channel, Audiotree/audiotree.live sessions). Prefer official channels;
   note every candidate YouTube ID.
4. **Verify embeddability BEFORE editing the manifest.** Two gates:
   a. oEmbed audit (pacing ≥1 req/s, writes `content/health/catalog-health.json`).
      HTTP 401 = embed_restricted.
   b. Cue-only embed check in a real browser against the repo's verify page
      (`verify.mjs` harness — cueVideoById only, no playback). Export the
      verify-results JSON into `content/verify-results/`. Only a cue success
      counts as verified; player error 150 means blocked.
5. **Pick alternates on failure, don't ship broken entries.** If a candidate
   returns player error 150, try other OFFICIAL uploads (alternate label video,
   Audiotree/live session) before giving up. Label and band uploads differ in
   embed policy; a blocked music video often has a working live-session upload.
   Never substitute unofficial reuploads.
6. **Edit the manifest** (`content/manifest.json`): new tracks start as
   `candidate`, become `verified` with measured duration only after the cue
   check passes (B3: verified requires a measured duration). To keep the loop at
   its target size, move older launch tracks to `reserve` — prefer tracks that
   overlap stylistically with the additions. Reserves never enter the launch loop.
7. **Build + validate:**
   ```
   npm run validate                 # manifest validator (C2)
   node scripts/build.mjs content/manifest.json --epoch <preserved-epoch> --version <next>
   npm test                         # full Node suite
   npm run test:layout              # Playwright (uses fixture dist, safe)
   ```
   Warnings (era share, pillar count) are advisory; note them, don't chase them.
8. **Deploy:** `node scripts/deploy.mjs deploy`. Then verify:
   `node scripts/health-check.mjs --base https://your-instance.example` (and locally),
   plus byte-compare public `schedule.json` against `dist/schedule.json`.
9. **Document + commit.** Append a section to the rotation-update doc (table of
   new tracks with YouTube IDs, blocked alternates tried, reserves displaced,
   release name, warning state, test results), update the "Current rotation"
   section of `docs/ops.md` (new release, new rollback target), commit and push
   `feat/launch`, then update the mnemosyne PTV memory entry with the new state.

## Standing rules

- Never deploy unverified embeds. Cue-only verification is the gate; oEmbed alone
  is not enough (it can 200 on videos the player still refuses).
- Preserve the production epoch on rotation-only changes; bump the schedule
  version, not the epoch. A changed epoch breaks broadcast continuity.
- Repeat artists are allowed with DISTINCT videos (B6 relaxation), but the C5
  compiler enforces an artist spacing cooldown — check slot distance in the
  built schedule before claiming success.
- One video cannot back two launch tracks (hard data error in C2).
- Long oEmbed audits: run in foreground terminal with generous timeout and append
  progress to workspace files so a timeout doesn't lose work.
