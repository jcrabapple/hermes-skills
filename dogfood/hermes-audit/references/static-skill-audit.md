# Static Skill Library Audit — Full Command Playbook

Run these commands to systematically audit all SKILL.md files without needing session history. Purely filesystem + content analysis.

## Inventory

```bash
# Active vs archived count
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | wc -l
find ~/.hermes/skills/.archive/ -name 'SKILL.md' | wc -l

# Skills by category (top 20)
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | sed 's|.*/skills/||; s|/[^/]*$||' | sort | uniq -c | sort -rn | head -20

# Skills over 500 lines (context pressure when loaded)
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | while read f; do
  lines=$(wc -l < "$f")
  [ "$lines" -gt 500 ] && echo "$lines $f"
done | sort -rn
```

## Frontmatter Integrity

```bash
# Missing 'name:' field
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | while read f; do
  rel=$(echo "$f" | sed 's|.*/skills/||')
  head -30 "$f" | grep -q '^name:' || echo "MISSING_NAME: $rel"
done

# Missing 'description:' field
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | while read f; do
  rel=$(echo "$f" | sed 's|.*/skills/||')
  head -30 "$f" | grep -q '^description:' || echo "MISSING_DESC: $rel"
done

# Trigger coverage
total=$(find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | wc -l)
with_triggers=$(find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -l '^triggers:' 2>/dev/null | wc -l)
echo "With triggers: $with_triggers / $total"
```

## Linked Files & Directories

```bash
# Skills referencing scripts/references/templates that don't exist on disk
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | while read f; do
  skill_dir=$(dirname "$f")
  skill_rel=$(echo "$skill_dir" | sed 's|.*/skills/||')
  for subdir in references templates scripts assets; do
    if grep -q "$subdir/" "$f" 2>/dev/null && [ ! -d "$skill_dir/$subdir" ]; then
      echo "MISSING_DIR: $skill_rel ($subdir/ referenced but absent)"
    fi
    if [ -d "$skill_dir/$subdir" ] && [ -z "$(find "$skill_dir/$subdir" -type f 2>/dev/null)" ]; then
      echo "EMPTY_DIR: $skill_rel/$subdir/"
    fi
  done
done
```

## Broken Cross-References (related_skills)

```bash
# Build name index from frontmatter
known_names=$(find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -h '^name:' 2>/dev/null | sed 's/name: //' | tr '\n' '|')

# Check each skill's related_skills against the index
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' | while read f; do
  skill_rel=$(echo "$f" | sed 's|.*/skills/||; s|/SKILL.md||')
  related=$(sed -n '/^---$/,/^---$/p' "$f" | grep 'related_skills:' | sed 's/.*\[//; s/\].*//')
  [ -z "$related" ] && continue
  echo "$related" | tr ',' '\n' | tr -d ' "' | while read ref; do
    [ -z "$ref" ] && continue
    echo "$known_names" | grep -q "|$ref|" || echo "BROKEN: $skill_rel -> '$ref'"
  done
done | sort -u
```

Common patterns:
- Path-style refs (`mobile/android-dev`) vs name-style (`android-dev`)
- Archived skill names (`mcporter`, `novel-writing`, `eikon`)
- Tool names masquerading as skills (`claude-code`, `codex`, `browser`)

## Duplicate/Overlapping Skill Detection

Look for clusters by naming pattern:

```bash
# Resume/CV cluster
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -li 'resume\|cv\b' | sed 's|.*/skills/||' | sort

# Android/Mobile cluster
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \

# Research cluster
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | grep -i 'research\|deep-research\|feynman\|valyu\|answer-engine' | sed 's|.*/skills/||' | sort
```

When 4+ skills cover the same domain, read descriptions to check if they're distinct (posting vs admin, build vs design) or if consolidation is warranted.

## Cron Skill References

```bash
python3 << 'PYEOF'
import json, os, glob
with open(os.path.expanduser("~/.hermes/cron/jobs.json")) as f:
    data = json.load(f)
skills_dir = os.path.expanduser("~/.hermes/skills")
all_names = set()
for sf in glob.glob(os.path.join(skills_dir, "**/SKILL.md"), recursive=True):
    if ".archive" in sf: continue
    all_names.add(os.path.basename(os.path.dirname(sf)))
    all_names.add(sf.replace(skills_dir+"/", "").replace("/SKILL.md", ""))
for job in data["jobs"]:
    for s in job.get("skills", []):
        if s not in all_names:
            print(f'MISSING: job="{job["name"]}" -> skill "s}" not found')
    if job.get("last_status") == "error" and job.get("enabled"):
        print(f'ERROR_STILL_ENABLED: "job["name"]}" (id: {job["id"]})')
PYEOF
```

## Stale Product References

```bash
# Old model names
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -l 'gpt-3\.5\|llama-2\b\|mistral-7b\b' 2>/dev/null | sed 's|.*/skills/||'

# Year-specific dates (2023 = likely stale)
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -l '\b2023\b' 2>/dev/null | sed 's|.*/skills/||'

# Platform mismatch (macOS commands on Linux host)
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -l '`brew ' 2>/dev/null | sed 's|.*/skills/||'

# Skills with 'platforms:' tag
find ~/.hermes/skills/ -name 'SKILL.md' | grep -v '.archive/' \
  | xargs grep -l '^platforms:' 2>/dev/null | wc -l
```

## Ghost Skill Detection (dirs removed but still indexed)

When skill directories have been deleted from disk but the skills still appear in `.usage.json` or `skill_view` cache, they're "ghost skills." Detect them:

```bash
# Skills in .usage.json but missing from disk
python3 << 'PYEOF'
import json, os
with open(os.path.expanduser("~/.hermes/skills/.usage.json")) as f:
    usage = json.load(f)
skills_dir = os.path.expanduser("~/.hermes/skills")
for name in usage:
    # Check if any SKILL.md exists with this name
    found = False
    for root, dirs, files in os.walk(skills_dir):
        if ".archive" in root: continue
        if os.path.basename(root) == name and "SKILL.md" in files:
            found = True
            break
    if not found:
        print(f"GHOST: {name} (in .usage.json but no SKILL.md on disk)")
PYEOF
```

Ghost skills are harmless at runtime (they won't be loaded) but waste backup space and confuse audits. Purge their `.usage.json` entries after confirming the directories are intentionally gone.

## Prioritized Output Template

```
## P0 — CRITICAL (will fail)
- Cron job X references nonexistent skill Y
- Cron job X in persistent error state but still enabled

## P1 — HIGH (confused scope)
- N overlapping skills in domain X
- Cron job X references wrong/unrelated skill Y for its task

## P2 — MEDIUM (broken refs)
- N skills reference scripts/ that don't exist on disk
- N broken related_skills cross-references
- Empty linked directories

## P3 — LOW (housekeeping)
- Skills > 500 lines (context pressure)
- No triggers on high-use skills
- Stale model/date references
- macOS-only skills on Linux host
```
