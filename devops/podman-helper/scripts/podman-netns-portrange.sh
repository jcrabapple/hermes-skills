#!/bin/sh
# Shift every non-host network namespace ephemeral range off the host range
# (32768-60999) so container UDP flows never collide with host wildcard binds
# (e.g. cloudflared QUIC sockets). Idempotent; safe to run every minute.
#
# Topology notes:
# - pasta PROCESSES run in the host/user netns; their --netns arg points at the
#   guest. nsenter -t <pasta-pid> -n enters the HOST netns, not the guest.
# - netns files under /run/user/<uid>/{netns,containers/networks/...} do not
#   stat to matching /proc/*/ns/net inodes; inode matching fails.
# - Root cannot setns into rootless-owned netns without entering the owning
#   user namespace first: nsenter -t <pid-in-netns> -U -n.
# - lsns -t net gives one example PID per netns; skip the init net (host).
# - First run after install: execute WITHOUT stderr suppression and verify one
#   guest's range via `podman exec <c> cat /proc/sys/net/ipv4/ip_local_port_range`.
HOSTNS=$(readlink /proc/1/ns/net)
lsns -t net -n --output NS,PID | while read ns pid; do
    target=$(readlink /proc/"$pid"/ns/net 2>/dev/null) || continue
    [ "$target" = "$HOSTNS" ] && continue
    nsenter -t "$pid" -U -n sysctl -w net.ipv4.ip_local_port_range="10240 30239" >/dev/null 2>&1 || true
done
exit 0
