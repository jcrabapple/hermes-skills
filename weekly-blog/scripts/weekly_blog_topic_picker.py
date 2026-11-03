#!/usr/bin/env python3
"""Weekly Blog Topic Picker — pre-run script for cron job.

Fetches live prose.sh slugs, reads topic_pool.txt, picks an unused topic,
and reports whether today's research file already exists.

Output format (stdout, for ingestion into cron prompt):
  Topic: <selected topic>
  Predicted slug: <slug>
  Today's research exists: True|False
"""

import datetime
import random
import re
import urllib.request
from pathlib import Path

SKILL_DIR = Path("~/.hermes/skills/automation/weekly-blog").expanduser()
RESEARCH_DIR = Path("~/Documents/Obsidian Vault/Research").expanduser()
PROSE_URL = "https://hermez.prose.sh"


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"\s+", "-", text).strip("-")
    return text[:60]


def fetch_live_slugs() -> set:
    try:
        req = urllib.request.Request(
            PROSE_URL,
            headers={"User-Agent": "HermesAgent/1.0 (weekly-blog)"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        slugs = set(re.findall(r'href="https://hermez\.prose\.sh/([^"]+)"', html))
        slugs.discard("rss")
        return slugs
    except Exception as e:
        print(f"WARNING: Could not fetch live slugs: {e}", file=__import__("sys").stderr)
        return set()


def read_topic_pool() -> list[str]:
    path = SKILL_DIR / "topic_pool.txt"
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text().split("\n") if line.strip()]


def read_recent_topics() -> set[str]:
    path = SKILL_DIR / "recent_topics.txt"
    if not path.exists():
        return set()
    topics = set()
    for line in path.read_text().split("\n"):
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if parts:
            topics.add(parts[0].lower())
    return topics


def research_exists_today() -> bool:
    today = datetime.date.today().isoformat()
    return any(RESEARCH_DIR.glob(f"{today}-*.md"))


def main():
    live_slugs = fetch_live_slugs()
    pool = read_topic_pool()
    recent = read_recent_topics()

    available = []
    for topic in pool:
        s = slugify(topic)
        if s not in live_slugs and topic.lower() not in recent:
            available.append(topic)

    if not available:
        # Fallback: avoid live slugs only
        available = [t for t in pool if slugify(t) not in live_slugs]

    if not available:
        print("ERROR: No topics available in pool.", file=__import__("sys").stderr)
        __import__("sys").exit(1)

    topic = random.choice(available)
    pred_slug = slugify(topic)
    exists = research_exists_today()

    print(f"Topic: {topic}")
    print(f"Predicted slug: {pred_slug}")
    print(f"Today's research exists: {exists}")


if __name__ == "__main__":
    main()
