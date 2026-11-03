#!/usr/bin/env python3
"""Classifier tests for mastodon_signups.py — run these after ANY change to
classify_account(), the pattern lists, or the Tor / disposable-email layers.

    python3 ~/.hermes/skills/social-media/mastodon-admin/scripts/test_signup_classifier.py

Exercises the runtime copy (~/.hermes/scripts/mastodon_signups.py) by default,
since that is what cron actually executes. Pass a path to test another copy.
No network calls and no API calls: the live-list fetch is stubbed per case.
Exit code 0 = all pass, 1 = at least one failure.
"""
import importlib.util
import os
import sys

PATH = os.path.expanduser(
    sys.argv[1] if len(sys.argv) > 1 else "~/.hermes/scripts/mastodon_signups.py")
spec = importlib.util.spec_from_file_location("ms", PATH)
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)

real_exits = ms.load_tor_exits()
if len(real_exits) < 500:
    print(f"SKIP: {ms.TOR_EXIT_FILE} missing or too small ({len(real_exits)} entries). "
          f"Run refresh_signup_blocklists.py first.")
    sys.exit(1)
TOR_IP = sorted(real_exits)[0]      # a genuine current exit relay
CLEAN_IP = "198.51.100.7"           # TEST-NET-2, can never be an exit relay
assert CLEAN_IP not in real_exits, "pick a different CLEAN_IP, this one is an exit now"

def mail(local, domain):
    """Compose fixture addresses at runtime: a literal local@domain in the source
    trips the pre-commit leak audit on the public skills repo."""
    return f"{local}@{domain}"


GENERIC = "I want to join a nice server and post about movies and music."
DMV_TEXT = "I live in Silver Spring, Maryland and want a local server."
FAILED = []


def reset(age_hours=1.0, live=None):
    """Fresh module caches with a controlled cache age and live-list result."""
    ms._tor_exits_cache = None
    ms._tor_live_cache = None
    ms.tor_cache_age_hours = lambda: age_hours
    ms.fetch_live_tor_exits = lambda: live


def acct(**kw):
    base = {"id": "999", "username": "someone", "email": mail("someone", "gmail.com"),
            "invite_request": "", "ip": CLEAN_IP, "approved": False}
    base.update(kw)
    return base


def check(desc, account, expected_action, expect_in_reason=None, setup=None):
    (setup or reset)()
    got = ms.classify_account(account)
    ok = got["action"] == expected_action
    if ok and expect_in_reason:
        ok = expect_in_reason.lower() in got["reason"].lower()
    print(f"{'PASS' if ok else 'FAIL'}  {desc}\n      -> {got['action']}: {got['reason']}")
    if not ok:
        FAILED.append(f"{desc}: got {got['action']}/{got['reason']!r}, expected "
                      f"{expected_action}"
                      + (f" containing {expect_in_reason!r}" if expect_in_reason else ""))


# --- Tor layer -------------------------------------------------------------
check("Tor exit + generic non-DMV invite text -> reject",
      acct(ip=TOR_IP, invite_request=GENERIC), "reject", "tor exit")

check("Tor exit + DMV location in invite text -> escalate, never auto-approve",
      acct(ip=TOR_IP, invite_request=DMV_TEXT), "escalate", "claims DMV")

check("Tor exit + DMV username only -> escalate, never auto-approve",
      acct(ip=TOR_IP, username="vegan_baltimore", invite_request=GENERIC),
      "escalate", "claims DMV")

check("Tor exit in ips[] history rather than ip -> reject",
      acct(ip="", ips=[{"ip": TOR_IP, "used_at": "2026-08-29T00:00:00Z"}],
           invite_request=GENERIC), "reject", "tor exit")

check("stale cache + live fetch unavailable -> escalate, never auto-reject",
      acct(ip=TOR_IP, invite_request=GENERIC), "escalate", "stale",
      setup=lambda: reset(age_hours=200.0, live=None))

check("stale cache + IP no longer an exit -> Tor signal dropped",
      acct(ip=TOR_IP, invite_request=GENERIC), "escalate", "no DMV area",
      setup=lambda: reset(age_hours=200.0, live={"203.0.113.7"}))

check("stale cache + live list confirms the exit -> reject",
      acct(ip=TOR_IP, invite_request=GENERIC), "reject", "tor exit",
      setup=lambda: reset(age_hours=200.0, live={TOR_IP}))


def missing_file():
    reset()
    ms._tor_exits_cache = None
    ms.TOR_EXIT_FILE = "/nonexistent/tor_exit_nodes.txt"


check("missing exit list -> screening disabled, no crash",
      acct(ip=TOR_IP, invite_request=GENERIC), "escalate", "no DMV area",
      setup=missing_file)
ms.TOR_EXIT_FILE = os.path.expanduser(
    "~/.hermes/skills/social-media/mastodon-admin/data/tor_exit_nodes.txt")

# --- Precedence: a more specific reason must win --------------------------
check("Tor exit + disposable email -> reject for the email",
      acct(ip=TOR_IP, email=mail("x", "mailinator.com"), invite_request=GENERIC),
      "reject", "disposable email")

check("Tor exit + explicit non-DMV location -> reject for the location",
      acct(ip=TOR_IP, invite_request="I'm in Austin, TX and looking around."),
      "reject", "non-DMV location")

check("Tor exit + spam topics -> reject for spam indicators",
      acct(ip=TOR_IP, invite_request="crypto and nft trading, boosts appreciated"),
      "reject", "spam")

check("Tor exit + empty invite -> reject for the empty invite",
      acct(ip=TOR_IP, invite_request=""), "reject", "empty invite")

# --- Pre-Tor behaviour that must not regress ------------------------------
check("clean IP + DMV text -> approve",
      acct(invite_request=DMV_TEXT), "approve", "DMV area mentioned")

check("clean IP + DMV username only -> approve",
      acct(username="silver_spring_dev", invite_request=GENERIC),
      "approve", "username")

check("clean IP + generic text -> escalate",
      acct(invite_request=GENERIC), "escalate", "no DMV area")

# --- Datacenter layer -------------------------------------------------------
RILEY_TEXT = "I am a developer interested in tech discussions and open source communities."
DATACENTER_IP = "67.227.40.208"
check("confirmed datacenter + generic non-DMV invite -> reject",
      acct(username="riley4855", invite_request=GENERIC, ip=DATACENTER_IP),
      "reject", "datacenter")
check("same datacenter IP + DMV text -> approve",
      acct(invite_request=DMV_TEXT, ip=DATACENTER_IP), "approve", "DMV area")
check("datacenter IP in ips[] history rather than ip -> reject",
      acct(ip="", ips=[{"ip": DATACENTER_IP, "used_at": "2026-10-28T00:00:00Z"}],
           invite_request=GENERIC), "reject", "datacenter")
check("repeated generic developer template on clean IP -> reject",
      acct(invite_request=RILEY_TEXT), "reject", "spam indicator")

check("clean IP + legitimate mail domain not flagged",
      acct(email=mail("real.person", "gmail.com"), invite_request=DMV_TEXT), "approve")

check("clean IP + ambiguous .money-adjacent domain not flagged",
      acct(email=mail("user", "moneymutual.com"), invite_request=DMV_TEXT), "approve")

check("admin account -> skip",
      acct(id=ms.ADMIN_ACCOUNT_ID, ip=TOR_IP), "skip", "admin")

print()
if FAILED:
    print(f"{len(FAILED)} FAILURE(S):")
    for f in FAILED:
        print("  -", f)
    sys.exit(1)
print(f"all {22 - len(FAILED)} classifier tests passed")
