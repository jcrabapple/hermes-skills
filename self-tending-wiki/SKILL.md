---
name: self-tending-wiki
description: Tend an Obsidian wiki automatically via agent cron passes.
version: 0.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [Knowledge Base, Obsidian, Automation, Linking]
---

# Self-Tending Wiki

An operating model for a Markdown vault that maintains itself: a human drops raw items into an inbox, scheduled agent passes turn them into linked wiki entries, and maintenance jobs keep the graph clean. It does NOT cover vault CRUD mechanics (see the `obsidian` skill) or the research ingest script (see `wiki-ingestion`) — it is the layer above them that decides what runs, when, and to what standard. Stdlib only.

## When to Use

- "Set up an AI-maintained wiki / second brain that actually stays usable"
- "My notes pile up and I never find them again"
- "Run the inbox pass", "tend the vault", "clean up the graph"
- Designing the cron schedule behind a research-and-file pipeline

## Prerequisites

- `OBSIDIAN_VAULT_PATH` set in the Hermes env file; plain Markdown only, no proprietary formats or plugin-locked note types.
- Four top-level sections: `Inbox/`, `Wiki/` (concepts + entities), `Research/` (deep dives), `Logs/`.
- The agent's write access scoped to the vault. Read-anything is fine; write-outside-the-vault is what turns an archivist into a liability.
- `wiki-ingestion` for bulk research ingest, `deep-research` for questions too large for one entry.

## How to Run

One pass, interactively, through the `terminal` tool:

```bash
python3 ~/.hermes/skills/note-taking/self-tending-wiki/scripts/wiki_audit.py --vault "$OBSIDIAN_VAULT_PATH"
```

Scheduled passes are registered with the `cronjob` tool (see Procedure step 5). Each pass is an agent run, not a shell script: it reads the inbox, decides per item, writes, then audits.

## Quick Reference

| Pass | Cadence | Job |
|---|---|---|
| Inbox triage | 09:00 and 21:00 daily | Empty `Inbox/` into `Wiki/` or `Research/` |
| Deep research | On demand, queued from inbox | Multi-phase report, written into `Research/` then ingested |
| Dedupe / merge | Weekly | Merge near-duplicate entries, keep one canonical title |
| Link repair | Weekly | Add missing backlinks, resolve broken `[[links]]` |
| Tag cleanup | Weekly | Collapse variants onto the canonical taxonomy |
| Graduation | Monthly | Promote repeated ideas from `Wiki/` stubs to full entries |
| Surprise report | 06:30 daily | Open-ended report from accumulated context |

## Procedure

1. **Create the skeleton.** `Inbox/`, `Wiki/`, `Research/`, `Logs/`. Folders map to how the user thinks, not to a taxonomy someone else invented; four is enough.

2. **Drop-in is zero-friction.** Anything arriving by phone, chat, or a one-line thought goes to `Inbox/` unprocessed. Never require structure at capture time — friction at capture is what kills the habit.

3. **Triage each inbox item by type, not by template:**

   | Item | Outcome |
   |---|---|
   | Two-line thought / curiosity | Expand into a `Wiki/` entry, cross-referenced to related concepts |
   | Link | Summarize, decide where it belongs, file it, cite the URL |
   | Question too big for one entry | Queue for deep research; move the item to `Research/` as a stub |
   | Stray note in an existing topic | Append to that entry, add the links the author forgot |
   | Empty of content | Delete; an inbox is not an archive |

4. **Write entries to the linking standard, not to a word count.** Every new entry gets at least two outbound `[[wikilinks]]` to existing entries, and at least one existing entry gets a link back. A page with no inbound links is a bug, not a draft.

5. **Schedule the passes** with the `cronjob` tool, one job per pass, each at a distinct minute (same-minute jobs collide on the execution DB). Pass the vault path explicitly; cron sessions do not inherit the interactive environment.

6. **Promote large questions to a research pipeline** instead of stretching an entry: breadth first (many concurrent angles, every source registered), then progressive section-by-section writing with citations, then a report cross-referenced against what the vault already says. The report is written for this reader — angle it to their existing notes, projects, and vocabulary.

7. **Run the maintenance passes.** Dedupe merges entries that say the same thing (keep the older title, merge the bodies, redirect links). Link repair fixes broken targets and adds missing backlinks. Tag cleanup maps variants to one canonical tag list. Graduation promotes ideas that keep getting referenced.

8. **Close the loop.** Ingest every finished report back into `Wiki/` (use `wiki-ingestion`) so the next query starts from a deeper base. The loop is inbox → research → wiki → better research; if reports never re-enter the wiki, the compounding stops.

9. **Audit after every pass.** Broken links and orphans are the only honest signal that the wiki is still navigable.

## Pitfalls

- **Tending decays the moment a human owns it.** If a step depends on the user remembering to do it, it will not happen. Automate the step or drop it.
- **An unlinked entry is invisible.** Search can find it; navigation cannot. Enforce links at write time, not in a later cleanup pass.
- **Unbounded agent write scope.** Give the agent read access everywhere it needs and write access only inside the vault.
- **Dedupe that destroys provenance.** Merge bodies into the canonical page, keep the source references and the original creation date; never delete a page that others link to without rewriting those links.
- **Over-ingestion.** Passing mentions do not earn a page. Two independent mentions, or centrality to one deep dive, is the threshold.
- **Inbox as a graveyard.** An item that survives three passes unprocessed is either noise or a research question. Decide, don't re-scan.
- **Same-minute cron jobs** race on the executions DB; stagger them.
- **Folder sprawl** is a symptom of capture-time indecision. Add a folder only when an existing one demonstrably cannot hold the content.

## Verification

```bash
python3 ~/.hermes/skills/note-taking/self-tending-wiki/scripts/wiki_audit.py --vault "$OBSIDIAN_VAULT_PATH" --strict
```

Exit 0 means: no broken wikilinks, no orphan entries, inbox drained. Anything else prints the offending pages and exits 1.

## Scripts

- `scripts/wiki_audit.py` — read-only vault audit: broken links, orphans (no inbound links), inbox backlog, near-duplicate titles, size outliers. `--json` for machine output, `--strict` to fail the run.
