---
name: mnemosyne-memory-management
description: >-
  Manage, populate, migrate, and consolidate vector-backed memories using Mnemosyne v3.14.0+. Covers Hindsight imports, seeding canonical facts, sleep consolidation cycles, and verifying hybrid recall.
tags: ["mnemosyne", "memory", "vector-db", "migration", "canonical-facts"]
---

# Mnemosyne Vector Memory Management

Mnemosyne is the local vector-backed memory system for Hermes Agent. It replaces legacy text memory and external services like Hindsight with a multi-layered local database (`~/.hermes/mnemosyne/data/mnemosyne.db`) backed by embeddings (`BAAI/bge-small-en-v1.5` or similar).

## Memory Layers

1. **Working Memory**: Raw incoming facts/memories (`mnemosyne_remember`, `mnemosyne_batch`).
2. **Episodic Summaries**: Consolidated, quantized (`int8`) vector embeddings produced during sleep cycles (`mnemosyne_sleep`).
3. **Canonical Facts**: Single-source-of-truth key-value slots for identity and user preferences (`mnemosyne_remember_canonical`, `mnemosyne_recall_canonical`).
4. **Hindsight / External Imports**: Native migration path for legacy providers (`mnemosyne_import`).

## Workflows

For detailed schema definitions, triple relations, and environment variables, see `references/mnemosyne-tools-and-schema.md`.

### 1. Migrating from Hindsight

To pull historical memories from a running Hindsight container:
1. Verify Hindsight is active (`curl -s http://127.0.0.1:8888/health`).
2. Run `mnemosyne_import`:
   ```python
   mnemosyne_import(
       provider="hindsight",
       base_url="http://127.0.0.1:8888",
       api_key="local"  # Dummy key for local unauthenticated instances
   )
   ```

### 2. Seeding Canonical Facts

Canonical facts store durable identity and preference facts in single-value slots per owner:
```python
# Identity slots
mnemosyne_remember_canonical(name="email", category="identity", body="you@example.com")
mnemosyne_remember_canonical(name="location", category="identity", body="Winchester, VA, USA (ET)")
mnemosyne_remember_canonical(name="mastodon", category="identity", body="@you@example.community")

# Preference slots
mnemosyne_remember_canonical(name="music", category="preference", body="Post-hardcore, metalcore, alt-rock, prog-metal")
```

### 3. Consolidation, Sleep Cycle & Automated Cron Maintenance

Fresh working memories stay unconsolidated until aged out or manually forced:
- Normal sleep: `mnemosyne_sleep()` (consolidates memories older than age threshold).
- Forced sleep (after migration/batch import): `mnemosyne_sleep(force=true)`.

Forced consolidation converts working memory entries into quantized (`int8`) vector embeddings for dense semantic retrieval.

#### Automated Cron Jobs
To maintain Mnemosyne freshness and vector consolidation autonomously:
1. **Daily Session Sync (`40 3 * * *`)**: Cron agent scans `session_search` over the last 24h and calls the `memory` tool (backed by Mnemosyne provider) to extract durable user preferences and environment/project conventions into `canonical_facts` / `working_memory`.
2. **Weekly Sleep Consolidation (`17 4 * * 0`)**: Cron agent runs weekly `mnemosyne_sleep()` to consolidate aged working memories into episodic vector embeddings.
3. **Cron Tooling Note**: In cron jobs, restrict toolsets (`session_search`, `memory`, `skills`) and use the standard `memory` tool — when `provider: mnemosyne` is active in Hermes config, standard `memory` calls route directly into Mnemosyne database tables.

### 4. LLM Integration & Host Auxiliary Routing

Core Mnemosyne operations (storage, BAAI/bge-small-en-v1.5 vector embeddings via fastembed/ONNX, FTS5 hybrid recall, canonical facts) require **zero LLM**. An LLM is strictly optional and only used for two operations:
1. **Episodic Summaries**: Writing abstractive summaries during `mnemosyne_sleep()`. Without an LLM, memories consolidate verbatim (content truncated and marked degraded, no data loss).
2. **Structured Fact Extraction**: Processing `extract=True` on `mnemosyne_remember` / `mnemosyne_batch`.

#### Enabling Host LLM Integration via Hermes Aux Model
To enable LLM-backed summaries without separate API keys or local GGUF models:
1. Set `MNEMOSYNE_HOST_LLM_ENABLED=true` in `~/.hermes/.env`.
2. Restart the gateway (`systemctl --user restart hermes-gateway`).
3. On session init, `mnemosyne_hermes` registers `HermesAuxLLMBackend`, routing Mnemosyne LLM requests to Hermes' `auxiliary.compression` model (e.g. `google/gemini-3.6-flash`).
4. Verification helper:
   ```python
   from mnemosyne_hermes.hermes_llm_adapter import register_hermes_host_llm
   from mnemosyne.core.local_llm import _host_backend_will_handle_call
   register_hermes_host_llm()
   print(_host_backend_will_handle_call())  # True when MNEMOSYNE_HOST_LLM_ENABLED=true
   ```

### 5. Hybrid Search Verification

Verify both dense vector score and BM25/keyword keyword matching:
```python
mnemosyne_recall(query="where is the vinyl catalog deployed", limit=3)
```
Check that results return scores showing vector (`dense_score`) and FTS (`fts_score`) matches.

### 5. Memory Hygiene & Secret Audits

Mnemosyne includes a hygiene engine (`mnemosyne.core.hygiene`) that scans `working_memory`, `memories`, and `episodic_memory` for noise and potential secrets.

- **Diagnostics / Scan**: Running `mnemosyne_diagnose()` or `mnemosyne.core.hygiene.audit_noise(db_path)` checks stored memories against noise and secret heuristics.
- **Secret Flags**: Uses `mnemosyne.core.filters.detect_secrets()` to detect patterns like `secret_assignment` (`(?i)(api[_-]?key|secret|token|password)[:=]\S+`).
- **Suggested Actions**: Secret matches are assigned `action="flag"`. They are flagged for review and **never auto-deleted** by automated cleanup (`clean_noise()`).
- **False Positives**: Descriptive notes like `Token:Infisical` or `key: value` descriptions (e.g. noting where a credential lives rather than storing the value itself) will trigger `secret_assignment`. These cosmetic flags are non-destructive.

## Pitfalls & Quirk Warnings

- **Hermes runs from the pm managed environment, not the legacy venv.** Every entry point (`hermes_bootstrap.py`) re-execs into the active environment under `~/.hermes/installs/<install-id>/environments/<hash>/venv/` (recorded in `facts.json`) — even a service that runs `venv/bin/hermes` from the legacy checkout. Furthermore, upstream `mnemosyne-memory` (`4.0.0b3`/`4.0.0b4`) caps `onnxruntime<1.29` in its `[embeddings]` extra while Hermes core locks `onnxruntime==1.29.0` (required by `kittentts==0.8.1`), so a direct catalog install (`hermes plugins install mnemosyne`) fails `uv lock`. To keep `uv lock` clean while keeping Mnemosyne installed:
  1. `~/.hermes/plugins/mnemosyne/plugin.yaml` (and `profiles/voice/plugins/mnemosyne/plugin.yaml`) sets `python_runtime: external` so PM excludes it from workspace lock resolution.
  2. `~bin/ensure-mnemosyne.sh` (`ExecStartPre` on `hermes-gateway`, `hermes-dashboard`, `hermes-webui`) reads every `~/.hermes/installs/*/facts.json` to find the active PM venv, verifies both `import mnemosyne_hermes` and `MnemosyneMemoryProvider()` instantiation, and installs `mnemosyne-hermes==0.7.3` + `mnemosyne-memory[embeddings]==4.0.0b3` via `uv pip install --prerelease=allow --override` (overriding `onnxruntime>=1.21.0` so `onnxruntime==1.29.0` stays untouched).
  3. **Do not upgrade to `mnemosyne-hermes==0.7.4` (`mnemosyne-memory==4.0.0b4`) yet:** `0.7.4` replaced `self._beam` with a property whose setter calls `_write_slot()`, which checks `_p1b_current_key()` (`get_hermes_home()`); because `get_hermes_home()` is non-None at startup, `self._beam = None` on the first line of `MnemosyneMemoryProvider.__init__()` raises `RuntimeError: Mnemosyne: no binding for the current home` before `initialize()` is ever called. Both `ensure-mnemosyne.sh` and `~/.hermes/scripts/mnemosyne_self_update.py` pin `0.7.3` / `4.0.0b3`.
- **Import-order quirk when testing the bridge manually.** Loading the legacy bridge (`~/.hermes/plugins/mnemosyne/__init__.py`) as the FIRST import of mnemosyne_hermes triggers a circular import (`cannot import name 'MnemosyneMemoryProvider' from partially initialized module`): provider instantiates but `is_available()` returns False. Real processes are unaffected — Hermes imports the package fully at startup via the entry point (`hermes_agent.plugins` → `mnemosyne_hermes:register`) before agent_init loads the provider. When testing load paths manually, import `mnemosyne_hermes` first, then call `load_memory_provider('mnemosyne')`.
- **Never batch parallel Mnemosyne write calls.** Firing multiple `mnemosyne_triple_add` / `mnemosyne_remember` / other write tools in one parallel batch races the SQLite WAL lock — all but the first fail with `database is locked`, and the lock can persist (held by the hermes gateway process) so that even direct `sqlite3` writes fail afterward. Always run Mnemosyne writes serially, one tool call per turn segment. If the lock gets stuck, the only fix is a gateway restart (`hermes gateway restart` from a shell OUTSIDE the gateway — see next pitfall).
- **Memory tool retry loop on full capacity.** When memory is at ~100% capacity, retrying `memory(action='replace')` with progressively shorter text fails repeatedly (the tool returns "Memory consolidation failed N times" after 3-5 attempts). Before retrying, free space by removing stale entries (`memory(operations=[{"action": "remove", "old_text": "..."}])`) or consolidating multiple entries into one. A single remove operation before the replace saves 5+ tool calls. The capacity level is visible in the MEMORY section header of the system prompt (e.g. "[96% — 3,850/4,000 chars]").
- **A batch with an incomplete op is rejected whole, and resending it identically is a loop.** `memory(operations=[...])` is all-or-nothing: one op missing its fields fails the entire batch with `Operation 1 (patch): old_text is required` and nothing is applied. Near capacity this failure is easy to misread as "the store is full, shorten it" — it is not. The tell is the usage line coming back unchanged at ~99% on every attempt. Emit every op complete (`patch` needs both `old_text` and `new_text`; `add` needs `content`; `remove` needs `old_text`) and start the batch with a `remove` that frees real space. Never resend an identical batch after a failure: the third identical call earns a `repeated_exact_failure_warning`.
- **Gateway restart is blocked from inside a gateway session.** `systemctl --user restart hermes-gateway` from an agent terminal call fails with "cannot restart or stop the gateway from inside the gateway process" — and the entire compound command is aborted before ANY of it runs (even unrelated `echo >> file` lines earlier in the same command). Split file edits and restart attempts into separate terminal calls, and ask the user to run the restart from their own shell.
- **Episodic Memory Updates**: The `mnemosyne_update` tool only targets `working_memory`. Attempting to update consolidated `episodic_memory` rows via `mnemosyne_update` will return `status: not_found`. Consolidated episodic rows are managed during sleep cycles (`mnemosyne_sleep`).
- **Tool surface is allowlisted (2026-10-11).** `memory.mnemosyne.tools` in config.yaml limits which Mnemosyne tools reach the model (omitted = all 40, ~31 KB of schema on EVERY main-agent API call; memory-provider tools never defer behind tool_search). The kept 24 cover everything the provider's system-prompt block names (remember/recall/canonical/triple/graph/validate/invalidate/update/forget/scratchpad/shared_remember+recall) plus `task_progress`, `batch`, `get`, and `sleep`+`stats` (the Weekly Sleep Consolidation cron job calls both). Dropped: remember_media, import, export, persona_*, model_card, model_refresh, diagnose, recall_diagnostics, apply_pending, sync_*, shared_forget, shared_stats, resolve_conflicts. For those, use the `mnemosyne` CLI or Python API from a terminal, or temporarily add the name back to the list (unknown names fail loudly at startup, so typos surface). Before adding a cron job or skill step that calls a Mnemosyne tool, confirm it is on the list.
- **`vec store predates the normalized-format marker` warning is not worth a live reindex.** Benchmarked 2026-10-11 on a `.backup` copy (3,245 working / 734 episodic rows): `mnemosyne reindex` took 296 s, peaked at 3.1 GB RSS, holds the DB write lock for the whole run, and only moved median recall from 105 ms to 94 ms. Run it only offline with the gateway stopped, and only once the episodic table is much larger. Test on a copy first: `sqlite3 mnemosyne.db ".backup '/path/copy.db'"` then `mnemosyne reindex --db /path/copy.db --yes --no-backup`.
- **Hygiene Scan Scope**: `audit_noise()` scans across all memory tables (`working_memory`, `memories`, `episodic_memory`). High row counts in `diagnose` reflect total scanned items across all tables.
