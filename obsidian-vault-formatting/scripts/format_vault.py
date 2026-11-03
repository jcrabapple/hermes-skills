#!/usr/bin/env python3
"""Obsidian vault standard-formatting pass.

Stage A: frontmatter (title + folder tags) and H1 on all notes.
Stage B: Related sections (strict title-match wikilinks).
Stage C: MOC per directory.

Usage: python3 format_vault.py --dry-run [--stage A|B|C]
       python3 format_vault.py --apply [--stage A|B|C]
"""
import argparse, os, re, sys, json
from collections import defaultdict

VAULT = os.environ.get("OBSIDIAN_VAULT_PATH") or os.path.expanduser("~/Documents/Obsidian Vault")
VAULT = VAULT.rstrip("/")
SKIP_DIRS = {".obsidian", ".trash", ".git", ".smtcmp_json_db"}

def yaml_quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def dir_tags(rel_dir):
    """Convert folder path into tag list. '.' -> []"""
    tags = []
    if rel_dir == ".":
        return tags
    for part in rel_dir.split("/"):
        t = re.sub(r"[^a-z0-9]+", "-", part.lower()).strip("-")
        if t:
            tags.append(t)
    return tags

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def split_fm(text):
    """Return (fm_block|None, body, fm_start_len). FM block = leading --- ... ---"""
    m = re.match(r"^---[ \t]*\n(.*?)\n---[ \t]*\n?", text, re.S)
    if not m:
        return None, text
    inner = m.group(1)
    # a real frontmatter block has at least one 'key:' line
    if not re.search(r"^[A-Za-z_][\w. -]*:[ \t]*\S", inner, re.M):
        return None, text
    return inner, text[m.end():], m.end()

def parse_tags_from_fm(inner):
    """Return list of existing tag values, or None if no tags key."""
    lines = inner.split("\n")
    tags = None
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^tags:[ \t]*(.*)$", line)
        if not m:
            i += 1
            continue
        val = m.group(1).strip()
        if val.startswith("["):  # inline list
            tags = [t.strip().strip("'\"") for t in val.strip("[]").split(",")]
            tags = [t for t in tags if t]
            i += 1
        else:
            tags = []
            i += 1
            while i < len(lines) and re.match(r"^[ \t]+- ", lines[i]):
                tags.append(lines[i].strip().lstrip("- ").strip().strip("'\""))
                i += 1
        break
    return tags

def build_fm(inner, title, dir_tag_list, add_created=None):
    """Merge title + dir tags into existing FM, return new inner block."""
    existing_tags = parse_tags_from_fm(inner) if inner is not None else None
    new_tags = []
    seen = set()
    if existing_tags is not None:
        for t in existing_tags:
            if t.lower() not in seen:
                new_tags.append(t)
                seen.add(t.lower())
    for t in dir_tag_list:
        if t.lower() not in seen:
            new_tags.append(t)
            seen.add(t.lower())

    # preserve non-tags, non-title lines verbatim
    lines = inner.split("\n") if inner is not None else []
    out = []
    has_title = False
    existing_title_line = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^tags:[ \t]*", line):
            i += 1
            while i < len(lines) and re.match(r"^[ \t]+- ", lines[i]):
                i += 1
            continue
        if re.match(r"^title:[ \t]*", line):
            has_title = True
            existing_title_line = line
            i += 1
            continue
        out.append(line)
        i += 1
    # trim trailing/leading empties of preserved block
    while out and not out[-1].strip():
        out.pop()
    while out and not out[0].strip():
        out.pop(0)

    header = []
    if has_title:
        header.append(existing_title_line)
    else:
        header.append(f"title: {yaml_quote(title)}")
    if new_tags:
        header.append("tags:")
        for t in new_tags:
            header.append(f"  - {t}")
    result = []
    if header:
        result = header
        if out:
            result.append("")
    result += out
    return "\n".join(result)

def ensure_h1(body, title):
    """If first non-empty line isn't an H1 ('# '), prepend one. Return body."""
    stripped = body.lstrip("\n")
    first = stripped.split("\n", 1)[0].strip()
    if first.startswith("# ") or (first.startswith("#") and not first.startswith("##")):
        return body
    h1 = f"# {title}\n\n"
    return h1 + body.lstrip("\n")

ROOT_TAGS = {
    "Concert Photography Camera Research - 2026-05-12": ["photography", "cameras", "research"],
    "Infisical Setup": ["infisical", "hermes", "secrets"],
    "here.now Sites Index": ["here-now", "publishing", "index"],
    "OpenRouter Stripe acquisition": ["openrouter", "stripe", "career"],
}

def iter_notes():
    for root, dirs, files in os.walk(VAULT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for n in sorted(files):
            if n.endswith(".md"):
                p = os.path.join(root, n)
                yield p, os.path.relpath(root, VAULT), n[:-3]

def stage_a(dry_run):
    stats = {"total": 0, "fm_added": 0, "fm_merged": 0, "h1_added": 0, "unchanged": 0}
    for path, rel_dir, title in iter_notes():
        stats["total"] += 1
        with open(path, encoding="utf-8", errors="ignore") as f:
            text = f.read()
        parts = split_fm(text)
        if len(parts) == 3:
            inner, body, _ = parts
        else:
            inner, body = parts
        changed = False
        tags = dir_tags(rel_dir) + ROOT_TAGS.get(title, [])
        if inner is None:
            new_inner = build_fm(None, title, tags)
            old_body = body
            new_body = ensure_h1(body, title)
            new_text = f"---\n{new_inner}\n---\n\n{new_body.lstrip(chr(10))}\n"
            stats["fm_added"] += 1
            if new_body != old_body:
                stats["h1_added"] += 1
            changed = True
        else:
            new_inner = build_fm(inner, title, tags)
            old_body = body
            new_body = ensure_h1(body, title)
            if new_inner != inner:
                stats["fm_merged"] += 1
                changed = True
            if new_body != old_body:
                stats["h1_added"] += 1
                changed = True
            new_text = f"---\n{new_inner}\n---\n\n{new_body.lstrip(chr(10))}\n"
        if changed:
            if not dry_run:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_text)
        else:
            stats["unchanged"] += 1
    print(json.dumps(stats, indent=2))

def stage_b(dry_run):
    notes = {}
    for path, rel_dir, title in iter_notes():
        notes[title] = path
    texts = {s: open(p, encoding="utf-8", errors="ignore").read() for s, p in notes.items()}

    stoplist = {"Home","Notes","General","Index","Uses","Food","Tours","Videos","Breakfast","Coffee",
        "Vault","Jobs","Travel","Code","Health","Ideas","Template","Readme","Changelog","Links",
        "Setup","Config","Main","Data","Test","Tests","About","Contact","Archive","Drafts",
        "Goals","Plan","Plans","Tasks","Resources","Tools","List","Overview","Summary","Guide",
        "Blog","Secrets","Keys","Key","API","Christmas"}
    date_re = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    part_re = re.compile(r"^Part \d+$", re.I)

    def is_distinctive(s):
        if s in stoplist: return False
        if date_re.match(s): return False
        if part_re.match(s): return False
        words = re.findall(r"[A-Za-z0-9]+", s)
        return len(words) >= 2 or len(s) >= 8

    distinctive = {s for s in notes if is_distinctive(s)}
    plan = []
    for stem, text in sorted(texts.items()):
        if re.search(r" MOC( \d+)?$", stem):
            continue  # skip MOC files
        m = re.match(r"^---[ \t]*\n.*?\n---[ \t]*\n?", text, re.S)
        body = text[m.end():] if m else text
        body = re.sub(r"^#\s+.*$", "", body, count=1, flags=re.M)
        if re.search(r"^##\s+Related", body, re.M):
            continue
        linked = set()
        for t in re.findall(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", body):
            t = t.split("#")[0].strip()
            if "/" in t:
                t = t.rsplit("/", 1)[1]
            linked.add(t)
        hits = []
        for other in distinctive:
            if other == stem or other in linked:
                continue
            if re.search(r"\b" + re.escape(other) + r"\b", body):
                hits.append(other)
        hits = sorted(set(hits))
        if hits:
            plan.append((stem, hits))
    if dry_run:
        for stem, hits in plan:
            print(f"{stem} -> {hits}")
        print(f"\n{len(plan)} notes, {sum(len(h) for _, h in plan)} links")
        return
    for stem, hits in plan:
        p = notes[stem]
        with open(p, encoding="utf-8") as f:
            text = f.read()
        lines = text.rstrip("\n").split("\n")
        while lines and not lines[-1].strip():
            lines.pop()
        lines.append("")
        lines.append("## Related")
        lines.append("")
        for h in hits:
            lines.append(f"- [[{h}]]")
        lines.append("")
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print(f"applied {len(plan)} related sections, {sum(len(h) for _, h in plan)} links")

def one_liner(path):
    """First meaningful line after H1, cleaned of md syntax and links."""
    with open(path, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    parts = split_fm(text)
    body = parts[1]
    lines = body.split("\n")
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") or s == "---" or s.startswith(">") or s.startswith("|"):
            continue
        s = re.sub(r"!\[\[.*?\]\]", "", s)
        s = re.sub(r"\[\[([^\]|]+)\|([^\]]*)\]\]", r"\2", s)
        s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        s = s.replace("**", "").replace("`", "").strip()
        s = re.sub(r"^[-*+]\s+", "", s)
        s = s.strip()
        if not s:
            continue
        s = s.strip("*")
        # redact anything that looks like a secret/token
        def redact(m):
            tok = m.group(0)
            if len(tok) > 12:
                return tok[:12] + "•••"
            return "•••"
        s = re.sub(r"(?:sk|ghp|gho|ghs|ghu|AKIA|AIza|xox[baprs]-|pk_live|rk_live)[A-Za-z0-9_-]{6,}", redact, s)
        s = re.sub(r"[A-Za-z0-9+/]{32,}={0,2}", "•••", s)
        s = re.sub(r"=[A-Za-z0-9_\-]{16,}", "=•••", s)
        # license-key style: 3+ dashes between 4+ char alnum segments (date slugs have 2-char segments, unaffected)
        s = re.sub(r"(?:[A-Za-z0-9]{4,}-){3,}[A-Za-z0-9]{4,}", redact, s)
        if len(s) >= 10:
            if len(s) > 110:
                cut = s.rfind(" ", 0, 110)
                s = s[:cut if cut > 60 else 110] + "…"
            return s
        return s
    return ""

MOC_SUBDIR_THRESHOLD = 8  # subdirs with >= this many direct notes get their own MOC

def collect_tree():
    """dir -> {notes: {stem: path}, subdirs: {name: {...}}}"""
    tree = {}
    for path, rel_dir, title in iter_notes():
        node = tree
        if rel_dir != ".":
            for part in rel_dir.split("/"):
                node = node.setdefault("subdirs", {}).setdefault(part, {})
        node.setdefault("notes", {})[title] = path
    return tree

def stage_c(dry_run):
    mocs = []  # (dir_key, file_path, content)

    def rel_join(*parts):
        return "/".join(p for p in parts if p)

    # remove any previously generated MOC files first (all are untracked by git)
    removed = 0
    for root, dirs, fnames in os.walk(VAULT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in fnames:
            if re.search(r" MOC( \d+)?\.md$", n):
                if not dry_run:
                    os.remove(os.path.join(root, n))
                removed += 1

    tree = collect_tree()

    # ---- decide which dirs get their own MOC ----
    moc_dirs = set()

    def compute_moc_dirs(node, dir_key, depth):
        direct = len(node.get("notes", {}))
        subdirs = node.get("subdirs", {})
        has_own = (depth == 1) or (direct >= MOC_SUBDIR_THRESHOLD)
        if has_own and dir_key != ".":
            moc_dirs.add(dir_key)
        for name, sub in subdirs.items():
            compute_moc_dirs(sub, rel_join(dir_key, name) if dir_key != "." else name, depth + 1)

    compute_moc_dirs(tree, ".", 0)

    # ---- compute unique MOC names (basename-based, de-collided) ----
    note_stems = set()
    for path, rel_dir, title in iter_notes():
        if re.search(r" MOC( \d+)?$", title):
            continue
        note_stems.add(title)
    moc_names = {}
    used = set(note_stems)
    for dk in sorted(moc_dirs, key=lambda d: d.count("/")):
        cand = os.path.basename(dk) + " MOC"
        if cand in used:
            cand = " ".join(dk.split("/")) + " MOC"
        if cand in used:  # pathological; suffix
            i = 2
            while f"{cand} {i}" in used:
                i += 1
            cand = f"{cand} {i}"
        moc_names[dk] = cand
        used.add(cand)

    def all_notes_recursive(node, prefix=""):
        """Flatten {full_path: (stem, path)} for a subtree."""
        out = {}
        for stem, p in node.get("notes", {}).items():
            key = f"{prefix}/{stem}" if prefix else stem
            out[key] = (stem, p)
        for name, sub in sorted(node.get("subdirs", {}).items()):
            p2 = f"{prefix}/{name}" if prefix else name
            out.update(all_notes_recursive(sub, p2))
        return out

    def build_entries(node, dir_key):
        entries = []
        subdirs = node.get("subdirs", {})
        for name in sorted(subdirs):
            sub = subdirs[name]
            child_key = rel_join(dir_key, name) if dir_key != "." else name
            if child_key in moc_dirs:
                n = sum(1 for _ in all_notes_recursive(sub).values())
                moc_stem = moc_names[child_key]
                note_word = "note" if n == 1 else "notes"
                entries.append(f"- [[{moc_stem}|{name}]] — {n} {note_word}")
            else:
                for key, (stem, p) in sorted(all_notes_recursive(sub, name).items()):
                    dir_path = key.rsplit("/", 1)[0] if "/" in key else ""
                    desc = one_liner(p)
                    line = f"- [[{stem}]]"
                    if desc:
                        line += f" — {desc}"
                    if dir_path:
                        line += f" · _in {dir_path}_"
                    entries.append(line)
        for stem in sorted(node.get("notes", {})):
            desc = one_liner(node["notes"][stem])
            entries.append(f"- [[{stem}]]" + (f" — {desc}" if desc else ""))
        return entries

    def build(dir_key, node):
        if dir_key == ".":
            title, h1, moc_stem = "Vault MOC", "# Vault MOC", "Vault MOC"
            moc_path = os.path.join(VAULT, "Vault MOC.md")
        else:
            moc_stem = moc_names[dir_key]
            title, h1 = moc_stem, f"# {moc_stem}"
            moc_path = os.path.join(VAULT, dir_key, moc_stem + ".md")
        moc_tags = ["moc"] + dir_tags(dir_key)
        entries = build_entries(node, dir_key)
        body = f"""{h1}

> Map of content for `{dir_key if dir_key != '.' else 'vault root'}`.

## Notes

""" + "\n".join(entries) + "\n"
        fm = f"""---
title: {yaml_quote(title)}
tags:
""" + "".join(f"  - {t}\n" for t in moc_tags) + "---\n\n"
        mocs.append((dir_key, moc_path, fm + body))

    def build_all(node, dir_key):
        if dir_key == "." or dir_key in moc_dirs:
            build(dir_key, node)
        for name, sub in sorted(node.get("subdirs", {}).items()):
            child_key = rel_join(dir_key, name) if dir_key != "." else name
            build_all(sub, child_key)

    build_all(tree, ".")

    if dry_run:
        for dk, p, c in mocs:
            print(f"{p}  ({len(c)}b)")
        return
    for dk, p, c in mocs:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(c)
    print(f"removed {removed} stale MOC files; wrote {len(mocs)} MOCs")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--stage", default="A")
    args = ap.parse_args()
    dry = not args.apply
    {"A": stage_a, "B": stage_b, "C": stage_c}[args.stage](dry)
