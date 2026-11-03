# EchoFeed Shutdown & FeedEcho Hosted Market Context

Gathered 2026-08-22. Use when planning the hosted/multi-tenant version of FeedEcho or
when discussing the competitive landscape for feed cross-posting services.

## What happened

- Robb Knight announced the shutdown of EchoFeed on 2026-08-06
  (https://rknight.me/blog/shutting-down-echofeed/). Service winds down within ~12
  months as final subscriptions expire. New registrations closed, free accounts
  stopped cross-posting, upgrades blocked, subscriptions cancelled at end of billing.
- FeedEcho (this project) was built the same day (2026-08-06) as its replacement.

## Why EchoFeed died (operator post-mortem = requirements doc)

1. **Fetch scale killed the economics**: hundreds of feeds = hundreds of jobs per
   minute; needed multiple servers just for fetching, "unsustainable at $25 a year".
2. **Spam**: email verification did not stop crypto-spam cross-posting hundreds of
   posts/day to Bluesky; no capacity to review every account and feed.
3. **Thin margins**: after taxes, servers, and email, profit was roughly "a couple
   of hours of work" per month, with 4-5 hrs/mo spent on issues.
4. **Life constraints**: two young children.

## Pricing benchmarks (as of Aug 2026)

| Service | Price | Capacity |
|---|---|---|
| EchoFeed Free | $0 | 1 echo, 15-min fetch |
| EchoFeed Pro | $25/yr ($20/yr with omg.lol) | Unlimited echoes, 2-min fetch |
| dlvr.it Pro | $14.99/mo ($9.99/mo annual) | 10 socials, 50 feeds, 5-min checks |
| dlvr.it Plus | $39.99/mo | 15 socials, 75 feeds, EverQueue/bulk |
| dlvr.it Free | $0 | 3 feeds, 10 posts/mo, 6-hr checks |

Conclusion: the cheap-indie niche ($25/yr class, individual bloggers) is vacated by
EchoFeed's shutdown; dlvr.it and friends target publishers at 3-6x the price.

## FeedEcho hosted SaaS plan

Full plan: `~/Documents/Obsidian Vault/Business/FeedEcho Hosted SaaS Plan.md`
(drafted 2026-08-22). Key positions taken:

- Pricing: Pro $25/yr (2-min fetch, unlimited echoes, fair-use cap ~50); free tier
  is an open question with a lean toward paid-only to kill spam.
- Multi-tenancy: Postgres, keep raw SQL (swap data layer, add `user_id` to every
  table, `ON DELETE CASCADE` from users).
- Auth: Argon2, email verification mandatory, sessions via signed cookies.
- Credential security: per-tenant encryption at rest for user Mastodon/Bluesky/SMTP
  credentials (envelope: master key in env/Infisical + per-user data keys).
- Billing: Stripe Billing (Checkout + Customer Portal + webhooks), suspend on lapse,
  never delete data.
- Scheduler: per-tier fetch intervals (free 15 min, pro 2 min), bounded feeds per
  tick, per-user daily post caps, single process; explicit ~1,000 feed ceiling
  before scaling out (that is roughly EchoFeed's death point).
- Positioning/moat: the OSS escape hatch ("if we shut down, you run the same app
  yourself in ten minutes") directly answers the trust trauma of EchoFeed's users.
- Honest math: break-even ~4 paid users; 50 users ≈ $90/mo profit after ~$7/mo
  infra; the binding constraint is support time (each support hour costs ~10
  subscribers at $25/yr).
