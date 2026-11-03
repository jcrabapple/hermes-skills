# Mnemosyne Schema & Tool Reference

## Core SQLite Database
Location: `~/.hermes/mnemosyne/data/mnemosyne.db`

### Triples Schema
Used for structured graph-like assertions `(subject, predicate, object)`:
```sql
CREATE TABLE triples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    predicate TEXT NOT NULL,
    object TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_until TEXT,
    source TEXT,
    confidence REAL DEFAULT 1.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_triples_subject ON triples(subject);
CREATE INDEX idx_triples_predicate ON triples(predicate);
CREATE INDEX idx_triples_object ON triples(object);
CREATE INDEX idx_triples_valid_from ON triples(valid_from);
```

### Environment Variables & Diagnostics
- `MNEMOSYNE_RECALL_DIAGNOSTICS=1`: Enforce this in `~/.hermes/.env` to include score breakdowns (`dense_score`, `fts_score`, `hybrid_rank`) in recall output for full transparency into vector vs FTS matching.

### Emergency Direct SQLite Fallback
If tool calls fail due to SQLite WAL locks (`database is locked`):
1. Verify database state with `sqlite3 ~/.hermes/mnemosyne/data/mnemosyne.db ".tables"`.
2. Perform direct SQL inserts if gateway tools are unresponsive, ensuring `valid_from` uses ISO 8601 UTC timestamps (e.g., `date -u +%Y-%m-%dT%H:%M:%S`).
3. Note that gateway restart cannot be issued from within the gateway session process — ask the user or run externally.

### Mnemosyne Cron Sleep Pattern
When scheduling a weekly/periodic consolidation cron job:
- **Action**: Call `mnemosyne_sleep(all_sessions=True)` or equivalent script.
- **Frequency**: E.g., Weekly off-peak (Sundays 04:00 AM local time).
- **Delivery**: Local delivery (`deliver="local"`) to avoid unnecessary platform notifications.

### Verification & Edge-Cache Pitfall
When verifying page accuracy or decommissioned services (e.g., confirming Hindsight references are completely replaced by Mnemosyne across live pages):
- `web_extract` or plain `curl` without headers may return edge-cached HTML from Cloudflare/CDNs.
- Always use cache-busting headers (`curl -H "Cache-Control: no-cache" ...`) or append a unique timestamp parameter `?v=$(date +%s)` when reading live sites to verify changes.
- Ensure old skill directories for decommissioned services are deleted from disk so skill counts (`hermes skills list`) match published overviews.

