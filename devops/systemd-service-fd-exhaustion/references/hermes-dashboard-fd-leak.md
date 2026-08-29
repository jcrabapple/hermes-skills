# Worked Case: hermes-dashboard fd leak (Aug 2026)

Real diagnosis from session `20260813_202417_0494a3`. This is the concrete
instance the class-level skill generalizes from.

## Symptom

User (the user) reported: "I was trying to use this hermes agent gateway via the
hermes desktop app on my macbook and I kept getting a 'too many files open'
error."

The error was NOT on the MacBook — it was the Linux gateway host's
`hermes-dashboard.service` (Hermes Console dashboard, port 9119), which had
been up since Aug 8 and was wedged live.

## Evidence trail

1. **Log signature** — `~/.hermes/logs/errors.log` had hundreds of repeated:
   ```
   OSError: [Errno 24] Too many open files
   File ".../asyncio/selector_events.py", line 165, in _accept_connection
   socket: <asyncio.TransportSocket fd=13, family=2, type=1, proto=6, laddr=('0.0.0.0', 9119)>
   ```
   i.e. `socket.accept()` failing on the listening socket.

2. **Port still listening** — `ss -ltnp | grep :9119` showed the process
   (`hermes`, pid 886086) still LISTENing.

3. **fd count at the soft limit** — `ls /proc/886086/fd | wc -l` = **1020**.
   `/proc/886086/limits`: `Max open files  1024  524288` — soft 1024, hard
   524288. Count ≈ soft limit = wedged.

4. **Leak signature via fd breakdown** —
   ```
   ls -l /proc/886086/fd | awk '{print $11}' | sed 's/.*-> //' | sort | uniq -c | sort -rn | head
       386 ~/.hermes/state.db
       384 ~/.hermes/state.db-wal
       183 /dev/null
        19 ~/.hermes/mnemosyne/data/mnemosyne.db
        11 anon_inode:[eventfd]
        ...
   ```
   Duplicate handles to the same sqlite db (+wal) and /dev/null subprocess
   redirects — classic unclosed-per-action handle leak.

5. **Static at limit (already wedged)** — two samples 5s apart both read 1020:
   the process had stopped leaking (no more work getting done) because it was
   pinned at the limit.

## Root cause

The vendored Hermes dashboard code opens SQLite `state.db` connections and
subprocess `/dev/null` redirects without closing them, ~200 fds/day. Over 5
days (Aug 8 → Aug 13) it crossed the 1024 soft limit and the accept loop
failed. Root leak in vendored code was never fixed — mitigation only.

## Mitigation deployed

1. `~/.config/systemd/user/hermes-dashboard.service.d/limit-nofile.conf`:
   ```ini
   [Service]
   LimitNOFILE=65536
   ```
   (Note: the only pre-existing drop-in was `mnemosyne.conf` with an
   `ExecStartPre` — new conf file added alongside.)

2. `~/.config/systemd/user/hermes-dashboard-restart.service` (Type=oneshot,
   `ExecStart=/usr/bin/systemctl --user restart hermes-dashboard.service`) +
   `hermes-dashboard-restart.timer` with `OnCalendar=Sun *-*-* 03:30:00`,
   `Persistent=true`, `WantedBy=timers.target`. Enabled:
   ```
   systemctl --user daemon-reload && systemctl --user enable --now hermes-dashboard-restart.timer
   ```
   Result: `NEXT Sun 2026-08-16 03:30:00 EDT`, `LEFT 2 days`.

3. Fact recorded in mnemosyne (scope=global, source=fact, veracity=tool) so
   future sessions know the leak is known + mitigated rather than
   re-diagnosing: "Hermes console dashboard leaks file descriptors — unclosed
   SQLite state.db connections plus /dev/null subprocess redirects, ~200
   fds/day — wedges at the 1024 fd soft limit ... LimitNOFILE=65536 drop-in
   plus weekly restart timer."

## Takeaways that generalize

- `active (running)` + port LISTENing ≠ healthy. Always check fd count vs
  soft limit when clients can't connect.
- A long-uptime service failing "out of nowhere" is a leak — check
  `/proc/<pid>/limits` soft limit vs `ls /proc/<pid>/fd | wc -l` FIRST.
- fd breakdown by target file instantly reveals the leaking subsystem
  (same-file duplicates = unclosed handles).
- Compound shell one-liners with loops got blocked by the command parser
  ("oversized/unparseable inline command payloads") — sampling had to be
  split into two separate terminal calls. The blocked command was saved to
  `~/.hermes/cache/blocked-scripts/` and could be run via
  `bash <saved-file>` if needed.
- Weekly timer with `Persistent=true` bounds any leak that can't be fixed at
  the source; the LimitNOFILE drop-in alone just moves the cliff.
