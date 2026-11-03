#!/usr/bin/env python3
"""
Job search script for remote support engineer positions.
Searches multiple remote job boards and aggregates results.
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

SUPPORT_KEYWORDS = [
    'support engineer', 'technical support', 'customer support',
    'help desk', 'helpdesk', 'it support', 'support specialist',
    'support analyst', 'application support', 'product support',
    'desktop support', 'support technician', 'support lead',
    'support operations', 'support manager', 'tech support',
]


def fetch_remotive() -> list[dict[str, Any]]:
    """Fetch jobs from Remotive API using category filter (not search param)."""
    url = "https://remotive.com/api/remote-jobs?category=customer-service&limit=50"
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            data = json.loads(resp.read())
        jobs = []
        for item in data.get("jobs", []):
            jobs.append({
                "title": item.get("title", ""),
                "company": item.get("company_name", ""),
                "url": item.get("url", ""),
                "description": item.get("description", "")[:300],
                "source": "remotive",
                "posted_date": item.get("publication_date", "")[:10],
                "location": item.get("candidate_required_location", "Remote"),
            })
        return jobs
    except Exception as e:
        print(f"[remotive] fetch failed: {e}", file=sys.stderr)
        return []


def fetch_jobicy() -> list[dict[str, Any]]:
    """Fetch jobs from Jobicy API and parse with regex (json.loads fails)."""
    url = "https://jobicy.com/api/v2/jobs?tag=technical-support&count=20"
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        # json.loads fails due to control characters in descriptions — use regex
        titles = re.findall(r'"title"\s*:\s*"([^"]+)"', raw)
        links = re.findall(r'"link"\s*:\s*"([^"]+)"', raw)
        pub_dates = re.findall(r'"pubDate"\s*:\s*"([^"]+)"', raw)
        companies = re.findall(r'"company"\s*:\s*"([^"]+)"', raw)
        # Index 0 is channel metadata, skip it
        jobs = []
        for i in range(1, min(len(titles), len(links))):
            jobs.append({
                "title": titles[i],
                "company": companies[i] if i < len(companies) else "Unknown",
                "url": links[i],
                "description": "",
                "source": "jobicy",
                "posted_date": pub_dates[i][:10] if i < len(pub_dates) else "",
                "location": "Remote",
            })
        return jobs
    except Exception as e:
        print(f"[jobicy] fetch failed: {e}", file=sys.stderr)
        return []


def is_support_job(title: str, description: str = "") -> bool:
    """Return True if title or description matches support keywords."""
    text = f"{title} {description}".lower()
    return any(kw in text for kw in SUPPORT_KEYWORDS)


def filter_support_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only jobs matching support engineer keywords."""
    return [j for j in jobs if is_support_job(j.get("title", ""), j.get("description", ""))]


def jobs_from_days(jobs: list[dict[str, Any]], days: int = 1) -> list[dict[str, Any]]:
    """Filter jobs to only those posted within the last `days` days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    cutoff_str = cutoff.strftime("%Y-%m-%d")
    return [j for j in jobs if j.get("posted_date", "") >= cutoff_str]


def format_jobs_report(jobs: list[dict[str, Any]]) -> str:
    """Format job list as a markdown report."""
    if not jobs:
        return "No new remote support engineer jobs found."
    lines = [f"# Remote Support Engineer Jobs ({len(jobs)} found)\n"]
    for j in jobs:
        lines.append(f"## {j['title']}\n")
        lines.append(f"**Company:** {j['company']}  \n")
        lines.append(f"**Source:** {j['source']}  \n")
        lines.append(f"**Posted:** {j['posted_date']}  \n")
        lines.append(f"**Location:** {j['location']}  \n")
        lines.append(f"**Link:** {j['url']}\n")
        if j.get("description"):
            lines.append(f"{j['description'][:200]}...\n")
        lines.append("---\n")
    return "".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Search remote job postings")
    parser.add_argument(
        "--source",
        type=str,
        help="Comma-separated list of sources (remotive,jobicy); default: both",
    )
    parser.add_argument("--filter", type=str, help="Additional keyword filter on title")
    parser.add_argument(
        "--days", type=int, default=1, help="Only show jobs posted in last N days"
    )
    parser.add_argument(
        "--output", type=str, choices=["json", "markdown", "text"], default="markdown"
    )
    parser.add_argument("--dry-run", action="store_true", help="Print, do not send email")
    args = parser.parse_args()

    sources = []
    if args.source:
        sources = [s.strip() for s in args.source.split(",")]
    else:
        sources = ["remotive", "jobicy"]

    all_jobs = []
    if "remotive" in sources:
        all_jobs.extend(fetch_remotive())
    if "jobicy" in sources:
        all_jobs.extend(fetch_jobicy())

    support_jobs = filter_support_jobs(all_jobs)
    recent_jobs = jobs_from_days(support_jobs, days=args.days)

    if args.filter:
        recent_jobs = [
            j for j in recent_jobs if args.filter.lower() in j["title"].lower()
        ]

    if args.output == "json":
        print(json.dumps(recent_jobs, indent=2))
    elif args.output == "markdown":
        print(format_jobs_report(recent_jobs))
    else:
        print(f"\nFound {len(recent_jobs)} job(s):\n")
        for job in recent_jobs:
            print(f"  • {job['title']} at {job['company']} ({job['source']})")

    if not args.dry_run and recent_jobs:
        report = format_jobs_report(recent_jobs)
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            msg = MIMEMultipart("alternative")
            msg["Subject"] = "📋 Remote Support Engineer Jobs"
            msg["From"] = "you@example.com"
            msg["To"] = os.environ.get("USER_EMAIL", "you@example.com")
            msg.attach(MIMEText(report, "plain"))
            with smtplib.SMTP("smtp.fastmail.com", 587) as server:
                server.starttls()
                server.login(
                    os.environ.get("SMTP_USER", ""), os.environ.get("SMTP_PASS", "")
                )
                server.send_message(msg)
            print(f"\nReport sent to {msg['To']}")
        except Exception as e:
            print(f"\nEmail send failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
