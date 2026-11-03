---
name: fediverse-client-building
description: Use when building a web client for a fediverse instance.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [fediverse, mastodon, gotosocial, spa, oauth, web-client, subagents]
    related_skills: [gotosocial-admin, expose-local-service, frontend-engineering, subagent-driven-development]
---

# Building a Client for a Fediverse Instance

Covers Mastodon-API-compatible instances (GoToSocial, Mastodon): architecture, browser
auth, feature surface, deployment, and how to build the whole client fast with parallel
subagents. GoToSocial ships no web client; Mastodon's is bundled but unthemeable. A
standalone client is a pure static SPA talking to `/api/v1/*`.

## 1. Decide the architecture from evidence first

Check CORS before designing anything. GTS API routes answer
`Access-Control-Allow-Origin: *`, which means a SPA on its own subdomain can call the
instance directly — no proxy, no server component, instance untouched:

```bash
curl -sI https://<instance>/api/v1/instance | grep -i access-control
```

If the header is missing or restrictive you need a same-origin proxy layer; that changes
the whole plan, so never assume. Prefer the separate-subdomain SPA: it leaves the
instance's own tunnel rule, container, and upgrade path alone.

Stack that works: Vite + Preact/React + `@preact/signals` + TypeScript, hash router (no
server rewrites), DOMPurify for remote HTML, authored SVG icon set. The dev server needs
`--host 0.0.0.0` and HTTPS to be reachable.

## 2. Auth (the critical path — build it yourself)

- **No password grant on GTS.** `grant_type=password` returns `unsupported_grant_type`.
  A client must run `authorization_code` with dynamic app registration at runtime:
  `POST /api/v1/apps` with `redirect_uris` set to the client's own callback URL, scopes
  `read write follow`.
- Treat the SPA as a public client: PKCE, exact-match redirect URI, no secret assumptions.
- Tokens don't expire by default, but handle 401 by re-running the flow — never leave a
  dead shell.
- Key stored credentials by instance host so one build works against any Mastodon-API
  instance, not just yours.
- GTS has no `DELETE /api/v1/apps/{id}`; test app registrations leave rows behind.

## 3. Read capabilities, never hardcode them

Character limit, media attachment count, poll support, and markdown-vs-plain-text all come
from `GET /api/v1/instance`. Read them at login and drive the composer from the response.
A hardcoded 500-char cap is wrong the moment instance config changes.

## 4. Mastodon-API compatibility traps

Instances implement the same API with different ID and list semantics, and the differences
fail silently — a feature just renders empty or inert. The two that bite every client:

- **IDs are opaque strings, never numbers.** GoToSocial uses ULIDs (`01J8Z4…`); Mastodon
  uses numeric snowflakes. Any `^\d+$` test, `parseInt`, or numeric regex in a pagination
  or `Link`-header parser passes on one and silently disables paging on the other — no
  error, no console warning, the "load older posts" control simply never appears. Validate
  IDs as non-empty strings, pass them through untouched (`max_id` / `min_id` / `since_id`),
  and never coerce them.
- **Array query params repeat the key** (`?id[]=a&id[]=b`) and must not be comma-joined.
  Relationship lookups and `exclude_types[]` style params need the repeated form; a
  comma-joined value returns an empty result rather than a 400, so the bug reads as
  missing server data and gets misdiagnosed as a backend problem.
- **Registration payload shapes differ:** GTS accepts `redirect_uris` only as a single
  STRING, not an array. The API's own error message is the fastest way to find this.
- **Mutation responses are not always the status you mutated.** `POST
  /api/v1/statuses/{id}/reblog` returns a boost *wrapper*: `account` = the booster (you),
  `content` empty, the original nested under `reblog`. `unreblog` returns the original
  unwrapped; favourite/bookmark return the status itself. Write wrappers into card or
  timeline state and the post disappears, replaced by your own avatar and name over an
  empty body — the card renderer reads one level (`outer.reblog ?? outer`) and is not
  recursive. Normalize in the action layer (one function per action, unwrap
  `res.reblog ?? res` or synthesize the flag/count flip) so no view ever sees a wrapper.
  Boost must be a button state change (lit + count), never a card replacement.

Endpoint-level detail, capability fields, and per-instance quirks:
`references/mastodon-api-compat.md`.

## 5. Feature surface of a "full client"

Home / local / federated timelines and hashtag feeds, list timelines, thread view,
favourites, bookmarks, notifications (mentions, favourites, boosts, follows, follow
requests) with a follow-request count badge, compose (reply, visibility, content warning,
poll, media, alt text, drafts, thread continuation), profiles with
follow/unfollow/block/mute, account and hashtag search, follower/following lists, lists
CRUD + members, filters, settings (theme, account switching, logout), an emoji picker
(built-in unicode set + the server's custom emoji), keyboard shortcuts, PWA install,
infinite scroll, and a streaming client for live updates.

Every surface in that list needs BOTH a route and a primary-nav entry. The nav IS the
feature list as the user experiences it, so a view that renders perfectly with nothing
linking to it is a view that does not exist yet — Local and Federated are the entries users
look for first and the ones a nav assembled from an earlier draft most often omits.

### Reachability is per nav SURFACE, not per app

A client has more than one nav surface — a desktop rail, a phone tab bar, and whatever
overflow each needs — and each is its own audit. Wiring a route into the rail does nothing
for a phone, and this app is used on a phone; a desktop-only link reads as "that feature
does not exist" on mobile, and Settings is the one that goes missing most often because it
is added last and has no timeline whose absence would make it obvious.

- **The phone bar holds destinations, not actions.** 4–5 tabs of daily drivers (Home,
  Notifications, Search, Catch-up) plus one **More**, resolved by href out of the shared
  `ITEMS` array; every remaining destination — Local, Federated, Lists, Favourites,
  Bookmarks, Wrapped, Follow requests, Settings — lives behind More's bottom-sheet list
  built from that same array. A destination added to `ITEMS` then reaches every surface at
  once instead of needing a second edit here, and the tab strip cannot silently grow past
  what fits.
- **Compose is a floating action button above the bar, not a tab.** A compose tab spends one
  of the scarce slots on an action that never becomes the current page; render a separate
  `MobileFab` component beside the tab bar instead — 56px circle, accent fill, pencil icon
  with an `aria-label` (it carries no text), mounted only when a session exists, hidden at
  the desktop breakpoint where the rail already has Post. Offsets, the bar-height + safe-area
  math, and the grid-column re-check after the control leaves the bar:
  `mobile-web-layout`.
- **The overflow trigger carries the state of what it hides.** Mark More as current when the
  active route is one of the sheet's destinations, surface inside it any badge its children
  need (pending follow requests), and close the sheet on row click so the destination is not
  left behind the scrim it was opened from. Use the platform modal (`<dialog>` +
  `showModal()`) so Escape, focus trap, and backdrop dismissal come for free; rows at 48px,
  icon + label + chevron, with the current row marked `aria-current="page"`.
- **Deep-link-only is a decision you must be able to state.** If a route is deliberately
  not in the nav, write the reason in the registry; "I forgot it" and "it is intentionally
  unreachable without a link" look identical in the diff.

### Your own actions must land in the views that show them

A reply the reader has to reload to see is a broken reply. The composer and the view are
two modules that never talk, so nothing connects the successful write to the list already
on screen — and the reader's mental model is that tapping Post inside a thread puts the
reply in that thread NOW.

- **Publish the created entity on a shared signal when the write succeeds, and have every
  open view that would display it subscribe.** One signal feeding one view is enough: the
  thread appends a reply whose parent is in the thread. Views that an action cannot affect
  must not listen, or unrelated lists grow duplicate rows.
- **Append the server's own response; never refetch to pick it up.** The created status is
  already in hand from the POST, a refetch loses scroll position and flashes the list, and
  the two paths race — so dedupe by id and skip when it is already present.
- **Gate the append on the view's actual contents.** A reply made from a notification or a
  timeline card is not in the thread the reader is looking at; compare the new reply's
  `in_reply_to_id` against the ids the thread has actually loaded before inserting.
- **Insert at the position the thread's ordering gives it**, not at the end — a reply to a
  nested ancestor belongs under that ancestor, and appending it flat corrupts the thread.
- **Say what the echo covers when you report the fix.** It covers the reader's OWN actions
  from anywhere in the app; another person's reply still arrives on the streaming socket or
  a refresh, so the refresh affordance stays. Claiming live threads while only own-action
  echo exists is the kind of overstatement the reader catches in a day.

### Client-only features (the differentiator)

A standalone client can offer what no server can: features computed from data it already
has and stored only in the browser. These cost the instance nothing, need no API support,
and are the reason to run your own client — say that on the page, because it is what makes
the feature acceptable.

- **Read-state memory.** Timeline IDs are time-sortable (ULID on GTS, fixed-width snowflake
  on Mastodon), so a timeline's read state is ONE id per timeline, not a set of seen ids: a
  **load-time high-water mark** — the newest id ever shown for that timeline, raised when a
  load completes and never by scrolling. Persist it per account+timeline, and render an
  unread divider plus a "jump to first unread" control from the difference between the
  current items and the mark that was in place when this load started. Pure string
  comparison — never parse timestamps out of the id. **Raise it only when the reader is
  present** — an interaction heartbeat (click/keydown/scroll/touch, throttled to roughly one
  write per 10s) stored beside the marks, with a presence window of a few minutes: the
  client's own landing page IS a timeline, so a mark raised by every load is raised by every
  app open and the digest computed from it is empty by construction — reported, correctly, as
  "Catch-up never has anything, even when I go away for a while". The first load after a
  longer absence must leave the mark (and its server marker) where it is; those away-posts
  are the entire input to the divider, the jump pill, and the digest.
- **Never derive read state from scroll position.** A scroll-driven cursor records where the
  reader IS, not what they have SEEN, and a reload puts them back at the top — so posts read
  but not scrolled past get counted as unread again and an "N unread — jump" pill appears on
  a plain refresh with nothing new. Any unread affordance whose input is scroll offset will
  report a phantom backlog. The mark advances on a DATA event (a load completing), not a
  VIEWPORT event (scrolling), and the count compares against the mark captured at the start
  of the current load, so an idle reload is always zero unread. A REMOUNT is also a new load: navigating away and
  back re-runs the load effect and must re-capture the baseline from the persistent mark as
  it stands THEN — a baseline held at module scope or never re-derived resurrects the unread
  pill against a stale mark that the absence rules deliberately left low to preserve the
  Catch-up window (reported as "unread pill shows but I'm already at the top").
- **An unread jump pill must be dismissed by VISIBILITY, not only by being tapped.** In-list
  unread posts are always the first cards (newest first), and a fresh load starts at the top,
  so a pill gated only on `unseen > 0 && !tapped` points at what the reader is already
  looking at on every load with new posts (reported as "jump to top, but I'm already at the
  top"). In a layout effect (before paint, so it never flashes) and on scroll, mark the visit
  as caught up once the list's first child is visible below the sticky header; keep the pill
  for PENDING posts (not inserted yet) regardless, and re-arm on refresh. Verify by
  backdating the local read mark with the markers API blocked (`Network.setBlockedURLs`), so
  the test cannot raise the account's real read position and eat its Catch-up window.
- **Never locate "the new posts" by id comparison after inserting streamed posts.** GTS (and
  Mastodon) mint a remote post's id from its CREATION time, so federated posts delivered late
  arrive with ids older than the current top. Prepended in arrival order, they fail any
  "first card newer than the mark" search, which then scrolls DOWN to older unread posts
  (reported as "jump to top jumps down"). The pill inserts pending posts and scrolls to the
  top, full stop. Likewise derive "newest loaded" as the MAX id over the list, never
  `items[0]`, and dedupe top-ups against the loaded list, not just the pending buffer.
  Reproduce on the federated timeline (busy stream, real stragglers), not home.
- **Keep the two roles separate:** the stored mark (what has been seen, monotonic, compared
  against incoming items) and this visit's baseline (the mark as it stood at load, used for
  the divider position and pill count). Collapsing them into one variable is what makes the
  count self-erasing on the next load or permanently stuck at zero.
- **Cross-device read state via server markers.** GoToSocial keeps a per-timeline
  last-read id for the account (`/api/v1/markers`), so the read mark can travel between
  devices instead of living only in one browser. Adoption and push have strictly different
  rules — invert them and a second device resurrects the unread pill for posts already read.
  Two write-path rules keep the sync safe, and both fail silently when missed: only the
  UNFILTERED timeline view may push (a view rendering a subset under the same timeline key —
  notifications narrowed by type, a filtered list — marks everything it skipped as read on
  every other device), and a debounced push must capture the account when it is QUEUED and
  re-verify it when it FIRES (an account switch inside the debounce window writes one
  account's id into another account's marker, permanently). Key the pending-push map by
  `session:timeline`, not timeline alone — two accounts pushing the same-keyed timeline inside
  one window overwrite each other's job and one account's read never reaches the server. The
  once-per-session adoption guard must be an IN-FLIGHT promise cleared in `finally`, with the
  adopted flag set only on success: a guard left resolved after a failed or aborted sync skips
  adoption for the rest of the app session, and nothing logs.
- **Local full-text search over a bounded seen-post index.** Server search on this API covers
  only statuses the account authored or interacted with, so a reader searching for a topic they
  read about yesterday gets nothing — and the fix cannot be server-side without an unbounded
  corpus. Index the posts the client has actually loaded: text only, capped with oldest-first
  eviction, searched in the browser and surfaced as an extra tab on the search view. Opt-in via
  a Settings toggle that reports the live count, the estimated size, and a Clear control; record
  entries on the same load event that raises the read mark; require every query token to match
  the post text or the author's handle/display name, newest first. **Render the tab strip and the
  local results without waiting on the server query** — the local half is instant and a cold
  server search runs ~19s, which is exactly when the local index is worth having. State on the
  page that the corpus is only what this browser has seen. Storage shape, size math, and the
  verification recipe: `references/client-side-derived-features.md`.
- **Local keyword mutes — the reader's own hide-list, browser-local, never a server mute.**
  Matching is a plain case-insensitive substring over the post TEXT and its content warning,
  plus one whole-account rule form (`@handle`). Two boundaries carry the feature, and both are
  product decisions rather than implementation detail: **match at RENDER, not at fetch** (adding
  or removing a rule must re-render cards already on screen — a fetch-time filter leaves the
  change invisible until the next load, which the reader reports as "the mute didn't save"), and
  **never mute notifications** (a mention is someone talking TO the reader; suppressing it turns a
  content filter into a silent block and the conversation is never discovered). A muted post
  becomes a collapsed one-line PLACEHOLDER naming the rule that hit, with a reveal control —
  never removed from the list, because removal makes counts, unread dividers, and "why is this
  post gone" unanswerable and shifts the layout under the reader. A digest built over the
  timeline filters muted posts out and reports HOW MANY it hid, so the digest's totals stay
  honest. The Settings section that manages the list states plainly that mutes live in this
  browser only, so nobody expects them to follow the account to another device.
- **Local per-account boost hiding** — the reader stops seeing an account's BOOSTS without
  muting or blocking them, as a third toggle on the profile actions row next to mute and
  block. Same client-only privacy model as keyword mutes, with the same two boundaries: the
  filter runs at RENDER so toggling re-sorts timelines already on screen, and it applies to
  every surface that shows boosts — timelines AND the Catch-up digest, or the hidden account
  keeps leaking through the one view built from raw timeline data. State in Settings that
  the list lives in this browser only. Unlike mutes, a hidden boost is dropped outright (the
  objection is to the booster, not the author), so no placeholder is needed.
 - **Local year analytics** ("Wrapped"). Page the account's own statuses and notifications,
  then compute post/reply counts, posting rhythm by hour and weekday, top hashtags, top
  interactors, and the most-boosted post in the browser. State the data bounds on the page
  (how many posts/notifications were sampled, and that the compute was local).
- **Per-post performance against the account's own MEDIAN**, the year-free half of local
  analytics: engagement per recent post is `favourites + 2*boosts + replies`, and each post is
  reported as a multiple of the account's median across the sample. A personal baseline beats an
  absolute threshold — a quiet account and a busy one both get a usable read — and the
  over-performers list is the payoff. Follower trend is the part that needs history: record a
  daily snapshot whenever the owner's own profile is viewed and say how many days are tracked
  ("1 day") instead of drawing a flat line as if it were data. Label the engagement numbers as a
  snapshot from the moment the panel ran — rows measured at different times are not strictly
  comparable, and the panel is re-run rather than stored per post.
 - **Composer draft recovery — persist the in-progress NEW post, never a reply.** A half-written
 post that vanishes on an accidental dismissal or a crash is the failure the reader blames the
 client for, and it is entirely browser-side: autosave ~400ms after every change, keyed per
 account, carrying text, CW/spoiler, visibility, poll state, and only the attachments that
 FINISHED uploading — persist an in-flight upload and the restore presents a spinner that can
 never resolve. Restore when the composer next opens, with a one-line restored notice and a
 discard control so it is never a surprise, and clear on three edges: publish succeeded, the
 reader emptied the composer, and a TTL (48h) so a forgotten draft cannot resurface weeks
 later. Reply and edit drafts are NOT persisted — they are bound to a post id, and restoring
 one without its parent context silently turns a reply into a standalone post; state that scope
 decision rather than discovering it on the public timeline. The clear belongs on the same
 success edge that already tells views a post was created, so one signal sequence covers both.
 - **Wire persistence effects BELOW the values they read.** Adding the autosave effect to a large
 view is where the ordering trap bites: an effect declared above the `const`s it references
 (the reply target or session id derived later in the component body) reads them before
 initialization. The repair is to relocate the block after those declarations — not to rewrite
 the logic or inline the values, both of which lose the debounce or the deps.

 Design details, storage key shapes, paging caps, the divider/pill UX, and the markers
adoption/push semantics: `references/client-side-derived-features.md`.

### GoToSocial-only surfaces most clients ignore

Behind the Mastodon-compatible API sit GTS extras no mainstream client touches — markers,
status `format`, Web Push, and **interaction policies**. These are the differentiators worth
building after the core client works (survey and ranking: `references/frontend-feature-
research.md`). Interaction policies — per-post rules for who may reply, boost, or favourite —
are the ones to reach for first: the status carries them, the composer accepts them, and
enforcement is a client-side gate derived from them, so the feature is entirely yours to
build. Shape, keyword vocabulary, the set-side normalization trap, and the gating rules:
`references/interaction-policies.md`.

### Data portability (import / export)

Mastodon CSV exports vs what GTS's `POST /api/v1/import` actually accepts is a
documented-vs-implemented gap: the handler takes only following/blocks/mutes, silently
drops unparseable rows, rejects a whole file on one ragged row, and offers no job status.
Types, parsing rules, the overwrite trap, and the progress-polling design:
`references/import-export.md`.

**Web push is the other one, and it is the capability gap that separates a web client from a
native app.** The instance advertises its VAPID public key at `GET /api/v2/instance` →
`configuration.vapid.public_key`, the OAuth grant needs the `push` scope, and the client owns
the browser subscription, the per-type alert toggles, and the service-worker handlers while the
instance owns delivery. That split decides how it gets verified: the harness can prove every
leg up to the push service accepting the send (`201 Created` on the instance's own log line),
and the banner itself cannot be proven headlessly at all. Flow, handler shape, verification
ladder, the notification-tap deep-link resolution (the payload's id is the
NOTIFICATION's, and there is no single-notification GET), and the orphaned-subscription trap:
`references/web-push.md`.

### What the other clients ship (feature research)

Before choosing the next feature, read `references/frontend-feature-research.md`: a survey
of Elk, Phanpy, Enafore and Sengi (what each is known for), the full design of Phanpy's
Catch-up digest and the read-state gap it cannot close, the grouped-notification rules, the
GoToSocial-only APIs most clients ignore (markers, status format, interaction policies, web
push), and a ranked shortlist. Catch-up + grouped notifications + markers sync compound:
the read-state mark feeds the digest and markers make it portable across devices.

## 6. Deployment

Static build served by Caddy on the host, systemd **user** unit, exposed through the same
Cloudflare tunnel as the instance: add an ingress rule for the new subdomain to the tunnel
config plus a proxied DNS record. Keep the instance's own tunnel rule and container
untouched. See `expose-local-service` for the unit/Caddy pattern and
`cloudflare-temporary-deploy` for tunnel ingress edits.

- **For a remote-managed tunnel, add the hostname and its DNS record through the API**, not
  by editing the local `config.yml` (a dashboard-managed connector overwrites local config
  on every heartbeat). Create the proxied CNAME (`<host>` -> `<TUNNEL_UUID>.cfargotunnel.com`)
  in the zone via the DNS API, then confirm the host answers before declaring the deploy done.
- **Probe the token's scope with a real call before believing a remembered restriction.**
  A standing note that an infra token cannot do DNS writes was stale here and cost a detour;
  token scopes decay as they are re-issued. One `GET /zones/{zone_id}/dns_records?type=CNAME&name=<host>`
  with the candidate token proves or disproves the claim in a single request, and the API's own
  error is the authoritative answer — never a memory entry.
- **Stale asset at an unchanged URL? Compare ON-DISK bytes against SERVED bytes before
  editing anything.** A tunnel-fronted host serves static files through Cloudflare, which
  caches by file extension on its own TTL (`cf-cache-status: HIT`, `max-age=14400`) whatever
  the origin sets — so a fresh build at the same path gets overwritten by the cached copy,
  and "the old file is still there" is wrong: the old file is not on disk. `curl -sI <url> |
  grep -i cf-cache-status` plus `curl -s <url> | wc -c` settles it in one call.
- **Version the asset reference; do not plan on purging.** Purge needs a cache-scoped token
  and a DNS-scoped one comes back 403, so an asset whose bytes changed has to be a DIFFERENT
  URL (`?v=N` in `index.html` and the web manifest). Full mechanism, and the origin
  `Cache-Control` that keeps it from recurring: `brand-mark-design`.
- **A new Caddy directive belongs INSIDE the site block.** Appending a cache header after the
  block's closing brace puts it outside that block, and the unit fails outright on reload —
  the whole subdomain goes down, which is far worse than the header not applying. Edit inside
  the block, then `systemctl --user reload-or-restart <svc>.service` and confirm with
  `curl -sI https://<host>/ | head -1` before believing the header took.

## 7. Parallel build pattern (multi-module SPA via subagents)

A client is 5+ near-independent surfaces (timelines/thread, compose, notifications,
profile/search, lists/settings). Fan them out — but only in this order:

1. **Land the shared contracts yourself first, and commit them before dispatching.**
   Design tokens/CSS variables, API client + types, OAuth flow, router, app shell, and the
   core components every module composes (status card, media grid, poll). Agents cannot
   code against interfaces that don't exist; fanning out over an unscaffolded repo yields
   N divergent architectures.
2. **Write an `AGENTS.md` conventions doc** — file layout, exact export names, import
   rules, which tokens to use for color/spacing, and the build gate ("leave
   `tsc --noEmit` green"). It is the only shared context agents get.
3. **Disjoint file ownership, stated explicitly per agent.** One agent per view/module
   directory; name the files each owns. Two agents in one file serializes the run.
4. **Keep the mount/integration files for yourself.** App entry, view registry, nav, host
   components, and `index.html` are orchestrator-owned; agents must not edit them. They
   report the mount points they need instead.
5. **Register typed stubs for unwritten modules** in the registry so the build stays green
   while agents are in flight. Agents replace the stub's file, never the registry.
6. **After all agents land, run `pnpm exec tsc --noEmit` yourself.** A reported failure can
   be a cross-agent race — an agent type-checks before a sibling creates the file it
   imports. Verify the merged tree before changing code.
7. **Wire the integration queue in one pass at the end.** Collect every agent's mount
   requests (nav entries and badges, routes, PWA registration, manifest link, host
   components, startup count refreshes) into one list and apply them together once all
   modules are in. An unwired mount point is the expected output of a fan-out, not a
   failure. Then diff the wiring in BOTH directions: every route in the registry needs a
   nav entry (or a written reason it is deep-link-only), and every nav entry needs a route.
   A route with no link ships a working view nobody can reach, and hand-navigating to its
   URL answers "does it work" while never answering "can it be found" — which is why the
   user finds this one and you do not.
8. **Give every spec the same five parts.** Children inherit nothing from your session, so
   the spec must carry the contract, in this order: the exact files it OWNS; the files it
   must READ FIRST (API client, state module, one existing view to copy conventions from);
   the server API shape it must call, quoted verbatim; the build gate it must run and leave
   green; and the forbidden actions (no commit, no deploy) plus a report contract — files
   touched, edge cases handled, assumptions made. A child left to infer conventions
   rewrites; a child given the file list returns a diff.

Writing the composed contracts (status card, media, poll) yourself in step 1 is what makes
the fan-out possible at all.

## 8. Review and verify the merged tree

A fan-out produces integration bugs no single author can see, and every author's
self-report says their module works.

1. **Run an independent review pass over `src/` before shipping** (route it per
   `code-review-routing`). Reviewing with a different model than the one that wrote the
   code is what makes it worth the time; one pass over merged agent output has caught a
   ship-stopping paging bug that every module's author had certified as green. Triage each
   HIGH/MEDIUM finding, fix at the source, rebuild, and re-run the gates before reporting
   done. Triage means checking the proposed FIX, not just accepting the finding: a reviewer's
   diagnosis is usually right while its remedy can invert the semantics of the API it is
   describing. Read the spec (swagger/library source) for every fix that re-implements a
   server rule, keep the spec's version with a comment naming it, and report which findings
   you rejected or deferred with the reason. Reviewer-suggested CSS tokens and symbols must be
   grepped before substitution — the suggested name frequently does not exist and the real
   equivalent is a different token.
2. **Verify against the real instance with a real token in a browser** — login → timeline →
   post → delete. Reading code never tells you which query params the server accepts.
3. **Batch the signed-in walkthrough.** Authenticate once, then cover every view in as few
   browser calls as possible. Each re-auth costs a full OAuth round trip, and a lost
   session is indistinguishable from a client bug.
4. **Reproduce a reported interaction bug through the real controls before changing code,
   on the card shape the user actually hit** (e.g. a post shown inside someone else's
   boost). Then re-run those same controls after the fix to confirm it, and reverse the
   action so no test state is left on the account. Reading the handler is not reproduction;
   the live response shape is what confirms or falsifies the theory.
5. **An empty `localStorage` / signed-out shell between browser calls is the harness browser
   restarting with a fresh profile, not lost app state.** Check the keys — empty means fresh
   profile, so re-authenticate and keep going instead of debugging persistence. Still prove
   persistence once inside a single browser instance. Before re-testing anything after a
   deploy, confirm the page is running the bundle you just built: read
   `document.querySelectorAll('script[src]')` and compare the hashed filename against
   `dist/assets/`. A hash-router SPA has a stale-bundle trap no cache is responsible for:
   pointing the tab at a `#/route` URL on the same origin only changes the fragment, so NO
   document is fetched and the previous bundle keeps executing through every re-test — a
   correct fix then looks inert, and clearing caches and unregistering service workers changes
   nothing because nothing was re-fetched. Force `location.reload()` and re-read the hash
   before concluding anything. The service worker is the other source: one serving navigations
   network-first can still fall back to its cached copy and hand back the previous bundle. So
   treat the stale hash — not the act of navigating — as the signal to reload again. And read
   the document's own response headers before blaming the CDN: `cf-cache-status: DYNAMIC` on
   `/` means the edge is not caching your HTML, so keep looking for the real cause. The restart can land mid-suite, so
   expect the client's own start screen partway through a multi-batch walkthrough and re-run
   the login ladder rather than filing it as an auth regression; when verification spans
   several batches, keep the re-auth path scripted so it costs one call, not a diagnosis.

## 9. Bulk-data import features (CSV into a server importer)

Built as Sidewinder `#/import` (follows, blocks, mutes through GoToSocial's `POST /api/v1/import`; design record `IMPORT.md` in the repo).
What generalises:

- **Probe the server's parser before designing the UI.** Read the handler and the CSV converter, then confirm each rule on a disposable
  instance (`gotosocial-admin` skill, `references/throwaway-instance.md`). The rules that mattered are invisible in the API docs: the
  type is never cross-checked, an overwrite with an all-rejected file wipes the list, one ragged row 400s the file, blank booleans drop
  rows silently.
- **Parse locally, preview, and upload a canonical re-serialisation of the previewed rows, not the raw file.** The server then sees
  exactly what the user saw. Prove the writer by diffing it against the server's own export (byte-identical here).
- **Put destructive-mode guards in several layers** (button disabled, the action function refuses, the confirm button refuses) and test
  each with the others bypassed. A double-click burst must produce ONE request: count `fetch` POSTs, not DOM states.
- **Async importer with no status endpoint:** infer progress from an account-wide counter, label it as inferred, and treat "no
  change" as unknown, never "done". Because the counter is account-wide, the newest job of a type must supersede older live ones, and
  every job must poll with the Api of the session that started it (switching accounts mid-watch must not retarget it). A poll that
  was awaiting the network when its job was re-armed needs a generation token, or it re-arms a second timer.
- **Give up on lack of progress, never on a wall-clock budget you guessed.** The first watcher stopped every job after 15 minutes; a
  real 300-account import ran 40+ minutes (GoToSocial does one row at a time, ~250 s of retries per server that answers 5xx), so the
  panel went stale while accounts were still landing. Measure one real run on the real server before choosing any limit. Shape that
  held up: poll 3 s / 10 s / 30 s by job age, end after an hour with no change plus a 24 h cap, call a job 'quiet' after three polls
  (a fixed 30 s threshold flips to quiet after ONE unchanged poll once polls are 30 s apart), re-poll stored jobs on page load (time
  away counts as idle only if the count really did not move), and ship a 'Watch again' escape. When a limit changes, revive stored jobs
  the old limit cut off (a stored reason that now means something else).
- **Never read archives or JSON into memory**: classify by name and size first.
- **Run axe on every state, not just the live one.** A dimmed 'finished' card used `opacity: 0.75`, which blends every line of text
  into the background (3.6:1 on muted text, needs 4.5). It sat unseen because only running cards were on screen during the axe pass,
  and the ended state is where every import ends up. Dim with a dashed border and a flatter surface token instead.
- **Fast-forward timing tests:** serve the built app from a stub that answers the few endpoints (`scripts/stub-gts.py` in Sidewinder),
  wrap `Date.now`/`setTimeout`/`setInterval` at 60x via `Page.addScriptToEvaluateOnNewDocument` with the clock base persisted in
  localStorage so a reload keeps one clock, and replay the real run's timeline: 100 simulated minutes take under two. The harness
  browser can reset between calls (about:blank, storage and init script gone), so do setup and run in a single call and register the
  clock script only if a rate check says it is not already installed (registering twice multiplies the speed).
- **Native `<dialog>` focus restore:** `prevFocus.focus()` in the unmount cleanup does nothing while the modal is still open (everything
  outside it is inert). Call `dlg.close()` first. The `ListEditDialog` pattern in `Lists.tsx` has the same flaw. Test with a real
  `focus()` before the click and read `document.activeElement` after Escape.
- **Destructive confirmations show exact numbers.** `formatCount` goes compact above 10k; use `formatExact` from `util/time.ts`.
- **Fan-out postmortem.** (1) Subagent summaries misreported three of 22 harness results (`mode=bogus` "accepted", `yes` "treated as
  true", "your claim is wrong") while the raw `results.json` said the opposite: read raw artifacts before writing any finding down.
  (2) A scenario that reuses a precondition (targets already blocked) can turn a real trap into a false "refuted"; re-run the
  corrected scenario yourself. (3) Agents leave invisible characters (U+200C inside a regex class) and em dashes in code; grep the
  merged tree for non-ASCII. (4) In a scripted patch, anchor `str.index` with a start offset: a docstring that also occurs earlier made
  a slice run backwards and duplicated half a module. Commit before scripted patching.
- **External review earns its keep on UI.** Kimi K3 found four real defects in about a minute per batch (a single shared `sendingKey`
  slot, double-activation of the confirm button, a live region re-announcing a changing duration, a missing `role=alert`); Gemini 3.8 on
  the logic modules found nothing after the fixes. Triage each finding against the code: one "HIGH" described a state the page cannot
  reach, though the extra guard was cheap.

## Pitfalls

- **Do not build a proxy for a CORS-open instance.** Verify the header, then call the API
  directly; a proxy adds an auth surface and a failure mode for nothing.
- **Scaffold inside the project directory.** Running `pnpm add` before `package.json`
  exists makes pnpm walk up and install into a parent tree (e.g. `$HOME`), leaving junk
  dependencies in an unrelated manifest. Create the project and its `package.json` first.
- **Never let a subagent edit the shared mount files.** Concurrent edits to `App.tsx`,
  nav, or the registry are the one guaranteed way to make a parallel fan-out slower than
  doing it serially. When a feature genuinely needs a line in one of them, either make that
  edit yourself or assign it to exactly ONE child and tell the others to stay out.
- **A shared view file is a serialization point even when the features are independent.**
  Two children with unrelated briefs often both need the same file (state wiring plus a
  rendering change). If you cannot split it, name that file in BOTH specs, tell each child a
  sibling is editing it, and require each to re-verify its own edits are still present
  before its final build. Lost edits are not hypothetical — a rewrite by a sibling silently
  drops them, and the child that typechecks last is the one that reports green.
- **A subagent's "tsc fails" report is a claim, not evidence.** Re-run the check on the
  merged tree before touching code — cross-agent file races look like real errors.
- **Sanitize server HTML** (DOMPurify) before render; posts are untrusted input from
  remote instances.
- **Relative timestamps, keyboard shortcuts, and focus management belong in the shared
  components** — every module inherits them from there, so retrofitting per view is wasted
  work.
- **Confirm the route before diagnosing a view.** Reading the DOM of the wrong page
  produces a confident but wrong bug report ("search never runs"); assert the current URL
  first, then inspect.
- **Re-navigate for real after a fix.** An on-screen error can pre-date your change — a
  reload of the same URL may hand back the document already in memory. Force a fresh
  navigation to a cache-busting URL before believing what the page shows.
- **Returning from a thread must land on the post the reader left, never the top.** A hash
  router unmounts the timeline on every route change, so the remount refetches and the
  reader loses their place — reported as "back takes me to the top". Keep a module-scope
  snapshot per session+timeline (items, next cursor, an ANCHOR post id + its viewport top,
  short TTL) written in the load effect's cleanup, and seed `useState` from it on mount so
  the restored list paints on frame one. Restore by the anchor card's offset, not raw
  `scrollY` (images above re-lay out at different heights), re-applied in a rAF loop for
  ~1s and cancelled on touch/wheel/key. Capture the anchor on scroll AND in a CAPTURE-phase
  `hashchange` listener: Preact re-renders in a microtask between listeners, so capturing in
  the unmount cleanup measures a list the incoming view has already shifted. Posts that
  arrived while away go behind the pending pill via a `min_id` fetch (gapless, adjacent to
  the newest restored post), and the restore touches no read-state.
- **Jump-to-top uses the two native gestures, both:** re-tapping the ACTIVE nav entry
  (`preventDefault` on the link when `aria-current` would be `page`, since a hash link to the
  current route is a no-op) and tapping the sticky view header via one delegated document
  click handler that ignores taps landing on header controls (`a, button, input, select,
  label, [role=button]`). Instant scroll under `prefers-reduced-motion`. Put it in a shared
  util so every view's header gets it, not just the timeline.
- **Wire the whole card as the tap target for opening the thread, not just its timestamp.**
  A card whose only route into the thread is the relative-time link looks and behaves like a
  dead surface: the reader taps the post body, which is what they were aiming at, and
  nothing happens — and this is reported as "I can't open posts", not as "the link is
  small". Make the card body openable and guard the delegated handler so taps that originate
  on an interactive descendant (links, action bar, poll options, media, content-warning
  toggle) keep their own behaviour, then verify by clicking the post TEXT, on a timeline
  card and on a notification card.
- **A fetch reporting status 0 or "hung" may have been served slowly.** Correlate with the
  instance's logs and request timing before touching client code: a request that completes
  with 200 fifty seconds later is a cold server-side query, not a broken client.
- **Never rely on one global request timeout.** Cold endpoints are real: a federated public
  timeline query on an instance that knows thousands of domains has taken ~2 minutes on the
  first hit and milliseconds afterwards. Per-request timeouts for known-cold endpoints, plus
  an honest "first load can take a minute" hint, beats a blanket abort that turns a slow
  query into a broken view. **Behind a proxy with a hard cutoff (Cloudflare: 524 at 125s) no
  client-side timeout helps**: if the server's warm-up runs on the request and is cancelled
  with it, a cold path longer than the cutoff never warms and every retry restarts from zero.
  Time direct-to-origin vs through the proxy; the fix is server-side (keep it warm from
  localhost, see `gotosocial-admin` "Federated timeline slow / 524"). Search is the other cold endpoint — measured ~19s cold against ~2.7s warm on the same instance — so an "operation was aborted" report on a search box is usually a cold query behind a generic 30s leash, not a broken endpoint. Give search its own long timeout, and when one does fire, name the cause ("search timed out — the instance is still warming up, try again in a moment") instead of surfacing the raw abort text, which reads to the user as a broken feature.
- **Probe a mutation response shape live before wiring it into UI state.** From the
  signed-in page, `fetch` the endpoint with the stored token and print the JSON keys — then
  reverse it (unreblog, unfavourite) so nothing is left behind. Two mutations of the same
  endpoint can return different shapes (wrapper vs original), and no amount of reading the
  handler tells you which.
- **Never write a server response into state without normalizing its shape.** The bug shows
  up as a *missing* card (content vanishes) rather than an error, so it reads as a rendering
  fault and gets hunted in the wrong file. Normalize at the boundary; keep views shape-blind.
- **Leave the account as you found it after live testing.** Undo the boosts, favourites, and
  test posts you created while verifying; a verification run that mutates real federated
  state is not finished until it has reversed itself.
- **A federated test account must be FOLLOWED before its posts reach the home timeline — and
  every read-state, divider, pill, and digest check is computed from home.** A mention from an
  account you do not follow federates, creates a notification, and turns up in search, while
  staying out of home entirely; the digest's emptiness then reads exactly like a broken digest
  and sends you debugging code that is correct. Follow the test account first, confirm
  `following: true` on the relationship before re-running, and unfollow when the run is over.
- **Verification screenshots of a live account are a publishing liability.** Every capture of a
  real timeline, notification list, or profile carries this account's actual posts, handles, and
  read state, and they land in the repo by default when the review pass writes them beside the
  source. Keep that output directory out of version control from the FIRST commit and name it in
  the conventions doc — scrubbing it later means rewriting history. When auditing whether the
  repo is ready to share, inspect the tree and its history, not just the source files.
- **Verify inside a thread whose root your own account authored.** A thread rooted at a
  FEDERATED post can be deleted at the source while you work, and the local copy is tombstoned
  with it — every later navigation to the route answers "Not Found: status has been deleted",
  which reads like a routing bug in the client and sends you debugging code that is fine. When
  a route that worked minutes ago starts answering "deleted", read the raw API response for
  that id before touching the client, then re-point the test at a local root.
- **Never build a picker or list whose only data source can legitimately be empty.**
  `GET /api/v1/custom_emojis` requires auth on GTS and returns `[]` on an instance with no
  custom emoji uploaded, so a composer picker fed only by it opens onto a blank grid — the
  feature reads as broken when the server is simply answering correctly. Ship a built-in
  unicode set (categorised, searchable, inserted as the literal character) and append the
  server's custom emoji in their own section, with custom ones inserted as `:shortcode:`.
- **A built-in emoji set is a vendored dataset, not a hand-written list.** One keyword per
  emoji is a starved index: searching a common word returns a single hit while the droplet,
  wave, and shower emoji that should match sit invisible. Vendor the Unicode CLDR data
  (labels + keyword tags + shortcodes) and trim it with a build script checked into the
  repo, so the set is real coverage and regenerable. Recipe: `references/emoji-picker.md`.
- **Keyword-substring search is the right behavior, quirks included.** Matching tokens with
  `includes` is exactly what makes "water" find watermelon; it also makes "rain" find train
  and Bahrain. Keep it and do not switch to whole-word matching to remove the noise — that
  would break the behavior the user asked for by name.
- **Lazy-load any large static dataset out of the main bundle.** A ~2000-entry set adds
  ~50KB gzipped to first paint for a surface that only exists inside the composer. Use a
  dynamic `import()` fired on picker open (needs `resolveJsonModule` in tsconfig), and read
  the loaded flag during render so the view re-renders when the chunk arrives. Offscreen
  groups stay cheap with `content-visibility: auto` + `contain-intrinsic-size`.
- **Select a fixed subset of a shared list by a stable key, never by array index.** A
  mobile tab bar written as `[ITEMS[0], ITEMS[1], ITEMS[2]]` silently reshuffles the moment
  an entry is inserted into `ITEMS`, and the trailing comments (`// notifications`) keep
  asserting the old mapping while the tabs show something else — a nav change quietly
  rewrites the phone UI. Resolve the subset through `ITEMS.find((i) => i.href === href)`,
  so insertion and reordering cannot touch it.
- **Never leave a results view parked on a tab that can legitimately be empty.** GTS status
  search only covers statuses the account authored or interacted with, so searching a common
  keyword returns `statuses: []` beside 20 accounts and a hashtag — a strip defaulting to
  Posts shows an empty state on top of results the user cannot see, and reads as "search is
  broken" for a server answering correctly. On resolve, select the first tab with a non-zero
  count (`if (!res.statuses.length) setTab(res.accounts.length ? 'accounts' : 'hashtags')`),
  and make the empty-state copy say what the tab actually covers so a genuinely empty tab
  explains itself.
- **Audit shared assets in merged agent output.** An agent asked for an affordance the
  shared icon sheet lacks substitutes the nearest existing asset and never flags it (a heart
  on a "insert emoji" button). List the affordances of the planned feature surface against
  the shared icon/asset library before dispatching, and grep merged output for shared asset
 names used by unrelated features.
 - **Probe `localStorage` by listing its keys, never by reconstructing the key string by
 hand.** Composed namespaces (prefix + session + sub-key) are easy to mistype, and a wrong
 probe returns `null` — indistinguishable from "the feature never persisted". Read
 `Object.keys(localStorage)` and match on the prefix before concluding a feature failed.
 - **Read-state comparisons are string comparisons on time-sortable IDs.** ULIDs and
 fixed-width snowflakes are lexicographically ordered identically to their timestamps, so
 a cursor is a `>` / `<` test and needs no date parsing; storing the ID instead of a
 timestamp also survives clock and timezone changes.
 - **Features that only appear when newer data exists cannot be verified from a screenshot.**
 To confirm an unread divider, a "new since your last visit" marker, or a jump control,
 create the state for real (post through the API), confirm the UI, then delete it. For a
 "since your last visit" surface the state to create is the CURSOR, not the content: reading
 the timeline is exactly what erases the digest, so write the server-side mark backwards (an
 in-page `fetch` with the app's own stored token) and clear the local marks. Recipe:
 `references/client-side-derived-features.md`.

## Verification before reporting done

- `tsc --noEmit` clean on the merged tree; production build succeeds.
- Auth flow exercised against the real instance in a browser (login → timeline → post).
- **Paging actually pages:** click through and confirm the item count grows. An ID-format
  mismatch leaves the control absent while the code looks perfectly correct.
- **`axe` on every live view.** When a contrast failure lands on a shared token, fix the
  token with a computed WCAG luminance rather than the call sites that consume it.
- **A design/lint detector run over `src/`** — zero findings, not "the ones I understood".
- **Mobile-width audit of the deployed client.** A fediverse client is
  phone-first: sweep every route at 390px and 320px for horizontal overflow,
  confirm the composer docks to the bottom as a sheet, confirm it lifts clear
  of the on-screen keyboard when the textarea is focused (the keyboard shrinks
  the visual viewport, not the layout viewport), and confirm content clears the
  fixed tab bar at full scroll. Patterns and probes: `mobile-web-layout`.
- **The brand mark verified at real size and cache-busted.** Favicon, manifest icon, and the
  in-app brand slots must all point at one file; then fetch it from the deployed host with a
  cache-busting `?v=N` and confirm the NEW artwork renders — a plain navigation can be served
  from cache (HTTP or the app's own service worker) and make a deployed change look
  undeployed. Workflow and mark geometry: `brand-mark-design`.
- **Every list, picker, and picker-like surface seen populated with real data on the target
  instance** — an empty state that renders cleanly still hides a data source that returns
  nothing on this deployment.
- **Picker search probed with a common word and confirmed to return many plausible hits**,
  then a click confirmed to insert the literal character at the caret. A set that renders
  fully can still search like a one-trick index.
- **Every primary-nav entry clicked in the deployed client, with its view confirmed to
  render — on EVERY nav surface, phone surfaces at phone width.** URL navigation proves a
  route resolves; only a click-through proves the user can reach it, and a fully working view
  with no nav entry passes every URL-based check. At 390px: enumerate the tab strip, open the
  overflow sheet, click a row and confirm it BOTH navigates and dismisses the sheet, then
  click through to Settings the same way. A rail-only link and a sheet that never opens are
  both invisible to a route-level audit. Tap the compose FAB too and confirm the composer
  opens — at phone width it is the only way to post, so a FAB with a dead handler removes the
  feature while every nav check still passes.
- **The deployed page is running the bundle you just built.** Compare the served
  `script[src]` filename against `dist/assets/` before deciding a fix works or fails — a
  fresh navigation can still be answered from the service worker's cached document, and
  therefore the OLD hashed bundle, which makes a correct fix look inert and sends you
  debugging code that is not executing. When the hash is stale, reload in place until it
  matches, then re-run the check. And put this in the handoff: an INSTALLED PWA keeps the old
  service worker until the app is fully closed and reopened, so name that step when you tell
  the user what to test — otherwise a correct deploy reads back as "your fix didn't work".
- The deployed subdomain serves the app and the instance still serves its own API.
- Every nav entry, badge, route, and shortcut from the integration queue is actually
  mounted — not merely present in a module nothing renders.
- **Read state verified in BOTH directions, and the leftover count explained rather than
  assumed:** load the timeline, then reload two or three times and confirm NO unread pill
  appears (the failure users report); then create a genuinely newer item, force a fresh
  document, and confirm the divider, the count, and that the jump control lands on the newest
  item. When a count survives a reload you expected to clear, read the stored mark out of
  `localStorage` and compare it against the newest card's id before calling it a bug — a
  count can be tracking a real post that landed on the timeline while you were testing.
  Delete the item afterwards.
- **A since-your-last-visit digest verified through BOTH paths:** with a server cursor
  adopted (an idle reload reports nothing new; an old cursor lists everything since it) and
  with NO cursor at all (the fallback range renders). A digest that only ever exercises the
  fallback looks correct indefinitely. **Then the third path, the one the feature exists for:**
  back-date the interaction heartbeat AND the mark, force a fresh document, and confirm the
  returning load did NOT raise either while the digest lists the away-posts. A build that
  renders a correct digest while every load silently re-raises the mark passes the other two
  paths forever, and the reader finds this one.
- **Digest filters verified by COUNT, not by render:** the boosts filter's row count must
  equal the number of rows carrying a boost prefix.
- **Analytics surfaces seen populated with real numbers** — counts, ranked people, hashtags,
  and the embedded top post — not just a clean render with empty placeholders. For a
  performance list, check the sample is big enough for the median to mean something (a two-post
  sample makes every post a multiple of itself) and that a follower trend admits how many days
  it has tracked.
- **A local mute proven by the collapse and then by the reveal, against a live timeline.** Add a
  rule matching a post that is actually on screen, reload for real, and confirm the card became a
  placeholder naming that rule — not absent, and not an ordinary card. Click the reveal and
  confirm the text returns. Then check the two boundaries: a notification from the same account
  still appears (the exemption is what makes the feature safe to use), and the digest row count
  drops by exactly the hidden count the digest reports.
- **A local search index verified by COUNT and by a known-present term:** enable the toggle,
  load a timeline, re-read the stored count, then search a word that appears in a cached post and
  confirm the row count and that the row is the right post; a random term must show the empty
  state, not the previous result set. The tab must be selectable while the server query is still
  in flight — that is the case it exists for, so test it before the server answers.
- **A reply posted from the thread view proven to appear WITHOUT a reload.** Reply through
  the real composer with the thread open and read the reply count and the new row out of the
  DOM once the composer closes, then delete the test reply. A count that only grows after a
  manual refresh is the failure mode, and a refreshed page cannot tell the two apart.
- **Draft recovery proven through both exits, then cleaned up.** Type a draft, close the
  composer WITHOUT posting, reopen it: text, CW, visibility, poll, and completed attachments
  must return. Then hard-reload the document mid-compose — the crash path — and confirm the
  draft survived and still restores. Read the textarea VALUE and the presence of the storage
  key, not the restored toast: a toast auto-dismisses within seconds, so its absence proves
  nothing. Publish one draft and confirm the key is cleared, then delete any remaining test
  keys so the next session's composer does not open holding test text.
- **Reactive attributes read in BOTH states.** Any control whose state derives from a prop or
  a signal — `aria-expanded` on an overflow trigger, an active class on a tab, a disabled
  action button — must be toggled once in each direction and its attribute read both times,
  plus the active mark confirmed after navigating to a destination it covers. A value computed
  once at render, or read from a prop the parent never re-passes, renders identically to a
  correct one in any single static check.
- **Web push proven to the delivery layer, then handed over for the visual.** A subscription
  created in the client, echoed back by `GET /api/v1/push/subscription`, and a real federated
  notification whose send shows as `201 Created` in the instance's own log is the whole of
  harness-verifiable proof. Do not keep chasing the on-screen banner: a headless browser
  renders no notification surface, so `registration.getNotifications()` returns `[]` no matter
  how correct the handler is. Report which legs you proved and ask the user to confirm the
  banner on a real device, with the app closed. **The tap target is verifiable even when the
  banner is not:** build the URL the `notificationclick` handler itself produces, navigate to
  it, and confirm the resolved route and the rendered post — the payload's id is the
  notification's, and it must resolve through the list rather than deep-link as a status.
