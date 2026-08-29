#!/usr/bin/env python3
"""
check_cron_script_paths.py — Audit all cron jobs for `script` field path issues.

Companion to cron-debugging SKILL.md section 27. Detects the "doubled scripts/"
path bug (script='scripts/foo.sh' → scheduler joins with ~/.hermes/scripts/ →
ends up looking for ~/.hermes/scripts/scripts/foo.sh which doesn't exist).

Usage:
    python3 scripts/check_cron_script_paths.py
    python3 scripts/check_cron_script_paths.py --json    # machine-readable
    python3 scripts/check_cron_script_paths.py --strict  # exit 1 if any broken

Exit codes:
    0 — no broken paths detected
    1 — broken paths detected (with --strict)
    2 — jobs.json missing or unreadable

Checks performed:
    1. BROKEN_DOUBLE_PREFIX: script starts with "scripts/" (doubles the path)
    2. ABSOLUTE_PATH: script starts with "/" (rejected by cronjob tool on update)
    3. MISSING_FILE: bare filename that doesn't actually exist on disk
    4. TILDE_FORM: tilde-prefixed path (works, but worth flagging for consistency)
    5. NO_SCRIPT: jobs with no script set (informational)
"""
import argparse
import json
import os
import sys
from pathlib import Path

JOBS_JSON = Path.home() / ".hermes/cron/jobs.json"
SCRIPTS_DIR = Path.home() / ".hermes/scripts"


def check_job(job: dict) -> list[dict]:
    """Return a list of issue dicts for a single job."""
    issues = []
    s = job.get("script")
    job_id = job.get("id", "?")
    name = job.get("name", "?")

    if not s:
        return issues  # no script is fine (pure prompt-driven)

    # 1. Double prefix bug
    if s.startswith("scripts/"):
        bare = s[len("scripts/"):]
        issues.append({
            "severity": "ERROR",
            "code": "BROKEN_DOUBLE_PREFIX",
            "msg": f"script='{s}' doubles the path; scheduler will look for "
                   f"{SCRIPTS_DIR}/{s} (does not exist). "
                   f"Fix: set script='{bare}'",
            "fix": bare,
        })
        return issues  # other checks moot if path is doubled

    # 2. Absolute path (rejected by cronjob tool)
    if s.startswith("/"):
        issues.append({
            "severity": "ERROR",
            "code": "ABSOLUTE_PATH",
            "msg": f"script='{s}' is absolute; cronjob tool rejects this. "
                   f"Use the bare filename instead.",
            "fix": Path(s).name,
        })
        return issues

    # 3. Tilde form (works but inconsistent)
    if s.startswith("~/"):
        bare = s[2:].split("/", 1)[-1] if "/" in s[2:] else s[2:]
        issues.append({
            "severity": "INFO",
            "code": "TILDE_FORM",
            "msg": f"script='{s}' uses tilde form (works, but bare filename is canonical).",
            "fix": bare,
        })
        # Continue checking — the resolved path might still be missing

    # 4. File existence (only for bare filenames and tilde form)
    if s.startswith("~/"):
        resolved = Path.home() / s[2:]
    else:
        resolved = SCRIPTS_DIR / s

    if not resolved.exists():
        issues.append({
            "severity": "ERROR",
            "code": "MISSING_FILE",
            "msg": f"script='{s}' resolves to {resolved} which does not exist.",
            "fix": None,
        })

    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="emit JSON instead of human-readable output")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any ERROR-level issues found")
    ap.add_argument("--jobs-json", type=Path, default=JOBS_JSON, help=f"path to jobs.json (default: {JOBS_JSON})")
    args = ap.parse_args()

    if not args.jobs_json.exists():
        print(f"ERROR: {args.jobs_json} not found", file=sys.stderr)
        return 2

    data = json.loads(args.jobs_json.read_text())
    jobs = data.get("jobs", [])

    results = []
    error_count = 0
    for job in jobs:
        issues = check_job(job)
        if issues:
            results.append({
                "job_id": job.get("id"),
                "name": job.get("name"),
                "script": job.get("script"),
                "issues": issues,
            })
            error_count += sum(1 for i in issues if i["severity"] == "ERROR")

    if args.json:
        print(json.dumps({"total_jobs": len(jobs), "broken_jobs": len(results), "results": results}, indent=2))
    else:
        print(f"Audited {len(jobs)} cron jobs from {args.jobs_json}")
        print(f"Scripts directory: {SCRIPTS_DIR}")
        print()
        if not results:
            print("✓ All cron job `script` fields look healthy.")
        else:
            print(f"Found {len(results)} job(s) with `script` field issues:\n")
            for r in results:
                print(f"  {r['job_id']}  ({r['name']})")
                print(f"    script={r['script']!r}")
                for issue in r["issues"]:
                    print(f"    [{issue['severity']}] {issue['code']}: {issue['msg']}")
                    if issue.get("fix"):
                        print(f"      Suggested fix: script={issue['fix']!r}")
                print()

    if args.strict and error_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
