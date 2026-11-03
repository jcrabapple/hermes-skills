# Import / Export on Mastodon vs GoToSocial

Depth for building data portability (import/export) surfaces in a Mastodon-API client.
Read the server's own source at the version the instance runs before designing —
the import surface is the one API area where the documented enum and the handler disagree.

## What Mastodon exports (the data you will import)

`Settings → Import and export`, served as `settings/exports/*.csv`:

| File | Shape | Header |
|---|---|---|
| `following_accounts.csv` | account, show_reblogs, notify, languages | `Account address, Show boosts, Notify on new posts, Languages` |
| `blocked_accounts.csv` | one column | none |
| `muted_accounts.csv` | account, hide_notifications | `Account address, Hide notifications` |
| `lists.csv` | list title, account | none |
| `bookmarks.csv` | one column of status URIs | none |
| `blocked_domains.csv` | one column of domains | none |
| `custom_filters.json` | JSON `{custom_filters: [...]}` | — |
| Archive (`.zip`) | ActivityPub outbox/likes/bookmarks + actor.json + media | — |

Older Mastodon versions export `follows.csv`, `blocks.csv`, `mutes.csv`,
`domain_blocks.csv`; GTS's own exports are `following.csv`, `blocks.csv`, `mutes.csv`.
A type-guessing importer must try BOTH filenames and detect by header first, filename
second (Mastodon's own importer does exactly this: header match → filename prefix match).

## What GoToSocial accepts: `POST /api/v1/import`

Multipart form: `data` (file), `type` (`following` | `blocks` | `mutes`), `mode`
(`merge` | `overwrite`); requires the `write` scope. Returns **202 Accepted** and processes
the file in the background. As of GTS 0.22.x the handler accepts ONLY those three types —
its own OpenAPI docs advertise `lists` and `bookmarks` too, but the handler rejects them.
Lists, bookmarks, domain blocks, custom filters, and archive posts/likes have NO server
import on GTS. Domain blocks are instance-wide admin objects, not per-account, so a client
cannot import `blocked_domains.csv` at all.

## GTS CSV parsing rules (stricter than Mastodon's)

- One malformed/ragged row rejects the ENTIRE file with 400. The client must send clean,
  uniform-width CSV or risk losing the whole import.
- Headers are required and exact (`Account address`, `#domain`, `#uri`, `List name`,
  `Show boosts`, `Notify on new posts`, `Hide notifications`, `Languages`).
- Bad or empty rows are skipped silently — never reported. Rows with a blank boolean cell
  (`Show boosts` etc.) are DROPPED (blank fails the bool parse), so an export from another
  frontend can silently import fewer follows than it contains.
- Account addresses must be `user@domain` (a leading `@` is tolerated and stripped);
  local accounts need their own domain appended.
- `overwrite` + a file whose rows are all skipped (wrong type, empty, unparseable) removes
  every existing follow/block/mute. Never send an empty cleaned file with overwrite.
- No client-side `type` validation: a blocks file imported as `following` follows everyone
  you blocked. Preview and confirm the mapping client-side.
- Timed mutes in the source become permanent mutes on GTS.
- 20MB / 20k-row limits on Mastodon's side; GTS has no per-request row cap but processes
  sequentially.

## Client design that survives the mechanism

- Parse and validate the CSV LOCALLY first; detect type; show row count, sample, and
  skipped-row reasons; then upload a CLEANED file containing exactly the previewed rows,
  so the server's ragged-row 400 and silent-drop rules can never bite.
- No job id and no status endpoint exist: report progress by polling
  `GET /api/v1/exports/stats` (following_count / blocks_count / mutes_count etc.) and
  showing before → now deltas. Final counts can land BELOW the row count legitimately
  (suspended/locked accounts, dead domains) — say so instead of reporting a failure.
- Persist the pending-import job in localStorage so a reload resumes the poll.
- Merge is the safe default; gate overwrite behind a confirm that shows current server
  count (from `/exports/stats`) vs file row count, offers a backup download
  (`/api/v1/exports/*` CSVs), and refuses zero-valid-row files.
- Read-only surface: GTS exposes per-account export endpoints —
  `/api/v1/exports/stats`, `following`, `followers`, `lists`, `blocks`, `mutes` —
  which a client can use to build a backup/export UI without any server change.
