# Silent Pipeline Failure — May 22, 2026 Recovery

## Incident

The blog pipeline (two cron jobs: research at 10am, publish at 10:15am) silently failed on May 22, 2026.

**Symptom:** `last_status: "ok"` for both jobs, but no new post on prose.sh. The May 20 rewilding post was republished as a duplicate.

**Root causes:**
1. Research job: model invoked web_search but produced zero response text. Cron marked it "ok" because no exception was raised.
2. Publishing job: prompt contained a fallback instruction ("use the most recent available research file"). It found the May 20 rewilding research and overwrote the live blog with duplicate content.
3. State files (`recent_topics.txt`, `published_slugs.txt`) corrupted with `1|1|` double-numbering and blank lines from poorly written terminal scripts.

## Recovery Steps Performed

### 1. Rebuild state files from live data
- Fetched prose.sh main page HTML for all live slugs
- Cross-referenced with Obsidian Research/ filenames and mtimes
- Rebuilt `published_slugs.txt` and `recent_topics.txt` cleanly

### 2. Create deterministic pre-run script
- `scripts/weekly_blog_topic_picker.py` — fetches slugs, reads pool, picks unused topic, checks if today's research file exists
- Output: `Topic: X\nPredicted slug: Y\nToday's research exists: True|False`
- Jobs gate on this output and emit `[SILENT]` when there's nothing to do

### 3. Lock down cron prompts
- **Research job:** If research exists → `[SILENT]`. No fallback. No `execute_code`.
- **Publishing job:** If research does not exist → `[SILENT]`. No fallback to older files. No `execute_code`.
- Both jobs updated with `script: weekly_blog_topic_picker.py` and strict gate rules.

### 4. Manual post for the day
- Picked fresh topic: "The Science of Venom and Its Medical Applications"
- Researched, wrote 600-word post, generated header image
- Rsynced to prose.sh, verified live URL
- Updated state files with clean single-line append

## Key Lesson

Never trust `last_status: "ok"` for multi-step cron pipelines. Always use a pre-run script to deterministically verify state before the LLM runs, and always gate with `[SILENT]` instead of falling back to stale data.
