#!/usr/bin/env python3
"""Scan all cron jobs for broken skill references in `skill` and `skills` fields.

A "broken skill reference" is an entry that LOOKS like a skill name but
no SKILL.md exists at ~/.hermes/skills/<name>/SKILL.md. The cron runner
silently skips these with a per-run warning, so they can persist for
weeks/months undetected — especially on jobs with deliver="local" that
nobody reads the output of.

Related: cron-debugging SKILL.md, section 28
("Broken Skill Reference — Silently Skipped With Per-Run Warning").

Usage:
    python3 check_broken_skill_refs.py            # human-readable
    python3 check_broken_skill_refs.py --json     # machine-readable
    python3 check_broken_skill_refs.py --fix      # also remove the
                                                    broken entries
                                                    (asks before writing)

Exit codes:
    0 — no broken references found
    1 — broken references found (or fix applied with remaining issues)
    2 — jobs.json could not be read
"""

import argparse
import json
import os
import sys
from pathlib import Path

JOBS_PATH = Path.home() / ".hermes" / "cron" / "jobs.json"
SKILLS_DIR = Path.home() / ".hermes" / "skills"


def find_broken_refs(jobs_data):
    """Return list of (job_id, job_name, ref_kind, ref_value) tuples for
    every broken skill reference. `ref_kind` is 'skill' or 'skills'."""
    broken = []
    for j in jobs_data.get("jobs", []):
        job_id = j.get("id", "?")
        job_name = j.get("name", "?")

        # Single 'skill' field
        s = j.get("skill")
        if s and not (SKILLS_DIR / s / "SKILL.md").is_file():
            broken.append((job_id, job_name, "skill", s))

        # 'skills' array
        for s in (j.get("skills") or []):
            if s and not (SKILLS_DIR / s / "SKILL.md").is_file():
                broken.append((job_id, job_name, "skills", s))

    return broken


def remove_broken_refs(jobs_data, broken):
    """Return a new jobs_data dict with broken references removed.

    For 'skill' field, sets to None. For 'skills' field, removes the
    entry from the array. NEVER writes to disk — caller decides.
    """
    by_job = {}
    for job_id, _, ref_kind, ref_value in broken:
        by_job.setdefault(job_id, {"skill": [], "skills": []})
        by_job[job_id][ref_kind].append(ref_value)

    new_data = json.loads(json.dumps(jobs_data))  # deep copy
    for j in new_data.get("jobs", []):
        jid = j.get("id")
        if jid not in by_job:
            continue
        if j.get("skill") in by_job[jid]["skill"]:
            j["skill"] = None
        if j.get("skills"):
            j["skills"] = [
                s for s in j["skills"]
                if s not in by_job[jid]["skills"]
            ]
    return new_data


def main():
    ap = argparse.ArgumentParser(
        description="Find broken skill references in cron jobs."
    )
    ap.add_argument(
        "--json", action="store_true",
        help="Output machine-readable JSON."
    )
    ap.add_argument(
        "--fix", action="store_true",
        help="Interactively remove broken references from jobs.json."
    )
    args = ap.parse_args()

    if not JOBS_PATH.is_file():
        print(f"ERROR: {JOBS_PATH} not found.", file=sys.stderr)
        return 2

    try:
        jobs_data = json.loads(JOBS_PATH.read_text())
    except json.JSONDecodeError as e:
        print(f"ERROR: {JOBS_PATH} is not valid JSON: {e}", file=sys.stderr)
        return 2

    broken = find_broken_refs(jobs_data)

    if args.json:
        out = [
            {
                "job_id": jid,
                "job_name": jname,
                "field": kind,
                "value": val,
            }
            for jid, jname, kind, val in broken
        ]
        print(json.dumps(out, indent=2))
        return 1 if out else 0

    if not broken:
        print(f"OK: all skill references in {JOBS_PATH} resolve to "
              f"existing SKILL.md files.")
        return 0

    print(f"Found {len(broken)} broken skill reference(s):\n")
    by_job = {}
    for jid, jname, kind, val in broken:
        by_job.setdefault(jid, []).append((jname, kind, val))

    for jid, entries in by_job.items():
        jname = entries[0][0]
        print(f"  {jid}  ({jname})")
        for _, kind, val in entries:
            print(f"    {kind}: {val!r}  →  {SKILLS_DIR / val / 'SKILL.md'} (MISSING)")
        print()

    if args.fix:
        # Use sys.stdin for the prompt so it works in non-TTY contexts
        # (cron, etc.) — but auto-skip if not a tty.
        if not sys.stdin.isatty():
            print("ERROR: --fix requires a TTY. Re-run interactively.", file=sys.stderr)
            return 1
        resp = input(
            f"Remove {len(broken)} broken reference(s) from jobs.json? [y/N] "
        ).strip().lower()
        if resp == "y":
            new_data = remove_broken_refs(jobs_data, broken)
            # Backup
            backup = JOBS_PATH.with_suffix(".json.bak")
            backup.write_text(JOBS_PATH.read_text())
            JOBS_PATH.write_text(json.dumps(new_data, indent=2))
            print(f"OK: removed broken refs. Backup: {backup}")
            print("    Tip: run `hermes cron list` to confirm, then "
                  "trigger a manual run on each fixed job.")
            return 0
        else:
            print("Aborted. No changes written.")
            return 1

    print(
        "Run with --fix to remove these references. This sets broken\n"
        "`skill` fields to null and removes broken entries from `skills`\n"
        "arrays. A backup of jobs.json is written as jobs.json.bak before\n"
        "any modification."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
