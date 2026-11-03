# Storage migration plan for the Postgres volume (dmv-postgres-data)

The DB volume sits on the shared btrfs pool, so checkpoint fsyncs stall under CoW and bursty IO.
The durable fix is a dedicated single-device ext4/XFS volume for PG data. Hardware facts and
picks, so a future session doesn't re-research them.

## Off-site backup target: Koofr (rclone koofr backend)

- Jason's Koofr account (mail@jasoncrabtree.me, saved in the vault) is the off-site backup target. Login is protected by TOTP 2FA; in the automation browser finish 2FA via browser_vault enter_code (or user) before hitting any admin pages.
- rclone ships a native Koofr API backend (type = koofr); do NOT use the WebDAV backend — the API backend is faster and parallel. App-specific passwords are generated at Koofr web app → Preferences → Password; generate one per service and name it (e.g. dmv-community-restic). WebDAV/app passwords are the only option; the main account password will not work for rclone.
- Koofr spaces are small paid tiers; verify free space vs the retention policy before adding off-site snapshots (restic packs ~6–7 GB per fresh DB dump nightly, dedup reduces follow-ups). Check usage with `rclone size koofr:` and `rclone lsd koofr:` before committing.
- Restic treats any rclone remote as a backend: `rclone serve restic` is the old pattern; use restic's rclone backend `rest:path` or the Koofr WebDAV endpoint as a plain restic rest backend. The repo is already client-side encrypted by restic, so no extra Koofr-side encryption is needed. Keep the Space quota in mind when choosing keep-daily/keep-weekly/keep-monthly for the off-site repo — it can afford less retention than the local disk.

## Host hardware
- Motherboard: ASRock B550M Steel Legend — six SATA III ports. Linux currently sees two drives
  (sda Samsung 860 EVO 500GB, sdb SanDisk SSD PLUS 1TB); SATA links 3–6 are free. Confirm with
  `lsblk` + `lspci`/dmesg before assuming a port is open.
- An external USB drive is available as fallback, but USB HDD latency is not an upgrade for
  sync-commit checkpoint stalls — only use it if it benchmarks faster than the pool.

## Drive class for a sync-commit Postgres
- Prefer 2.5" SATA enterprise SSDs with power-loss protection (PLP): Samsung PM893/PM883
  (MPNs MZ7L3480HCHQ-00A07 / MZ7LH480HAHQ), Intel S4510, Micron 5300 PRO. PLP is what makes
  synchronous_commit=on stalls cheap; consumer drives lack it.
- Typical used/refurb street prices: ~$25–$55 for 480GB enterprise pulls (used lots, Inside
  Systems refurb, StateDrives); ~$180+ new. 1TB consumer (870 EVO) is worse value here.
- Verify SMART health, total writes, and remaining endurance on any used pull before migrating.
- Cross-check the deciding spec (PLP, endurance rating) on the manufacturer datasheet, not the listing: reseller pages contradict each other on model class, condition, and price, and used-lot listings may not disclose per-drive health at all.

## Migration steps
1. Stop dmv-web/sidekiq (db last), pg_dump backup already exists via dmv-backup.timer.
2. Format the new device (ext4 or XFS), mount under a stable path (fstab entry), and restore
   the PG volume data onto it — repoint the `dmv-db` unit's volume to the new path.
3. Benchmark before cutover: `fio` fsync/4k-write test on the new device vs the btrfs pool;
   only migrate if the new device wins.
4. Restart dmv-db first, then web/sidekiq, and verify checkpoint `longest=` values drop in the
   dmv-db journal and posting p95 falls.
