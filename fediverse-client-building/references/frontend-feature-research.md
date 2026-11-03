# Frontend feature research: what the other clients ship

Survey of Elk, Phanpy, Enafore (Pinafore's heir), Sengi and Semaphore, plus the
GoToSocial-only APIs a client can use that no mainstream client touches. Use this when
picking the next features for a fediverse client — it separates "table stakes" from the
two or three things that actually make a self-hosted client worth running.

## The landscape (one line each)

| Client | Personality | Signature features |
|---|---|---|
| **Elk** (elk.zone, Nuxt/Vue) | Polished, friendly | Connected threads in the timeline (a post's replies reordered to sit under it), grouped notifications, markdown bold/italic rendering in posts, code blocks with syntax highlighting, multi-account, PWA with web push |
| **Phanpy** (phanpy.social, React, all client-side) | Opinionated, zen, "RSS-like" | **Catch-up** digest, Boosts Carousel, nested collapsible threads, multi-hashtag timelines (up to 5 combined), hashtag-stuffing collapse, unsent draft recovery, grouped notifications |
| **Enafore** (Pinafore fork, Svelte) | Minimal, fast, self-host-friendly | **Per-post content-format selector** (plain / Markdown / BBCode), pin any timeline or list to the nav, per-instance themes, offline read-only mode |
| **Sengi** (desktop, multi-column) | Power-user | Context insight badges (thread has replies / bot / old post / cross-posted / remote), one-click CW removal for a whole thread, navigation that preserves focus (popovers instead of full navigations) |
| **Semaphore** | GTS-first, minimal | Direct ancestor of Enafore; superseded |

## Phanpy's Catch-up, and the gap in it

The flagship Phanpy feature: pick a time window (1–12h) and get up to ~800 posts rendered
as an email-like digest with filters (originals / boosts / replies / filtered), sorting that
includes "information density", and a **top-shared-links** section (group posts by link
card URL, ranked by distinct sharers then boosts then favourites).

The author states the design's weak point plainly: there is **no read-state tracking**, so
the window is a guess and the UI can only warn "this overlaps your last catch-up". A client
that already keeps a load-time read-state high-water mark can instead offer *everything
since the unread divider* — which is the strictly better version of the same feature, and a
legitimate reason to run a custom client. Fetch by paging the home timeline backwards with
`max_id` until an item's id is at or below the stored mark, cap the walk (800 posts / 20
pages), reverse to chronological, then filter and group client-side.

## Grouped notifications (table stakes)

Every polished client collapses a burst of likes/boosts on the same post into one row.
Implement as a **derived computation over the flat item array** (not by restructuring the
fetched state): keep the notification list flat so existing update/delete handlers stay
untouched, and group at render time. Rules worth keeping:

- Group only consecutive same-status items of type favourite/reblog; a single item renders
  exactly as before.
- Avatar cluster of up to 4 with a `+N` chip; summary text names the 2 newest actors
  ("Ada, Ben and 3 others boosted your post").
- Merge across a pagination boundary when the first item of a newly appended page shares the
  status of the last group — this is where hand-rolled grouping usually breaks.
- Group takes the position of its newest member.

## GoToSocial-only APIs most clients ignore

- **Markers** — `GET /api/v1/markers?timeline[]=home&timeline[]=notifications` returns
  `{home?: {last_read_id, updated_at, version}, notifications?: {...}}`; timelines with no
  marker set are **omitted**, so never assume the key exists. `POST /api/v1/markers` takes
  JSON `{home: {last_read_id}}` (or the multipart `home[last_read_id]` form) and returns the
  updated object. Scopes `read:statuses` / `write:statuses`; a `409` means a concurrent
  client won the race — swallow it and re-fetch to reconcile. This is the only way to make
  read state **cross-device**; adoption must only ever *raise* the local mark (otherwise a
  second device resurrects an unread pill for posts already read) and pushes must fire only
  on a genuine local raise, never on the initial adoption. Debounce pushes (per-timeline
  trailing debounce, keep the highest queued id) so a burst of loads is one request.
- **Status format** — GoToSocial lets accounts post plain text or Markdown (per instance
  config); the composer can expose the format selector that nearly every client lacks.
- **Interaction policies** — statuses can declare who may reply / boost / favourite. Almost
  no client renders or sets these; showing the policy on a card and offering it in the
  composer is a cheap first-mover feature.
- **Web Push** — `v1/push/subscription` works on GTS, so a PWA can notify on mention while
  closed. Elk is the only mainstream client with a comparable feature.

## Ranked shortlist for a self-hosted client

1. Catch-up digest (uses the read-state mark; beats Phanpy's time-window guess).
2. Grouped notifications (table stakes, low cost, immediately visible).
3. Web push notifications (PWA only; genuine upgrade over every GTS web client).
4. Markers sync (cross-device read state; feeds #1).
5. Connected threads in the timeline (Elk's trick; makes the feed feel alive).
6. Per-post format selector (GTS-only, low effort).
7. Boosts Carousel (pull consecutive boosts into a strip).
8. Context insight badges (cheap with time-sortable ULIDs: "3 replies", "old post").
9. Draft recovery (persist compose state on every keystroke).

Items 1+2+4 compound: read state feeds the digest, and markers make read state portable.
