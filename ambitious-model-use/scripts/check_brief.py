#!/usr/bin/env python3
"""Check a filled ambitious-model-use brief for the five structural gates.

Usage: python3 check_brief.py /path/to/brief.md
Exit 0 = pass, 1 = fail with reasons.
"""
import re
import sys

REQUIRED_HEADINGS = [
    "## outcome",
    "## dimension diagnosis",
    "## rewritten brief",
    "## access required",
    "## outside judge",
]

SELF_JUDGE = (
    "its own output",
    "its own opinion",
    "model's own",
    "itself",
    "my own judgement",
    "self-assess",
    "self-evaluat",
    "judges its own",
    "reviews its own",
    "looks right",
)
PLACEHOLDER = re.compile(r"<[^>\n]{4,}>")


def section(text: str, heading: str) -> str:
    """Body of a '## heading' section, up to the next '## '."""
    m = re.search(rf"^{re.escape(heading)}\s*$", text, re.M | re.I)
    if not m:
        return ""
    rest = text[m.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    return (rest[: nxt.start()] if nxt else rest).strip()


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check_brief.py <brief.md>")
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"FAIL: cannot read {sys.argv[1]}: {exc}")
        return 1

    fails = []
    low = text.lower()

    if "todo" in low:
        fails.append("unfilled TODO placeholder remains")
    if PLACEHOLDER.search(text):
        fails.append("unfilled <angle-bracket> placeholder remains")

    for h in REQUIRED_HEADINGS:
        if h not in low:
            fails.append(f"missing section: {h.title()}")

    diag = section(text, "## Dimension diagnosis").lower()
    named = [d for d in ("altitude", "depth", "range") if d in diag]
    if len(named) < 2:
        fails.append("diagnosis names fewer than two dimensions (need altitude, depth, range)")

    if not re.search(r"done when\b[^\n]{5,}", text, re.I):
        fails.append("no step carries an explicit 'done when:' criterion")

    access = section(text, "## Access required")
    if len(access) < 10 or not re.search(r"\[( |x|X)\]", access):
        fails.append("access section empty or has no checkbox items")

    judge = section(text, "## Outside judge")
    stripped = re.sub(r"[<>\s]", "", judge)
    if len(stripped) < 12:
        fails.append("outside judge is empty or a placeholder")
    elif any(p in judge.lower() for p in SELF_JUDGE):
        fails.append("outside judge defers to the model's own judgement")

    if fails:
        print("FAIL")
        for f in fails:
            print(f"  - {f}")
        return 1

    print("PASS: outcome, diagnosis, verifiable steps, access list, outside judge")
    return 0


if __name__ == "__main__":
    sys.exit(main())
