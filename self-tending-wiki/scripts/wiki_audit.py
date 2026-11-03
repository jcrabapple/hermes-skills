#!/usr/bin/env python3
"""Read-only audit of a self-tending Markdown vault.

Reports: broken wikilinks, orphan notes (no inbound links), inbox backlog,
near-duplicate titles, oversized notes, and graph totals.

Usage:
    python3 wiki_audit.py --vault "$OBSIDIAN_VAULT_PATH"
    python3 wiki_audit.py --vault PATH --json
    python3 wiki_audit.py --vault PATH --strict   # exit 1 on broken links/orphans

Stdlib only. Read-only: never writes to the vault.
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone

WIKILINK = re.compile(r"\[\[([^\]\|#]+)(?:#[^\]\|]*)?(?:\|[^\]]*)?\]\]")
SKIP_DIRS = {".obsidian", ".trash", ".git", ".stfolder", "node_modules"}
NON_ENTRY_DIRS = {"inbox", "logs", "templates", ".trash"}
DUP_THRESHOLD = 0.86


def norm(text):
    """Lowercase word bag, crudely singularized so plural variants collide."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
                    for w in words)


def similarity(a, b):
    """Cheap token Jaccard; good enough to surface merge candidates."""
    ta, tb = set(a.split()), set(b.split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def collect(vault):
    notes = []
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in files:
            if name.lower().endswith(".md"):
                path = os.path.join(root, name)
                rel = os.path.relpath(path, vault)
                try:
                    with open(path, encoding="utf-8", errors="ignore") as fh:
                        body = fh.read()
                except OSError as exc:
                    print(f"unreadable: {rel} ({exc})", file=sys.stderr)
                    continue
                notes.append({
                    "path": path,
                    "rel": rel,
                    "stem": name[:-3],
                    "dir": rel.split(os.sep)[0].lower(),
                    "body": body,
                    "lines": body.count("\n") + 1,
                    "mtime": os.path.getmtime(path),
                })
    return notes


def audit(vault, inbox="Inbox"):
    notes = collect(vault)
    by_stem = defaultdict(list)
    for note in notes:
        by_stem[note["stem"]].append(note)

    inbound = defaultdict(set)
    broken = []
    for note in notes:
        for raw in WIKILINK.findall(note["body"]):
            target = raw.strip().rstrip("\\")
            hits = by_stem.get(target)
            if not hits:
                # Obsidian resolves by filename anywhere in the vault;
                # also try basename of an explicit path link.
                hits = by_stem.get(os.path.basename(target)[:-3] if target.endswith(".md") else os.path.basename(target))
            if not hits:
                broken.append({"note": note["rel"], "target": target})
                continue
            for hit in hits:
                if hit["path"] != note["path"]:
                    inbound[hit["path"]].add(note["path"])

    entries = [n for n in notes if n["dir"] not in NON_ENTRY_DIRS]
    orphans = [n["rel"] for n in entries if not inbound.get(n["path"])]

    inbox_dir = os.path.join(vault, inbox)
    backlog = []
    now = datetime.now(timezone.utc).timestamp()
    if os.path.isdir(inbox_dir):
        for root, dirs, files in os.walk(inbox_dir):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in files:
                if name.lower().endswith(".md"):
                    path = os.path.join(root, name)
                    age_days = (now - os.path.getmtime(path)) / 86400
                    backlog.append({"note": os.path.relpath(path, vault), "age_days": round(age_days, 1)})
        backlog.sort(key=lambda item: item["age_days"], reverse=True)

    dups = []
    for i, a in enumerate(entries):
        for b in entries[i + 1:]:
            score = similarity(norm(a["stem"]), norm(b["stem"]))
            if score >= DUP_THRESHOLD:
                dups.append({"a": a["rel"], "b": b["rel"], "score": round(score, 2)})

    large = [{"note": n["rel"], "lines": n["lines"]} for n in sorted(entries, key=lambda n: -n["lines"]) if n["lines"] > 200][:10]

    inbound_counts = {n["rel"]: len(inbound.get(n["path"], ())) for n in entries}
    hubs = sorted(inbound_counts.items(), key=lambda kv: -kv[1])[:5]

    return {
        "vault": vault,
        "notes": len(notes),
        "entries": len(entries),
        "links": sum(len(WIKILINK.findall(n["body"])) for n in notes),
        "broken_links": broken,
        "orphans": sorted(orphans),
        "inbox_backlog": backlog,
        "duplicate_candidates": dups,
        "large_notes": large,
        "top_linked": [{"note": k, "inbound": v} for k, v in hubs],
    }


def render(report):
    out = []
    out.append(f"Vault: {report['vault']}")
    out.append(f"Notes: {report['notes']}  Entries: {report['entries']}  Wikilinks: {report['links']}")
    out.append("")

    def section(title, rows, fmt):
        out.append(f"{title} ({len(rows)})")
        out.extend(fmt(r) for r in rows[:20])
        if not rows:
            out.append("  ok")
        out.append("")

    section("Broken wikilinks", report["broken_links"],
            lambda r: f"  {r['note']} -> [[{r['target']}]]")
    section("Orphan entries (no inbound links)", report["orphans"], lambda r: f"  {r}")
    section("Inbox backlog", report["inbox_backlog"],
            lambda r: f"  {r['note']} ({r['age_days']}d old)")
    section("Duplicate title candidates", report["duplicate_candidates"],
            lambda r: f"  {r['a']}  ~  {r['b']}  ({r['score']})")
    section("Large entries (>200 lines)", report["large_notes"],
            lambda r: f"  {r['note']} ({r['lines']} lines)")

    out.append("Top linked entries")
    for hub in report["top_linked"]:
        out.append(f"  {hub['inbound']:>3}  {hub['note']}")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit a self-tending Markdown vault (read-only).")
    parser.add_argument("--vault", default=os.environ.get("OBSIDIAN_VAULT_PATH"),
                        help="Vault root (default: $OBSIDIAN_VAULT_PATH)")
    parser.add_argument("--inbox", default="Inbox", help="Inbox folder name relative to vault (default: Inbox)")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    parser.add_argument("--strict", action="store_true",
                        help="Exit 1 if there are broken links, orphan entries, or inbox backlog")
    args = parser.parse_args(argv)

    vault = os.path.expanduser(args.vault.rstrip("/")) if args.vault else None
    if not vault or not os.path.isdir(vault):
        print(f"vault not found: {vault!r}", file=sys.stderr)
        return 2

    report = audit(vault, args.inbox)
    print(json.dumps(report, indent=2) if args.json else render(report))

    if args.strict and (report["broken_links"] or report["orphans"] or report["inbox_backlog"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
