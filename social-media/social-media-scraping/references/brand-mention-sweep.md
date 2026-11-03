# Brand / Product Mention Sweep

Finding where a product, project, or brand is being discussed, and answering
"nobody is talking about it" honestly. Run the sources below, keep a status per
source (`hits` / `confirmed zero` / `unverified`), then report from that table.

## Source run order (cheapest first, highest signal first)

| Source | Call | Anonymous? | Notes |
|---|---|---|---|
| Hacker News (stories + comments) | `curl -s "http://hn.algolia.com/api/v1/search?query=<q>&tags=story"` and again with `tags=comment` | yes | Search **comments** too; a mention in a thread is a real mention. `query` is exact-ish, so also try the spaced form of a compound name. |
| Reddit (all of Reddit) | `curl -s -H 'User-Agent: hermes' "https://www.reddit.com/search.json?q=<q>&sort=new&limit=100"` | yes, slow | Also hit the niche subreddit (`/r/<sub>/search.json?q=<q>&restrict_sr=1`). |
| Lobsters | `curl -s "https://lobste.rs/search?q=<q>"` (or `&what=comments`) | yes | Small but exactly the self-hosting audience. |
| Mastodon | hashtag timeline: `curl -s "https://<instance>/api/v1/timelines/tag/<tag>?limit=40"`; instance search `/api/v2/search?q=` | yes | See pitfall below: anonymous search is hashtag-only. |
| Newsletters / directories | e.g. `https://selfh.st/weekly/<YYYY-MM-DD>/`, `https://selfh.st/apps/` | yes | Fetch the edition the user named **and** the ones before it; directories have their own listing pages. |
| GitHub | `https://api.github.com/repos/<owner>/<repo>` (stars, forks, watchers) + `/releases` | yes | Star count and issue traffic are an objective floor on organic reach; release notes are not sentiment. |
| Web / blogs | `web_search` | yes | Exclude the user's own domains with `-site:`; indie bloggers in the niche (e.g. well-known RSS/self-hosting writers) outrank aggregator noise. |
| Bluesky | `app.bsky.feed.searchPosts` | **no** | Anonymous calls are blocked from datacenter IPs — see pitfall. |

## Pitfalls that produce false negatives

**Mastodon anonymous search is hashtag-only.** `/api/v2/search?q=name` with no
auth resolves hashtags, accounts, and exact URLs only. A keyword query returns
an empty `statuses` array whether or not people posted about it. So a zero from
Mastodon search means nothing; the hashtag timeline plus a check of the topic's
own account and its reply threads is what you can actually verify.

**Bluesky's public search requires a session.** `public.api.bsky.app/xrpc/app.bsky.feed.searchPosts`
answers anonymous requests from datacenter IPs with a Cloudflare 403 block page,
and the same block follows you through a second host, a Cloudflare Worker relay,
and reader proxies — the block is on the client IP class, not the origin fetch.
Either authenticate (app password session) to search, or mark Bluesky
unverified. Do not report "no Bluesky mentions": you did not look, you were
refused.

**A control term proves the endpoint works.** Before trusting any zero, run the
same call with a term you know is popular. If the control also returns nothing,
the endpoint/headers/parse is broken, not the world.

**Grep counts need per-file fetch.** When sweeping dated editions, write each
fetch to its own file (`/tmp/ed-<date>.html`) and print the match count next to
the date. A single reused output path silently overwrites every earlier edition
and every count after the last one reads zero.

**Name collisions are common for young products.** Same-name university
projects, unrelated apps, and domain squatters show up in LinkedIn/web results.
Drop them from the report, one line saying what was dropped.

## Report shape (what the user wants back)

1. **Premise correction first**, if the user's stated reason for asking is wrong,
   in one sentence, with the specific thing checked.
2. **Where it is being talked about**: third-party posts and posts, each with
   handle, date, engagement counts, and a short quote; separate the notable
   high-reach mention (a recognized figure in the niche) from the incidental one.
3. **Where it is absent**: only sources that were verified, named as such.
4. **Unverified sources** with the reason (blocked, needs auth), and the concrete
   way to close the gap (authenticated session, or the user checks in-app).
5. **One-line bottom-line read**: volume, tone, and the biggest gap between where
   the product is discussed and where its buyers are.
6. Offer a follow-up: a recurring monitor (`topic-monitor` cron) for the keyword,
   or the single highest-value distribution action you found (an unsubmitted
   newsletter/directory, an unanswered community thread).

Write in the user's voice rules: no em-dashes, plain statements of fact, no
congratulation padding. Engagement numbers and quotes carry the assessment; do
not editorialize about how "exciting" the traction is.
