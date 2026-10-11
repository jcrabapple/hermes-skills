"""Save a broker's verification link from an AgentMail message to a file, without printing it.

Verification links often carry long base64 tokens that tool-output redaction mangles, so the
link goes to a 0600 file and you open it from there:
    python3 realchrome.py open "$(cat link.txt)"

Usage: python3 agentmail_link.py <message_id> <broker-domain> <outfile>
  Only links whose host is <broker-domain> or a subdomain of it are accepted (anti-phishing).

Env: AGENTMAIL_API_KEY (falls back to $HERMES_HOME/.env), AGENTMAIL_INBOX (inbox address).
Requires the `agentmail` Python SDK.
"""
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


def _load_key():
    if os.environ.get("AGENTMAIL_API_KEY"):
        return os.environ["AGENTMAIL_API_KEY"]
    env = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes")) / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("AGENTMAIL_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    sys.exit("AGENTMAIL_API_KEY not set")


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    msg_id, domain, out = sys.argv[1], sys.argv[2].lower(), sys.argv[3]
    inbox = os.environ.get("AGENTMAIL_INBOX") or sys.exit("AGENTMAIL_INBOX not set")
    from agentmail import AgentMail

    m = AgentMail(api_key=_load_key()).inboxes.messages.get(inbox_id=inbox, message_id=msg_id)
    body = (m.html or "") + (m.text or "")
    links = []
    for raw in re.findall(r"https?://[^\s\"'<>)]+", body):
        url = raw.replace("&amp;", "&")
        host = (urlparse(url).hostname or "").lower()
        if host == domain or host.endswith("." + domain):
            links.append(url)
    if not links:
        sys.exit(f"no link on {domain} in that message")
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(links[0])
    print(f"saved {len(links[0])} chars, host {urlparse(links[0]).hostname}")


if __name__ == "__main__":
    main()
