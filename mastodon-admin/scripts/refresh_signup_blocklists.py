#!/usr/bin/env python3
"""Refresh the signup-screening blocklists used by mastodon_signups.py.

Two sources, both written atomically into the mastodon-admin skill's data dir:

  1. disposable_email_domains.txt — canonical community list
     https://github.com/disposable-email-domains/disposable-email-domains
  2. tor_exit_nodes.txt — Tor bulk exit list
     https://check.torproject.org/torbulkexitlist

Each file is only replaced when the download passes a sanity floor, so a
truncated or error-page response can never wipe a good list. The Tor file
carries a "# fetched_at: <iso>" header; mastodon_signups.py reads the file
mtime for freshness and re-verifies a match against the live list when the
cache is stale, so a slightly old file degrades to "escalate", never to a
false rejection.

Run weekly from cron (no_agent). Prints a one-line summary per list.
Exit code: 0 if both lists are in place, 1 if any refresh failed.
"""

import ipaddress
import os
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone

DATA_DIR = os.path.expanduser(
    "~/.hermes/skills/social-media/mastodon-admin/data"
)
DISPOSABLE_URL = (
    "https://raw.githubusercontent.com/disposable-email-domains/"
    "disposable-email-domains/master/disposable_email_blocklist.conf"
)
DISPOSABLE_FILE = os.path.join(DATA_DIR, "disposable_email_domains.txt")
DISPOSABLE_MIN_LINES = 5000

TOR_URL = "https://check.torproject.org/torbulkexitlist"
TOR_FILE = os.path.join(DATA_DIR, "tor_exit_nodes.txt")
TOR_MIN_LINES = 500

TIMEOUT = 60
UA = "hermes-mastodon-admin/1.0 (+your-instance.example signup screening)"


def fetch(url, attempts=3):
    """Fetch with retries — torproject.org connections reset occasionally."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            if i + 1 < attempts:
                time.sleep(4 * (i + 1))
    raise last


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def refresh_disposable():
    body = fetch(DISPOSABLE_URL)
    lines = [ln.strip().lower() for ln in body.splitlines()]
    domains = [ln for ln in lines if ln and not ln.startswith("#")]
    if len(domains) < DISPOSABLE_MIN_LINES:
        raise ValueError(
            f"only {len(domains)} domains (floor {DISPOSABLE_MIN_LINES}) — refusing to install"
        )
    write_atomic(DISPOSABLE_FILE, "\n".join(domains) + "\n")
    return f"Domain list refreshed: {len(domains)} domains."


def refresh_tor():
    body = fetch(TOR_URL)
    ips = []
    for ln in body.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        try:
            ipaddress.ip_address(ln)
        except ValueError:
            continue
        ips.append(ln)
    if len(ips) < TOR_MIN_LINES:
        raise ValueError(
            f"only {len(ips)} exit IPs (floor {TOR_MIN_LINES}) — refusing to install"
        )
    header = (
        "# Tor bulk exit list, source: https://check.torproject.org/torbulkexitlist\n"
        f"# fetched_at: {datetime.now(timezone.utc).isoformat()}\n"
    )
    write_atomic(TOR_FILE, header + "\n".join(ips) + "\n")
    return f"Tor exit list refreshed: {len(ips)} exit IPs."


def main():
    failures = 0
    for label, fn in (("disposable domains", refresh_disposable),
                      ("tor exits", refresh_tor)):
        try:
            print(fn())
        except Exception as e:
            failures += 1
            print(f"FAILED ({label}): {type(e).__name__}: {e}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
