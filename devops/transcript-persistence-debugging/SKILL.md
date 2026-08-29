---
name: transcript-persistence-debugging
description: Use when diagnosing transcript lag or FTS history warnings.
---

# Transcript Persistence & FTS5 History Debugging

Guide for investigating and resolving session transcript persistence warnings, FTS5 message store lag, and disk vs memory message count mismatches in Hermes Agent.

## When to Use

Use this skill when:
- Health reports flag `Persisted transcript lagged live cached history for session... (disk=X, memory=Y)`.
- Logs warn about `possible FTS write corruption` or `transcript lag`.
- A session's message count on disk (SQLite/FTS5) does not match in-memory message history.
- You need to determine whether a disk-memory gap represents real data loss or a false positive.

## Rapid Diagnostic Flow

### 1. Extract the Message Count Gap
Search `errors.log` for the warning and calculate the deficit (`memory - disk`):
```bash
grep "disk=.*memory=" ~/.hermes/logs/errors.log | grep "<session_id>" | sed 's/.*disk=\([0-9]*\), memory=\([0-9]*\).*/\1 \2/' | awk '{print "disk="$1, "memory="$2, "gap="$2-$1}'
```

- **Gap = 1 to 4 (most commonly 2)**: Strong signal of **ephemeral scaffolding false positives** (see below).
- **Gap > 10 or growing continuously every turn**: Signal of genuine persistence failure or SQLite write lock contention.

### 2. Check for Model Recovery Events
Look in `agent.log` for internal loop recovery mechanisms during that session:
```bash
grep "<session_id>" ~/.hermes/logs/agent.log | grep -E "Empty response after tool calls|Thinking-only|dropped.tool.call|nudging model"
```

If these logs appear near the timestamps of the warnings, the gap is caused by ephemeral scaffolding.

---

## Root Cause Analysis: Ephemeral Scaffolding (False Positive)

### How Ephemeral Messages Work
When an LLM returns an empty response after tool execution or drops tool calls, Hermes Agent executes an internal recovery loop (`agent/conversation_loop.py`). It appends synthetic messages to drive the model forward:
1. An empty assistant message (`_empty_recovery_synthetic = True` or `_dropped_toolcall_nudge = True`)
2. A synthetic user nudge instructing the model to continue

These messages are added to `_session_messages` in memory.

### Why the Gap Occurs
1. **Skipped on Disk**: `_flush_messages_to_session_db_unlocked()` checks `_is_ephemeral_scaffolding()` (`run_agent.py`). Messages marked with `_EPHEMERAL_SCAFFOLDING_FLAGS` are **intentionally excluded** from SQLite and FTS5 persistence to prevent replaying internal recovery instructions on session resume.
2. **Retained in Memory**: When the model recovers and completes the turn, the trailing ephemeral messages are cleared, but any ephemeral messages in the **middle** of the loop remain in `_session_messages`.
3. **The Guard Triggers**: In `gateway/run.py`, `_select_cached_agent_history()` compares `len(live_history)` against `len(persisted_history)`. Because `live_history` contains the non-persisted ephemeral messages, `len(live_history) > len(persisted_history)`, triggering a "possible FTS write corruption" warning even though persistence worked perfectly.

---

## Differentiating False Positives from Real FTS Corruption

| Feature | Ephemeral Scaffolding (False Positive) | Genuine FTS Write Corruption |
|---|---|---|
| **Gap size** | Small (1–4 messages, usually 2 per recovery event) | Large or matching total unpersisted turns |
| **Log correlation** | Preceded by `Empty response after tool calls` or nudge logs | Accompanied by SQLite `database is locked` or IO errors |
| **Data loss on restart** | None (only internal retry prompts omitted) | Recent user/assistant messages missing on resume |
| **FTS Integrity** | `PRAGMA integrity_check` on `state.db` passes | FTS index corrupt or out of sync with `messages` table |

---

## Recovery & Repair Workflows

### SQLite / FTS5 Corruption Recovery (`database disk image is malformed`)

When `state.db` triggers "database disk image is malformed" errors (often in shadow tables like `messages_fts` or `messages_fts_trigram`):

1. **Verify underlying data integrity:**
   Check if the underlying canonical tables (`sessions`, `messages`) are readable even if FTS index PRAGMAs fail:
   ```bash
   python3 -c "import sqlite3; db=sqlite3.connect('~/.hermes/state.db'); print(db.execute('SELECT COUNT(*) FROM sessions').fetchone(), db.execute('SELECT COUNT(*) FROM messages').fetchone())"
   ```

2. **Run built-in repair first:**
   ```bash
   hermes sessions repair
   ```
   This attempts schema repair, B-tree reindexing, and dropping/rebuilding FTS virtual tables.

3. **Offline Recovery if repair fails:**
   If `hermes sessions repair` fails due to deeply corrupted B-tree pages preventing schema operations:
   ```bash
   # Inspect source without modifying it
   hermes sessions recover --source ~/.hermes/state.db --inspect-only

   # Rebuild into a clean new database
   hermes sessions recover --source ~/.hermes/state.db --output ~/.hermes/recovered-state.db
   ```
   *Note: For large state databases (20k+ sessions, 150k+ messages), recovery re-indexes all FTS tables and may take several minutes. Run long recovery jobs in the background or with extended timeouts.*

4. **Rescuing Post-Backup / Unrecovered Messages (Row-by-Row Extraction):**
   If `hermes sessions recover` drops messages on corrupt pages, or if merging messages written after a backup:
   ```python
   import sqlite3
   live = sqlite3.connect('~/.hermes/state.db')
   rec = sqlite3.connect('~/.hermes/recovered-state.db')
   rec_cur = rec.cursor()
   
   # Extract readable rows individually by ID range to bypass bad pages
   for mid in range(last_recovered_id + 1, max_live_id + 1):
       try:
           live_cur.execute('SELECT * FROM messages WHERE id = ?', (mid,))
           row = live_cur.fetchone()
           if row:
               rec_cur.execute('INSERT OR IGNORE INTO messages VALUES (...)', row)
       except sqlite3.DatabaseError:
           continue  # Skip unreadable corrupt page
   rec.commit()
   ```

5. **Verify and Swap:**
   ```bash
   # Verify counts and integrity in recovered database
   python3 -c "import sqlite3; db=sqlite3.connect('~/.hermes/recovered-state.db'); print(db.execute('SELECT COUNT(*) FROM sessions').fetchone(), db.execute('SELECT COUNT(*) FROM messages').fetchone()); print(db.execute('PRAGMA integrity_check').fetchone())"

   # Replace malformed DB
   mv ~/.hermes/state.db ~/.hermes/state.db.corrupted-$(date +%Y%m%d_%H%M%S)
   mv ~/.hermes/recovered-state.db ~/.hermes/state.db
   ```

> **Pitfall (Gateway Self-Restart):** An agent running inside `hermes-gateway` cannot run `systemctl --user restart hermes-gateway` or `hermes gateway restart` directly — process guards block self-termination to prevent orphans. The DB file swap and gateway restart must be executed outside the agent session or scheduled asynchronously.


## Code-Level Remediation Guidance

To eliminate the false positive warning in Hermes Agent source:

In `gateway/run.py` (`_select_cached_agent_history`), filter out ephemeral scaffolding before comparing history lengths:

```python
if isinstance(live_history, list):
    # Exclude ephemeral scaffolding that is intentionally not written to disk
    durable_live = [
        m for m in live_history 
        if isinstance(m, dict) and not _is_ephemeral_scaffolding(m)
    ]
    if len(durable_live) > len(persisted_history):
        logger.warning(...)
        return list(live_history)
```
