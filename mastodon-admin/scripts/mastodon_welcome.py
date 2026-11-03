#!/usr/bin/env python3
"""Mastodon new user welcome bot for your-instance.example.

Finds newly approved local accounts that haven't been welcomed yet,
sends them a personalized DM with the welcome message from Jason's
Obsidian vault, and tracks welcomed users in a state file to avoid
duplicate messages.

Exit codes: always 0 (never blocks the cron job)
Output: JSON on stdout
"""

import json
import os
import time
import urllib.request
import urllib.error
import uuid
from datetime import datetime, timezone
from pathlib import Path

INSTANCE = "your-instance.example"
API_BASE = f"https://{INSTANCE}/api/v1"
TOKEN_FILE = os.path.expanduser("~/.hermes/secrets/mastodon_token")
STATE_FILE = os.path.expanduser("~/.hermes/state/mastodon_welcomed.json")
ADMIN_ACCOUNT_ID = "109423669136029020"  # Jason - skip welcoming yourself

# Only welcome accounts created within this many days.
# Prevents sending belated welcomes to old accounts that were never tracked.
MAX_ACCOUNT_AGE_DAYS = 7

# Spam screening: skip accounts with these disposable email domains.
# Must match the same list in mastodon_signups.py (kept in sync manually).
SPAM_EMAIL_DOMAINS = {
    # ... (same list as mastodon_signups.py — import would be cleaner
    # but these scripts run independently in cron)
    'tmail.lt', 'tmailor.com', 'guerrillamail.com', 'guerrillamail.net',
    'guerrillamail.org', 'guerrillamail.de', 'guerrillamail.info',
    'guerrillamail.biz', 'sharklasers.com', 'grr.la', 'pokemail.net',
    'spam4.me', '10minutemail.com', '10minutemail.net', '10minutemail.org',
    'mailinator.com', 'tempmail.com', 'tempmail.net', 'tempmail.org',
    'throwaway.email', 'trashmail.com', 'trashmail.net', 'trashmail.org',
    'yopmail.com', 'yopmail.net', 'yopmail.org', 'dispostable.com',
    'maildrop.cc', 'getairmail.com', 'mailnesia.com', 'anonaddy.com',
    'anonaddy.me', 'simplelogin.com', 'simplelogin.co', 'simplelogin.fr',
    'moakt.cc', 'moakt.co', 'emailondeck.com', 'mytemp.email',
    'temp-mail.org', 'temp-mail.io', 'temp-mail.ru', 'temp-mail.co',
    'dropmail.me', 'oneoffemail.com', 'spamgourmet.com', 'spamgourmet.net',
    'mohmal.com', 'mohmal.net', 'mohmal.org', 'mohmal.de',
    'mohmal.in', 'mohmal.eu', 'mohmal.co', 'mohmal.xyz',
    'fakemail.net', 'mailcatch.com', 'mailnull.com',
    'thrott.com', 'trashcanmail.com', 'spambox.us', 'spambox.me',
    'spambox.org', 'spambox.xyz', 'spambox.win',
    'emailfake.com', 'emailfake.ml', 'emailfake.tk',
    'byom.de', 'dropmail.me',
    # .nf disposable domains
    'free.nf', 'spammail.free.nf', 'cc.spammail.free.nf',
    # Anonymous/disposable domains seen in the wild
    'onionmail.org', '2mail.co', 'sontunca.com', 'mail2tor.co',
    # tmailor.com-family disposable
    'benphim.com', 'benphim.net',
    # .money TLD throwaway subdomains
    'launders.money',
    # Specific disposable domains
    'dash.dino.icu',
}

WELCOME_MESSAGE = """@{username} Welcome to DMV.Community! Glad to have you here!

Check out the About page at https://your-instance.example/about, and the wiki at https://wiki.your-instance.example!

If you are new to Mastodon, I recommend reading Roma's Mastodon Starter Pack: https://blog.kizu.dev/my-mastodon-starter-pack/

Also check out my pinned posts on my profile for regional accounts to follow, and follow @FediFollows@social.growyourown.services and @FediTips@social.growyourown.services for more accounts to follow and tips on making the most of Mastodon and the fediverse!

(This is an automated welcome message from your instance admin 😊)"""


def load_token():
    with open(TOKEN_FILE) as f:
        return f.read().strip()


def api_request(endpoint, method="GET", fields=None):
    """Make an API request via curl.

    Cloudflare error 1010 blocks Python's urllib TLS fingerprint even with a
    browser User-Agent. Curl's TLS stack passes the same bot check.
    """
    import subprocess

    url = f"{API_BASE}/{endpoint}"
    token = load_token()
    cmd = ["curl", "-sS", "--max-time", "45", "-w", "\n%{http_code}",
           "-X", method, "-H", f"Authorization: Bearer {token}",
           "-H", "User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0"]
    if fields:
        for key, value in fields:
            cmd += ["--form-string", f"{key}={value}"]  # --form-string: literal value; -F would treat a leading @ (mention) as a file upload
    cmd.append(url)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        body, separator, code = proc.stdout.rpartition("\n")
        if not separator or not code.strip().isdigit():
            return {"error": proc.stderr.strip() or proc.stdout[:500]}, 0
        try:
            return json.loads(body), int(code)
        except json.JSONDecodeError:
            return {"error": body[:500]}, int(code)
    except Exception as e:
        return {"error": str(e)}, 0


def load_welcomed():
    """Load the set of account IDs that have already been welcomed."""
    if not os.path.exists(STATE_FILE):
        return set()
    try:
        with open(STATE_FILE) as f:
            data = json.load(f)
            return set(data.get("welcomed", []))
    except (json.JSONDecodeError, IOError):
        return set()


def save_welcomed(welcomed_ids):
    """Save the set of welcomed account IDs to the state file."""
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump({
            "welcomed": sorted(welcomed_ids),
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }, f, indent=2)


def send_welcome_dm(username, account_id):
    """Send a welcome DM to a newly approved user."""
    message = WELCOME_MESSAGE.format(username=username)

    resp, code = api_request("statuses", method="POST", fields=[
        ("status", message),
        ("visibility", "direct"),
        ("language", "en"),
    ])

    return code, resp


def is_disposable_email(email):
    """Check if an email address uses a known disposable domain."""
    if not email or "@" not in email:
        return False
    domain = email.lower().split("@")[-1]
    if domain in SPAM_EMAIL_DOMAINS:
        return True
    # Check for spam substrings in the domain
    spam_substrs = ['spammail', 'tempmail', 'tmpmail', 'throwaway',
                    'disposable', 'fakeinbox', 'mailnesia', 'guerrilla',
                    '10minutemail']
    for substr in spam_substrs:
        if substr in domain:
            return True
    return False


def main():
    # Fetch recently approved local accounts.
    #
    # The v1 admin API permits only the LEGACY BOOLEAN filters; `origin=` and
    # `status=` are not in Api::V1::Admin::AccountsController::FILTER_PARAMS
    # and get stripped by params.permit, leaving the controller defaults
    # ({origin: 'local', status: 'active'}). The old query happened to match
    # those defaults by accident. `local=true&active=true` requests the same
    # scope explicitly, so it survives any change to the defaults. Results
    # are ordered id DESC (newest first) and v1 caps limit at 100 — accounts
    # older than MAX_ACCOUNT_AGE_DAYS are filtered out below anyway.
    accounts_data, code = api_request(
        "admin/accounts?local=true&active=true&limit=100"
    )

    if code != 200 or not isinstance(accounts_data, list):
        print(json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": f"Failed to fetch accounts: HTTP {code}",
            "total_active": 0,
            "new_welcomed": 0,
            "already_welcomed": 0,
            "skipped": 0,
            "skipped_spam": 0,
            "details": [],
        }, indent=2))
        return

    # Load state
    welcomed = load_welcomed()
    details = []
    new_welcomed = 0
    already_welcomed = 0
    skipped = 0
    skipped_spam = 0

    for account in accounts_data:
        account_id = account.get("id", "")
        username = account.get("username", "unknown")
        email = account.get("email", "")
        approved = account.get("approved", False)

        # Skip if not approved yet
        if not approved:
            skipped += 1
            continue

        # Skip accounts with disposable email domains (spam screening)
        if is_disposable_email(email):
            skipped_spam += 1
            details.append({
                "username": username,
                "account_id": account_id,
                "action": "skipped_spam",
                "reason": f"Disposable email domain: {email.split('@')[-1] if '@' in email else email}",
            })
            continue

        # Skip accounts older than MAX_ACCOUNT_AGE_DAYS
        # (prevents belated welcomes to old accounts not in state file)
        created_at = account.get("created_at", "")
        if created_at:
            try:
                created_dt = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                )
                age_days = (datetime.now(timezone.utc) - created_dt).days
                if age_days > MAX_ACCOUNT_AGE_DAYS:
                    skipped += 1
                    continue
            except (ValueError, TypeError):
                pass  # If we can't parse the date, don't skip

        # Skip admin account
        if account_id == ADMIN_ACCOUNT_ID:
            skipped += 1
            continue

        # Skip if already welcomed
        if account_id in welcomed:
            already_welcomed += 1
            continue

        # Send welcome DM
        time.sleep(2)  # Rate limit
        dm_code, dm_resp = send_welcome_dm(username, account_id)

        if dm_code == 200:
            welcomed.add(account_id)
            new_welcomed += 1
            details.append({
                "username": username,
                "account_id": account_id,
                "action": "welcomed",
                "dm_id": dm_resp.get("id", ""),
                "dm_url": dm_resp.get("url", ""),
            })
        else:
            details.append({
                "username": username,
                "account_id": account_id,
                "action": "failed",
                "error": str(dm_resp.get("error", f"HTTP {dm_code}")),
            })

    # Save updated state
    save_welcomed(welcomed)

    output = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_active": len(accounts_data),
        "new_welcomed": new_welcomed,
        "already_welcomed": already_welcomed,
        "skipped": skipped,
        "skipped_spam": skipped_spam,
        "details": details,
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()