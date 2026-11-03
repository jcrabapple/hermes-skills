#!/usr/bin/env python3
"""Resolve broken wikilinks in the Obsidian vault.

Strategies:
  REMAP  -> retarget the link to the closest existing note (alias keeps display text)
  WIKI   -> convert "Wikipedia: [[X]]" style refs into external markdown links
  URL    -> strip brackets around raw URLs
  unlink -> everything else: drop [[]] syntax, keep the text (topic mentions, "if exists" refs)
  skip   -> image/attachment embeds (files may live on other devices), code fences untouched

Usage: python3 resolve_links.py --dry-run
       python3 resolve_links.py --apply

Rebuild REMAP/WIKI/SPECIAL_PLAIN per vault before running. Verify candidate
remap targets by reading their H1s (near-duplicate notes exist).
"""
import argparse, os, re
from collections import Counter

VAULT = os.environ.get("OBSIDIAN_VAULT_PATH") or os.path.expanduser("~/Documents/Obsidian Vault")
VAULT = VAULT.rstrip("/")
SKIP_DIRS = {".obsidian", ".trash", ".git", ".smtcmp_json_db"}

REMAP = {
    "2026-06-sand-battery-tiktok-research": "2026-06-28-sand-battery-finland-tiktok-research",
    "2026-07-21-arctic-sea-ice-thickening-tiktok-research": "2026-07-02-arctic-sea-ice-rethickening-tiktok-research",
    "2026-06-28-why-men-have-nipples-tiktok-research": "2026-07-11-why-men-have-nipples-evolution-tiktok-research",
    "2026-04-22-solid-state-batteries": "2026-05-01-solid-state-battery-technology-and-the-ev-revolution",
    "AI Detects Alzheimer's from Eye Scans — TikTok Research": "2026-06-28-retinal-ai-alzheimers-tiktok-research",
    "AI detecting Alzheimer's from retinal photographs": "2026-06-28-retinal-ai-alzheimers-tiktok-research",
    "Graphene Real-World Vibranium — TikTok Research": "2026-06-15-graphene-as-real-vibranium",
    "Crow Funerals — TikTok Research": "2026-06-28-crow-funerals-tiktok-research",
    "sperm-whales-and-colossal-squid": "Sperm Whales and Colossal Squid",
    "A Data Center in Every Driveway": "2026-06-03-nvidia-span-pulte-xfra-backyard-data-center",
    "Lanmaoa asiatica - Little People Mushroom": "2026-08-14-lanmaoa-asiatica-little-people-mushroom-tiktok-research",
    "OpenRouter — Enterprise Support Engineer — Interview Prep": "Interview Prep",
    "Clarity/WVU - Shepherd": "Legal Paperwork Before Move-In (WVU)",
    "Apophis 2029": "2026-07-26-apophis-asteroid-2029-tiktok-research",
    "LHS 1140 b atmosphere": "2026-07-26-lhs1140b-exoplanet-atmosphere-tiktok-research",
    "Epigenetics": "2026-05-29-how-epigenetics-explains-why-identical-twins-are-different",
    # hub/index placeholders -> redirect to the folder's MOC
    "Research": "Research MOC",
    "Research Index": "Research MOC",
    "TikTok Research": "Research MOC",
    "TikTok Research Index": "Research MOC",
    "Health Research": "Research MOC",
    "Quantum Computing Research Index": "Research MOC",
    "Time Perception Research Index": "Research MOC",
    "Astronomy Reference": "Research MOC",
    "Blog": "Blog MOC",
    "Blog Posts Index": "Blog MOC",
    "Job Search": "Jobs MOC",
    "Music Discovery Index": "Music Discovery MOC",
    "College Prep": "College Prep MOC",
    "College Prep 2026": "College Prep MOC",
}

WIKI = {
    "Malament–Hogarth spacetime": "https://en.wikipedia.org/wiki/Malament%E2%80%93Hogarth_spacetime",
    "Hypercomputation": "https://en.wikipedia.org/wiki/Hypercomputation",
    "Gravitational time dilation": "https://en.wikipedia.org/wiki/Gravitational_time_dilation",
}

SPECIAL_PLAIN = {
    "144,12,12": "[144,12,12]",
    "https://x.com/lauriewired/status/2044856026403606677": "https://x.com/lauriewired/status/2044856026403606677",
}

EMBED_SKIP = re.compile(r".*\.(jpe?g|png|gif|webp|pdf)$")

def build_inventory():
    """Scan the vault for broken wikilinks (fence-aware, path-aware).

    Returns {target: [(rel_path, is_embed), ...]} for targets that do not
    resolve to any note. Targets with a '/' prefix resolve against full
    vault paths; bare targets against note stems.
    """
    files = {}
    for root, dirs, fnames in os.walk(VAULT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in fnames:
            if n.endswith(".md"):
                files[os.path.join(root, n)] = n[:-3]
    stems = set(files.values())
    inv = {}
    for p, s in files.items():
        text = open(p, encoding="utf-8", errors="ignore").read()
        parts = re.split(r"(```.*?```)", text, flags=re.S)
        body = "".join(parts[::2])
        for mm in re.finditer(r"!?\[\[([^\[\]|#]+)(?:\|[^\[\]]*)?\]\]", body):
            t = mm.group(1).strip()
            base = t.rsplit("/", 1)[1] if "/" in t else t
            is_embed = body[mm.start()] == "!"
            ok = base in stems
            if not ok and "/" in t:
                ok = any(fp.endswith(t + ".md") for fp in files)
            if not ok:
                inv.setdefault(t, []).append((os.path.relpath(p, VAULT), is_embed))
    return inv

def process_file(path, stem, broken_targets, dry_run):
    with open(path, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    # fence-aware: only process text outside ``` fences
    parts = re.split(r"(```.*?```)", text, flags=re.S)
    changes = Counter()
    for i in range(0, len(parts), 2):  # even indices are non-fenced
        seg = parts[i]
        new_seg, n = fix_segment(seg, stem, broken_targets)
        if new_seg != seg:
            parts[i] = new_seg
            changes.update(n)
    if changes:
        new_text = "".join(parts)
        if not dry_run:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)
        return dict(changes)
    return None

def fix_segment(seg, stem, broken_targets):
    counts = Counter()

    def repl(m):
        target = m.group(1).strip()
        alias = m.group(2)
        if target not in broken_targets:
            return m.group(0)  # valid link, leave alone
        display = alias.strip() if alias is not None else target
        if EMBED_SKIP.match(target):
            return m.group(0)
        if target in REMAP:
            new = REMAP[target]
            if new == stem:
                counts["unlink_self"] += 1
                return display
            counts["remap"] += 1
            return f"[[{new}|{display}]]" if display != new else f"[[{new}]]"
        if target in WIKI:
            counts["wiki"] += 1
            return f"[{display}]({WIKI[target]})"
        if target in SPECIAL_PLAIN:
            counts["plain"] += 1
            return SPECIAL_PLAIN[target]
        counts["unlink"] += 1
        return display

    new_seg = re.sub(r"\[\[([^\[\]|#]+)(?:\|([^\[\]]*))?\]\]", repl, seg)
    return new_seg, counts

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--report", action="store_true",
                    help="print broken-link inventory (target, ref count, files) and exit")
    args = ap.parse_args()

    inv = build_inventory()
    if args.report:
        # exclude embed-only targets (attachments live on other devices)
        for t in sorted(inv, key=lambda k: -len(inv[k])):
            refs = [r for r in inv[t] if not r[1]]
            if not refs:
                continue
            files_list = ", ".join(sorted({r[0] for r in refs}))
            print(f"[[{t}]] ({len(refs)} ref) — {files_list}")
        n_refs = sum(len([r for r in v if not r[1]]) for v in inv.values())
        n_tgts = sum(1 for v in inv.values() if any(not r[1] for r in v))
        print(f"total: {n_refs} broken refs, {n_tgts} unique targets")
        raise SystemExit(0)
    targets = set(inv.keys())
    total = Counter()
    per_file = []
    for root, dirs, fnames in os.walk(VAULT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in fnames:
            if not n.endswith(".md"):
                continue
            p = os.path.join(root, n)
            res = process_file(p, n[:-3], targets, not args.apply)
            if res:
                per_file.append((os.path.relpath(p, VAULT), res))
                total.update(res)
    print(f"files changed: {len(per_file)}")
    print(f"actions: {dict(total)}")
    for rel, res in sorted(per_file):
        print(f"  {rel}: {dict(res)}")
    if args.apply:
        print("APPLIED")
    else:
        print("DRY RUN (no writes)")
