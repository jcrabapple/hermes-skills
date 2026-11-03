# Client-Only Derived Features

Features a standalone client can build with no server support, from data it already has,
stored only in the browser. Nothing federates, nothing is sent anywhere, and the instance
pays nothing — that is the pitch, and it belongs on the page.

## Opt-in shape for a heavyweight client-only store

Any feature that keeps a growing local corpus (a search index, an analytics cache) ships with
the same four-part surface, all off by default:

- A Settings toggle, plainly named, default off, that starts recording only when on.
- A live readout next to it: entry count plus an estimated size, read from the store itself
  (`store.count()`), refreshed when the section mounts and after a clear.
- A Clear control that empties the store and updates the readout in the same pass.
- One sentence of honest bounds: what is stored (text only, no media), the hard cap, and what
  the corpus covers.

Two readout pitfalls: never hard-floor a computed size to 1 — an empty store then reports
"0 posts (about 1 MB)", which reads as a bug; clamp at zero and show 0. And never report a
count you did not just read from the store — a stale number beside a Clear button is the kind
of wrong the user notices immediately.

## Read-state memory (per-timeline seen mark)

The enabling fact: timeline IDs are time-sortable (ULID on GoToSocial, snowflake on
Mastodon). Read state therefore collapses to one id per timeline instead of a seen-set,
which keeps storage flat no matter how much the reader scrolls.

Two values, and they are NOT interchangeable:

- **Stored mark** — the newest item id ever shown for this timeline. Monotonic: it only
  moves forward, and the setter returns the previous value so a load can both advance it and
  keep the baseline it is replacing.
- **Visit baseline** — the stored mark as it stood when the CURRENT load started. The
  divider index and the unread count compare against this, which is what makes an idle
  reload show zero unread.

Shape:

- Storage key: `<prefix>.<instanceBase>#<accountId>.<timelineKey>`. Key by account AND
  timeline — home, local, federated, hashtag, and list timelines each get their own mark,
  and multi-account switching must not share one.
- Value: an id string. Compare with `>` / `<` on the raw strings; never parse an id into a
  timestamp.
- Raise path: in the timeline's load success handler, once, on the FIRST item of the page
  (feeds are newest-first) — `setVisitBaseline(raiseMark(session, key, items[0].id))`. Marking
  on load rather than on scroll is what keeps the state honest: everything the reader has
  been shown once is read.
- **...but gate that raise on the reader being PRESENT.** A mark raised by every load is
  raised by the app's own landing page, because home loads on every app open — so the digest
  derived from it is empty by construction and every visit reports "nothing new", even after
  a week away. Keep an interaction heartbeat beside the marks (click, keydown, scroll, touch;
  throttled to about one write per 10s) and a presence window of a few minutes: a load inside
  the window raises as before, the first load after a longer gap raises NOTHING and pushes no
  server marker, so the posts that arrived while the reader was away stay unread and are what
  the divider, the pill, and the digest are computed from. Presence is the input — clock time
  alone cannot distinguish "opened the app" from "read the feed".
- Persist on write, read at init; prune keys for instances the client no longer uses.

### Why not a scroll cursor

A scroll handler that advances a cursor past cards whose bounding box has left the top of
viewport looks equivalent and is not: it measures position, and a reload resets position to
the top of the feed. Every post the reader had actually read but not scrolled past is then
newer than the cursor again, so the pill reports a backlog on a page where nothing arrived.
The user's report of this is always some form of "the jump button shows up even though
there are no new posts". Do not fix it by clamping, debouncing, or ignoring the first load;
the input itself is wrong. Delete the scroll handler.

Consequence to accept: posts streamed in while the tab sits open are counted as unread
until the next load, and posts the reader never scrolled to count as read once loaded. Both
are the correct reading of "shown to me" and neither is a phantom.

UI built on the pair:

- An unread divider rendered between the first item not newer than the baseline and the
  rest, labelled as a boundary ("new posts"), not as decoration.
- A count pill in the timeline header ("N unread posts — jump") that scrolls to the first
  item newer than the baseline; clicking it also flushes any items streamed in since the
  load, and the pill stays visible while that streamed backlog exists so the count never
  disagrees with what is on screen.

Edge cases: a baseline newer than every loaded item means the timeline is fully read (no
pill, no divider) — the normal state of a fresh reload; a baseline with no match in the
loaded window still places the divider at the correct index by comparing ids in order; an
empty timeline must not write a mark at all.

## Local search index over seen posts

Closes the gap that server search cannot: the instance's status search covers only statuses
the account authored or interacted with, so searching a subject the reader follows but never
replied to returns zero posts beside a page of accounts. Closing it server-side means indexing
federation-wide, which grows without bound — the client can do it locally because it only ever
indexes what it already fetched.

Storage:

- Own object store, keyed by post id (the same time-sortable id the read marks use). Record:
  `{id, createdAt, text, handle, displayName}` — text only, media never. The post's HTML must
  be reduced to plain text before storing; a 2 KB post body lands around 700 bytes of text plus
  the identity fields, so 10k entries is roughly 7 MB, which is the number to quote in the
  settings readout.
- Hard cap with oldest-first eviction (10k is a reasonable ceiling). Evict by a count check
  after insert, comparing the store's count to the cap and deleting from the oldest cursor —
  an unbounded index is the one version of this feature that is actually expensive.
- **Never await anything inside an open IndexedDB transaction except its own requests.** An
  IndexedDB transaction auto-commits as soon as the microtask queue drains with no pending
  request, so `await store.count()` (or any non-IDB promise) between opening a `readwrite`
  transaction and using it leaves the transaction dead: the following `cursor.delete()` throws
  or no-ops and the index silently grows past its cap — on Safari first. Read the count in a
  separate `readonly` transaction, then open the `readwrite` one ONLY when there is excess, and
  drive the deletes synchronously off the cursor inside it.
- Feed it from the SAME load-success hook that raises the read mark, in every timeline view.
  One hook point, so the corpus matches "what this reader has been shown".
- Search: split the query into lowercased tokens; ALL tokens must match the haystack
  (`text + handle + displayName`, lowercased). Zero matches is a normal, correct answer.

UI:

- It appears as an extra tab on the search view ("Seen"), not as a separate route — the user's
  intent when searching is "find it", not "find it in one particular corpus".
- **Never gate the local tab or its results behind the remote request.** Mount the tab strip as
  soon as a query is submitted and let each tab resolve independently; a local index has no
  reason to wait on a cold server search (~19s measured on a small instance), and gating it
  hides the feature in precisely the case it exists for. The tab's own loading state is
  separate from the search's.
- Rows are clickable through to the thread, and the empty-state copy says what that tab covers
  ("nothing in the posts this browser has seen") so an empty tab explains itself.

Honest bound to state on the page: the corpus is only what this browser loaded while the
feature was on, so it cannot answer retroactively and it does not sync across devices (unlike
read marks, which have a server API).

Verification: enable the toggle, load a timeline, read the count out of IndexedDB
(`store.count()` via in-page `indexedDB.open`) and compare it to what the fallback report says,
then search a term known to appear in a cached post and confirm the row count AND that the row
is the right post. Search a nonsense term and confirm the empty state rather than the previous
result set. Then reload the SPA for real and repeat once from the Seen tab alone, with the
server query deliberately still in flight.

## Local keyword mutes (client-side hide-list)

A block-list the reader owns, applied at render. It is NOT the server's mute feature: nothing is
written to the account, so it is invisible to every other client and cannot affect what the
instance sends. Say that on the Settings row, because a reader who expects mutes to sync is a
reader who will be surprised on their phone.

Shape:

- Storage: an array of rule objects under one namespaced key (`{kind: 'phrase'|'account', value}`),
  normalized on entry (trim, lowercase, collapse inner whitespace) so matching never depends on
  how the rule was typed. One object store under the app's storage prefix beats a key per rule —
  the list is enumerated whole on every render.
- Matching: lowercase substring of the post's plain text OR its content warning, and for an
  account rule a case-insensitive compare against the author's handle (acct, not the display
  name). The FIRST matching rule is the one named in the placeholder, so a reader can tell which
  of several overlapping rules fired.
- Match at RENDER, over already-loaded items. Adding or removing a rule re-renders what is on
  screen with no refetch; a filter applied at fetch time makes the change look unsaved until the
  next load, which reads as a broken Settings control.
- The muted card renders as a compact placeholder (rule name + "Show anyway"), NOT as nothing. The
  list keeps its length, unread dividers and read marks stay comparable, and the reader can still
  audit what the mute is doing. Removing the post instead makes every count surrounding it
  unexplainable.
- Notifications are exempt by construction: do not route notification items through the mute
  matcher at all. A mention muted silently removes a direct address to the reader.
- The Catch-up digest filters muted posts out of its sections and reports the hidden count, so a
  digest that looks short says why. Filter, do not annotate: a digest is a summary, and a summary
  padded with placeholders is worse than a shorter list with an honest one-line note.
- Settings management is a flat list with per-row remove plus an add field; the empty state says
  the list is empty rather than rendering a bare box.

## Cross-device read state: the server-marker WRITE path

The read mark can live on the server (`/api/v1/markers`; API shape, adoption direction, and
debounce in `frontend-feature-research.md`) so it travels between devices. These are the
rules that only bite while wiring the sync module — each one fails silently, so the reader
finds posts they never saw already marked read and nothing errors anywhere.

- **Adoption only ever raises the local mark; a push fires only on a genuine LOCAL raise**
  (a load that produced a newer id than this device already had). Pushing the just-adopted
  value back echoes your own write into the server's `version`/`updated_at` and, on a second
  device, makes an unread post look read.
- **Only the unfiltered timeline view may push.** A view that renders a SUBSET under the same
  timeline key — notifications narrowed by type, a filtered or searched list — has shown the
  reader a sample, not the timeline; pushing from it marks everything it skipped as read
  everywhere else. Gate the push on "no filter is active".
- **Capture the account with the queued push and re-verify it when the debounce fires.** A
  trailing debounce that stores only `{timeline, id}` and then reads "the active account" at
  fire time writes account A's id into account B's marker whenever the reader switches inside
  the debounce window. Re-check the session at fire time and drop the job if it changed.
- **A rejected push must never clear or lower the local mark.** A 409 means a concurrent
  client won the race: swallow it, re-fetch, reconcile. Sync failure never frees local state.
- **Adoption is once per app SESSION, not per load** (a module-level guard keyed to the active
  session makes later loads no-ops). That is the right product behaviour — another device's
  reads are picked up on the next app launch — but it means a marker changed server-side while
  the tab stays open is not adopted again, so backdating mid-session proves nothing about the
  adoption path.

### Test recipe: exercising a since-last-visit surface

The digest is derived from your own read state, so reading the timeline erases the thing you
want to look at. Create the STATE, not the content:

1. From the signed-in page, get the app's own token by listing `Object.keys(localStorage)` and
   reading the session object — never reconstruct the composed key string by hand. Assert
   `location.origin` is the CLIENT's origin first: while the tab is still on the instance's
   sign-in/consent origin, every `localStorage` access throws `SecurityError`, which reads as
   a broken app rather than a wrong tab.
2. In-page `fetch` the instance's `POST /api/v1/markers` with a back-dated `last_read_id`
   (an id lifted from the timeline a day or two back) to move the server cursor backwards.
3. **Back-date the LOCAL state too — signing in is itself an active session.** The boot load
   after login happens while present, so it raises the local mark and pushes it; a back-dated
   server cursor alone then leaves the digest legitimately empty and looks like a broken
   feature. Write the interaction heartbeat back past the presence window (30 minutes is
   plenty) and lower or clear the local read key as the LAST writes before navigating — any
   activity afterwards resets the heartbeat.
4. Load the surface in a FRESH document (a real navigation, never a hash change), then confirm
   the returning load did NOT raise the mark or the heartbeat. Skipping that check is how an
   absence simulation passes: the digest renders from the state you just wrote, so it looks
   right even when the load immediately re-raised the mark.
5. Exercise the fallback too: with no cursor at all, the range picker must produce the digest.
   Both are real states, and a build stuck on one looks correct until the other is tried.
6. Restore the cursor to the newest id afterwards — leave the account as you found it.

A never-read timeline has NO mark key at all, and the comparison is `mark !== '' && id > mark`,
so every loaded item is "not newer": no pill, no divider. That is correct for a fresh browser
(the first thing the reader does is read the timeline), it is exactly why the digest's fallback
range exists, and it is not a bug to repair by inventing a mark.

A digest reporting "all caught up" right after a fresh login on a profile with no local marks
is the ADOPTION path working: the boundary came from the server, not from this browser. The
same is true when a just-pushed marker is re-adopted on the next load — that is the sync
working, not a bug in the digest.

## Catch-up digest (implementation rules)

The design and the backward `max_id` walk live in `frontend-feature-research.md`; these are
the rules that only surface while wiring it.

- **Ship a fallback for "no read mark yet".** First run, a new account, or a cleared browser
  has no cursor, and this is the one feature whose only input is your own read state. Fall
  back to an explicit time-range picker (1/6/12/24h) and say which mode is in force — the two
  modes produce different sets.
- **A derived section must not depend on an OPTIONAL field being present.** Ranking
  top-shared links off the presence of a link PREVIEW card drops every post whose link the
  server did not preview, so real shares vanish from the section with no error anywhere.
  Extract the URL from the post's own entities; treat the preview as decoration.
- **Boost dedupe:** a post boosted several times appears once with an "N people boosted"
  prefix, and the boosts filter is exactly that set.
- **Verify by count, not by render:** the boosts filter's row count must equal the number of
  rows carrying a boost prefix, and the sort must be checked across a page boundary.

## Local analytics ("Wrapped")

Sources: `GET /api/v1/accounts/:id/statuses` (own account, include replies/boosts as you
choose) and `GET /api/v1/notifications` with `max_id` paging. Both are capped pages — pick an
explicit sample bound, show it in the UI, and keep the cap honest rather than implying a
complete archive.

Compute, all in the browser:

- Volume: posts, replies, boosts given, favourites/boosts received (from the notification
  page).
- Rhythm: histogram of posts by hour of day (local time) and by weekday, plus busiest date.
- Vocabulary: hashtag frequency from post text.
- Interactors: rank accounts by how often they favourited/boosted the user, linked to their
  profiles with avatars.
- Loudest moment: the most-boosted post, rendered as a real status card (reuse the shared
  component rather than a bespoke block).

Presentation rules:

- Year selector defaulting to the current year, bounded by the account's creation year.
- One hero figure (the headline count) plus a definition list for the rest — a grid of equal
  numbers reads as a dashboard, one figure reads as a story.
- A footnote naming the sample bounds and stating the compute was local.
- CSS-bar charts only; no chart library. Bars carry a title or label, and empty buckets must
  be visually distinct from small ones.

Cost control:

- N parallel requests, so it loads lazily behind a user action or route — never in the main
  bundle.
- Show loading state honestly; partial data with a stated bound beats a spinner that hides
  the sample size.
- A copy-to-clipboard text summary is cheap and makes the feature shareable without an image
  pipeline; a canvas PNG export is the natural follow-up.

### Post insights (follower trend + performance vs median)

The same profile page, without the year framing — it answers "am I being read, and what worked".
Two halves with different data needs, so build them as separate blocks:

- **Follower trend needs history, so it starts empty.** Snapshot the follower count once per day
  per account whenever the owner's own profile is viewed (`{date, count}` appended to a capped
  array in the account's storage namespace; same day overwrites, so the series is one point per
  day). Render a sparkline plus the change over the last 7 days, and when there is only one point
  say "N days tracked" — a trend line drawn from a single point is a flat line pretending to be
  data. The counts themselves come from the profile fetch already happening; nothing extra is
  requested.
- **Performance needs no history.** Page the account's own recent statuses (one page is enough —
  a long backfill makes the median stale, not better), compute `favourites + 2*boosts + replies`
  per post, take the median, and list the posts above it with their multiple. Attribution rule to
  apply or lose the readers' trust: report the counts where the SERVER reported them, label the
  block as a snapshot taken now, and state the sample size. The list links to the thread rather
  than expanding in place.
- Load the analysis behind an explicit action (an expander) rather than on profile mount — it
  costs a paged request, and a profile is opened far more often than insights are wanted.
- Keep the whole panel to the owner's own profile: on someone else's profile the same numbers are
  surveillance-flavoured and the API cost is real.
