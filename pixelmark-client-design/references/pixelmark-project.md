# PixelMark Web: project facts

Carried over from the retired `pixelmark` profile (archive: ~/.hermes/backups/retired-profiles/pixelmark-20261012.tar.gz). PixelMark is Jason's side business: demo websites for local businesses in Winchester/Frederick County, VA.

- Code: ~/projects/pixelmark-web/ (site + demos/), deploys to Cloudflare Pages via wrangler.jsonc.
- Ops dir: ~/pixelmark/ (assets, clients, contracts, invoices, prospects, templates, plans).
- Demos: demos/<client-slug>/index.html, one self-contained HTML file, published via here.now (skill: here-now).
- Demo contact forms post to Formspree: https://formspree.io/f/mlgqzdgd
- Demo diversity tracking lives in the pixelmark-client-design skill. Update it after every demo (stance, template, typography, architecture, what the next demo must avoid).
- Published demos: Henry Electric https://zingy-eagle-qazv.here.now/ , Scott Fisher Electric https://karma-saddle-94a4.here.now/
- Business plan (rev. 2026-09-26): ~/pixelmark/plans/2026-09-26-business-plan.md (same content in Obsidian Business/web-design-business-plan.md). Scope: all local businesses; tiers = stale website > Facebook-only > no presence.
- Prospect sweep 2026-09-26: ~/pixelmark/prospects/2026-09-26-broad-sweep.md and .csv (137 verified independents: 17 stale sites, 12 FB-only, 54 none). Call-first list = stale sites, led by Shenandoah Music (c2007) and Quilt & Kaboodle (c2007).
- Pricing (confirmed by Jason 2026-09-26): $500 new 5-page build, $300 stale-site refresh, $25/mo hosting, founding clients $15/mo locked for life. Never race the $99 commodity tier; never publish "undercut everyone" framing. Cold-call outreach failed Aug 2026: use FB Message and walk-ins with live demos.
- Deploy: `CLOUDFLARE_API_TOKEN=$(cat ~/.pixelmark-cf-token) npx wrangler deploy` (token file mode 600, "Edit Cloudflare Workers"). Pricing is live on pixelmarkweb.com. Site title/hero still says "Winchester Trades"; copy pass pending.
- Self-serve editing roadmap (plan section 6): structured content model, then forms editor, then owner-facing AI chat over the same validated fields. Build trigger: 3-5 hosted clients. "Pro Care" upsell $40/mo, never free in the founding tier. No visitor-facing chatbots.

## Preferences
- PixelMark's OWN site: Airbnb-style warm design (#ff385c, DM Sans, rounded cards) with a dark mode toggle. Not Linear-style dark-only.
- Client demo sites must look distinct from PixelMark's site and from each other.
- Client-facing copy must sound human: no AI-isms, no "not X but Y" reversals, no em-dashes.
