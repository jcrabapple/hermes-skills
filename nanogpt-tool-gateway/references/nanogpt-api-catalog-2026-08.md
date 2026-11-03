# NanoGPT live API probe — 2026-08-27

Supersedes `nanogpt-api-catalog-2026-06.md`. Counts are snapshots; the re-probe
recipe at the bottom is the durable part.

## Headline counts

| Catalog | Endpoint | 2026-06 | 2026-08 |
|---------|----------|---------|---------|
| Text models | `GET /api/v1/models` | — | **634** |
| Image models | `GET /api/v1/image-models?detailed=true` | 189 | **218** |
| Video models | `GET /api/v1/video-models?detailed=true` | 121 | **153** |
| Audio models | `GET /api/v1/audio-models` | 71 | **80** |
| Embedding models | `GET /api/v1/embedding-models` | 28 | **27** |
| Moderation models | `GET /api/v1/moderation-models` | n/a | **3** |
| Data API endpoints | `GET /api/v1/data` | n/a | **20** |
| x402 accountless | `GET /api/v1/x402/endpoints` | 6 | **6** |

Moderation models: `omni-moderation-latest` (multimodal),
`mistral-moderation-2603`, `meta-llama/llama-guard-4-12b`.

x402 endpoints: `/api/v1/images/generations`, `/api/v1/images/edits`,
`/api/v1/chat/completions`, `/api/v1/responses`, `/api/v1/data/web/search`,
`/api/v1/data/url/scrape`.

## New since the 2026-06 audit

| Capability | Endpoint | Wrapped as |
|------------|----------|------------|
| Unified Data API | `GET/POST /api/v1/data` | `nanogpt_data` |
| Usage analytics | `GET /api/v1/usage` | `nanogpt_usage` |
| Moderations | `POST /api/v1/moderations` | `nanogpt_moderate` |
| NSFW classification | `POST /api/nsfw/image` | `nanogpt_nsfw_check` |
| AI / plagiarism detection | `POST /api/v1/ai-detection` | `nanogpt_ai_detect` |
| Context memory | `POST /api/v1/memory` | `nanogpt_context_memory` |
| Anthropic token count | `POST /api/v1/messages/count_tokens` | `nanogpt_count_tokens` |
| Video generate + unified status | `POST /api/generate-video`, `GET /api/video/status` | `nanogpt_video_generate`, `nanogpt_video_status` |
| OpenAI-compatible STT | `POST /api/v1/audio/transcriptions` | `nanogpt_stt` |
| Sofya search operations | `POST /api/web` (`operation=fetch/extract/research`) | `nanogpt_web_search` |
| Voice cloning | `POST /api/v1/audio/transcriptions` with `qwen-voice-clone` / `minimax-voice-clone` | not wrapped (async two-step) |
| Facebook / Meta ads | `POST /api/v1/facebook/ads` | via `nanogpt_data` raw path |
| Evals, Teams, TEE attestation, Batch, Responses, Messages | see `llms.txt` | not wrapped |

## Data API catalog (20 endpoints)

`web.search`, `url.scrape`, `firecrawl`, `google_maps.search`,
`google_maps.reviews`, `reddit.scrape`, `linkedin.profile`,
`instagram.profile`, `instagram.posts`, `instagram.reels`, `tiktok.scrape`,
`x.read`, `hunter.discover`, `hunter.domain_search`, `hunter.email_finder`,
`hunter.email_verifier`, `hunter.person_enrichment`,
`hunter.company_enrichment`, `hunter.combined_enrichment`,
`hunter.email_count`.

Dispatch body-style: `POST /api/v1/data {"endpoint": "web.search", "input": {...}}`.
Aliases resolve (`search`, `scrape`, `twitter`, `maps.search`, `ig.posts`, ...).
`GET /api/v1/data/x` returns metadata listing all 26 X/Twitter subpaths.

## Verified request-field shapes

| Endpoint | Required input | Rejected field (was in plugin) |
|----------|----------------|--------------------------------|
| `/api/v1/reddit` | `searches` **or** `startUrls: [{url}]` | `searchTerms`, `redditUrls`, `subreddit` |
| `/api/v1/instagram/{posts,profile,reels}` | `username: [...]` (array; names, profile URLs, post URLs) | `usernames` (works on `/profile` only), `postUrls` |
| `/api/v1/googlemaps/reviews` | `startUrls: [{url}]` **or** `placeIds` | flat `urls` |
| `/api/v1/googlemaps` | `searchStringsArray` \| `startUrls` \| `placeIds` | — |
| `/api/v1/tiktok` | `hashtags` \| `profiles` \| `searchQueries` \| `postURLs` | — |
| `/api/v1/linkedin/profile` | `profileUrls` | — |
| `/api/v1/audio/speech` | `input` (not `text`) | legacy `/api/tts` shim |
| `/api/check-balance` | POST, `x-api-key` header | `GET /api/balance` (404) |

## Enforced `maxTotalChargeUsd` minimums

Measured by sending `maxTotalChargeUsd: 0.0001`:

| Endpoint | Minimum |
|----------|---------|
| `/api/v1/reddit` | $0.11 |
| `/api/v1/tiktok` | $0.60 |
| `/api/v1/googlemaps` | $0.60 |
| `/api/v1/googlemaps/reviews` | $0.60 |
| `/api/v1/instagram/profile` | $0.00286 |
| `/api/v1/instagram/reels` | $0.00803 |

**This is the cheapest field-name test that exists.** Required-input validation
runs *before* pricing validation, so:

- "Provide at least one X" → your field name is wrong.
- "maxTotalChargeUsd must be at least N" → your field name is right, nothing billed.

Omitting the cap entirely lets the run proceed normally.

## Video pricing shape

`GET /api/v1/video-models?detailed=true` returns
`pricing.per_second_by_resolution` (and variants for reference / edit modes).
Range at audit time: `wan-video-22` $0.04/s at 480p → `bytedance/seedance-2.5`
$1.80/s at 4K. `sora-2` is $0.10/s at 720p.

Async flow: `POST /api/generate-video` → `{runId, id, model, status: "pending"}`
→ poll `GET /api/video/status?requestId=vid_...` (`x-api-key` auth) until
`COMPLETED`, then read `data.output.video.url`. A 5s 480p `wan-video-22` job
completed in ~50s (10 polls at 5s).

## Re-probe recipe

```python
import os, requests
H = {"Authorization": f"Bearer {os.environ['NANOGPT_API_KEY']}"}
for p in ["/api/v1/models", "/api/v1/image-models?detailed=true",
          "/api/v1/video-models?detailed=true", "/api/v1/audio-models",
          "/api/v1/embedding-models", "/api/v1/moderation-models",
          "/api/v1/data", "/api/v1/x402/endpoints", "/api/v1/usage"]:
    r = requests.get(f"https://nano-gpt.com{p}", headers=H, timeout=45)
    j = r.json()
    data = j.get("data", j) if isinstance(j, dict) else j
    print(f"{p:45s} HTTP {r.status_code}  n={len(data) if hasattr(data,'__len__') else '?'}")
```

Docs index (walk this, not the landing page): <https://docs.nano-gpt.com/llms.txt>
