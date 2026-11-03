---
name: nanogpt-tool-gateway
description: "Complete NanoGPT tool gateway setup for Hermes Agent — replaces Nous Tool Gateway with NanoGPT-backed tools for image/video gen, TTS/STT, embeddings, reranking, image editing, web search & research, scraping, social media, moderation, and spend analytics. v2.0 (audited 2026-08-27): 32 tools, unified Data API dispatch, 218 image models, 153 video models, 634 text models."
version: 2.0.0
author: Jason Crabtree
metadata:
  hermes:
    tags: [nanogpt, tool-gateway, image-gen, video-gen, tts, embeddings, rerank, image-edit, web-search, web-scraping, moderation, plugins]
---

# NanoGPT Tool Gateway

> **Canonical source is the repo:** [`jcrabapple/hermes-nanogpt`](https://github.com/jcrabapple/hermes-nanogpt)
> — `hermes plugins install jcrabapple/hermes-nanogpt` gives you the image gen
> provider + all 32 tools in one package. As of v2.0 the repo is canonical and
> the live `~/.hermes/plugins/nanogpt/` is installed from it.
>
> The repo regenerates `tools.py` from the local production plugin via
> `build_tools.py`, so the audit patches are reproducible instead of
> hand-applied. Run `python3 verify_live.py` after any change — it exercises the
> tools against the live API and checks that every JSON schema property maps to
> a real handler argument.

Replaces the Nous Research Tool Gateway with NanoGPT API-backed tools. All billing consolidated to NanoGPT.

## Two deployments, one codebase

| Location | Contents | Status |
|----------|----------|--------|
| `~/projects/hermes-nanogpt` (→ GitHub) | `__init__.py`, `image_gen.py`, `tools.py` (23), `tools_platform.py` (7), `tools_video.py` (2) | canonical, v2.0 |
| `~/.hermes/plugins/nanogpt/` | installed from that repo: package plugin with `tools.py`, `tools_platform.py`, `tools_video.py`, `image_gen.py` | **live, v2.0** |

**Consolidation done (2026-10-18):** the old two-plugin local setup
(`nanogpt-tools/` flat `__init__.py` + `image_gen/nanogpt/`) was removed and
replaced by the single `nanogpt` package plugin. Anything that imports the old
flat layout (`sys.path.insert(..., plugins/nanogpt-tools); import __init__`)
must instead load `~/.hermes/plugins/nanogpt/tools.py` by file path — the tools
(`_nanogpt_embeddings`, `_nanogpt_rerank`, …) live in `tools.py`, and
`__init__.py` is now a package module with relative imports that cannot be
imported standalone. The plugin's `_api_key()` reads `os.environ` only, so
export `NANOGPT_API_KEY` (from `~/.hermes/.env`) before calling tool functions
from a script outside the Hermes process.


## The four field-rename bugs (fixed in v2.0)

NanoGPT renames request fields while keeping endpoint paths stable. Every one of
these returned HTTP 400 on *every* call, silently, for months. Check for this
class first when a scraper tool "stops working":

| Tool | Was sending | API wants |
|------|-------------|-----------|
| `nanogpt_reddit_scraper` | `searchTerms`, `redditUrls`, `subreddit` | `searches`, `startUrls: [{url}]` |
| `nanogpt_instagram_scraper` | `usernames`, `postUrls` | `username: [...]` (array; takes usernames, profile URLs, post URLs, reel URLs interchangeably) |
| `nanogpt_google_maps_reviews` | `urls` | `startUrls: [{url}]` (or `placeIds`) |
| `image_gen` | whitelisted model against a 9-entry dict | any of 218 live model IDs |

`usernames` still works on `/api/v1/instagram/profile` only — which is exactly
why the Instagram tool looked healthy in spot checks while `posts` and `reels`
were dead.

## Architecture

One package plugin in `~/.hermes/plugins/` (consolidated 2026-10-18 — the old
`nanogpt-tools/` flat `__init__.py` + `image_gen/nanogpt/` layout was removed;
`~/.hermes/plugins/nanogpt-tools/` no longer exists and the legacy
`image_gen/nanogpt/` directory left on disk is DISABLED in config):

```
~/.hermes/plugins/nanogpt/     # Single package plugin (kind: standalone + image-gen provider)
├── plugin.yaml
├── __init__.py                # register(): image gen provider + 32 tools
├── image_gen.py               # provider, live 218-model catalog w/ cache
├── tools.py                   # 23 core tools (GENERATED — edit build_tools.py)
├── tools_platform.py          # 7 platform tools (Data API, usage, safety, memory)
└── tools_video.py             # 2 video tools
```

## Required Environment Variables

Add to `~/.hermes/.env`:

```bash
# NanoGPT API key (used by both plugins and TTS)
NANOGPT_API_KEY=sk-nano-...

# OpenAI-compatible TTS routed through NanoGPT
VOICE_TOOLS_OPENAI_KEY=sk-nano-...
OPENAI_BASE_URL=https://nano-gpt.com/api/v1
```

## Config Changes

### To apply (use `hermes config set` or edit `~/.hermes/config.yaml`):

```yaml
# Disable all Nous gateway flags
web:
  use_gateway: false

tts:
  provider: openai           # Uses VOICE_TOOLS_OPENAI_KEY → NanoGPT
  use_gateway: false

browser:
  use_gateway: false
  cloud_provider: local       # Uses Camoufox or local Chromium

image_gen:
  provider: nanogpt
  use_gateway: false
  model: flux-2-klein-9b      # Default model

# Enable the plugins
plugins:
  enabled:
    - image_gen/nanogpt        # Image gen provider
    - nanogpt-tools            # All NanoGPT-backed tools
```

### When Nous subscription expires
When the subscription lapses, the `web.use_gateway` and `browser.use_gateway` flags being `false` means the agent won't try the gateway. The native `web_search`/`web_extract` tools fall back to whatever backend key is set (Exa, Tavily, etc.), while the `nanogpt_*` tools always route through NanoGPT.

## Tools Provided (v2.0.0 — 32 tools)

### Image Generation (`image_gen` → `nanogpt` provider)

Uses NanoGPT's OpenAI-compatible `/v1/images/generations` endpoint with `NANOGPT_API_KEY`.

| Config key | Description |
|------------|-------------|
| `image_gen.provider: nanogpt` | Sets NanoGPT as active provider |
| `image_gen.model` | Default: `flux-2-klein-9b`. Override per-call via `model` param |
| `NANOGPT_IMAGE_MODEL` | Env var override for model |

**Curated 9-model default catalog** (in `image_gen/nanogpt/__init__.py`):
- `flux-2-klein-9b` — Fast, good default (~$0.01/image)
- `flux-pro` — Higher fidelity
- `recraft-v4-pro` — Vector-style, graphic design
- `ideogram-v3` — Strong prompt adherence + typography
- `gpt-image-1` — OpenAI quality
- `dall-e-3` — High-quality, creative
- `hidream` — High-res details
- `bagel` — Text-to-image + image-to-image
- `sd-arlimix-v1` — Artistic transformations

**The full NanoGPT catalog is much larger (218 models verified live as of 2026-08-27):**
GPT Image 1.5/2/Mini, Flux 2 (turbo/flash/dev/flex/pro/max), Imagen 3/4/4-Ultra/4-Fast, **Midjourney**, **nano-banana** (Pro/Pro-Ultra/2-Fast/Edit variants), Qwen Image 2.0/Max, Wan 2.6/2.7, Seedream v3–v5, Krea 2 Large/Medium, **minimax-image-01**, and many more. As of v2.0 the provider accepts **any** model ID — the curated 9 are display hints, and `list_models()` fetches the live catalog. Discover with `nanogpt_list_models(category="image")` or `GET /api/v1/image-models?detailed=true`.

### Text-to-Speech (`tts.provider: openai`)

Built-in TTS provider. Routes through NanoGPT via:
- `VOICE_TOOLS_OPENAI_KEY` set to NanoGPT API key
- `OPENAI_BASE_URL=https://nano-gpt.com/api/v1`
- Config: `tts.openai.model: gpt-4o-mini-tts`, `tts.openai.voice: alloy`

The `nanogpt_tts` plugin tool (below) provides direct access with 80 audio models including music and SFX.

### Plugin Tools (all prefixed ``nanogpt_``, v2.0)

All tools check for `NANOGPT_API_KEY` and only register when it's set.

| Tool | NanoGPT Endpoint | Notes / Cost |
|------|------------------|--------------|
| `nanogpt_web_search` | `POST /api/web` (Linkup) | $0.006 standard, $0.06 deep |
| `nanogpt_web_extract` | `POST /api/scrape-urls` (Firecrawl) | $0.001/URL |
| `nanogpt_web_crawl` | `POST /api/v1/firecrawl` | Variable |
| `nanogpt_youtube_transcribe` | `POST /api/youtube-transcribe` | $0.01/video |
| `nanogpt_translate` | `POST /api/v1/chat/completions` | ~$0.001; **v1.1**: default model `minimax/minimax-m3`, override with `model` param |
| `nanogpt_embeddings` | `POST /api/v1/embeddings` | **NEW v1.1**. 27 models. `text-embedding-3-small` $0.02/1M, BGE $0.01/1M. Supports dim reduction + base64 encoding. Up to 2048 strings per call. |
| `nanogpt_rerank` | `POST /api/v1/embeddings` + cosine | **NEW v1.1**. Embeds query+docs, scores by cosine. Default `BAAI/bge-large-en-v1.5`. Returns top-N. |
| `nanogpt_image_edit` | `POST /api/v1/images/edits` | **NEW v1.1**. 60+ i2i models, multi-image, inpainting (mask), upscaling. JSON inputs (data URLs or local file path). |
| `nanogpt_x_search` | `GET /api/v1/x/search` | ~$1.375 est |
| `nanogpt_x_user` | `GET /api/v1/x/user` | ~$0.50 est |
| `nanogpt_instagram_scraper` | `POST /api/v1/instagram/{posts,profile,reels}` | **v2.0**: `target=posts\|profile\|reels`. Field is `username` as an ARRAY. |
| `nanogpt_tiktok_scraper` | `POST /api/v1/tiktok` | ~$0.60 est |
| `nanogpt_reddit_scraper` | `POST /api/v1/reddit` | ~$0.11 est. **v2.0**: `searches` / `startUrls` |
| `nanogpt_google_maps` | `POST /api/v1/googlemaps` | ~$0.60 |
| `nanogpt_google_maps_reviews` | `POST /api/v1/googlemaps/reviews` | ~$0.60, min cap $0.60. **v2.0**: `startUrls` |
| `nanogpt_stt` | `POST /api/v1/audio/transcriptions` | From $0.0005/min (Whisper-Large-V3). **v2.0**: multipart upload for local files, `/api/transcribe` fallback for async models |
| `nanogpt_tts` | `POST /api/v1/audio/speech` | **v1.1**: migrated to canonical OpenAI-compatible path. 80 models: Kokoro-82m ($0.001/1k chars), gpt-4o-mini-tts ($0.0006/1k chars), ElevenLabs V2.5/V3, MiniMax-Speech 2.6/2.8, music (Mureka, ACE-Step, Lyria 3), SFX (Mirelo SFX 1.6). **v2.0**: saved file named from the returned bytes, not the requested format |
| `nanogpt_check_balance` | `POST /api/check-balance` | **v1.1**: migrated to correct endpoint. Returns `usd_balance`, `nano_balance`, `nanoDepositAddress`. Uses `x-api-key` header (not Bearer). |
| `nanogpt_list_models` | `GET /api/v1/{models,image-models,audio-models,video-models,embedding-models,moderation-models}` | **NEW v1.2**. Free (not billed). `category` = text/image/audio/video/**embedding**/**moderation**, optional `detailed` + `audio_type` (tts/stt/all). Live counts 2026-08-27: 634 text, 218 image, 153 video, 80 audio, 27 embedding, 3 moderation. 500-entry cap with `truncated` flag. |
| `nanogpt_chat` | `POST /api/v1/chat/completions` | **NEW v1.2**. General-purpose chat to any model. Default `minimax/minimax-m3`. Params: `messages` (array of role/content), `model`, `temperature`, `max_tokens`, `include_usage`. |
| `nanogpt_hunter` | `POST /api/v1/hunter` | **NEW v1.2**. Hunter.io email find/verify/enrich via NanoGPT billing. `endpoint` = endpoints/discover/domain-search/email-finder/email-verifier/people/find/companies/find/combined/find + `params` dict (e.g. `{"domain": "stripe.com", "limit": 10}`). |
| `nanogpt_vision` | `POST /api/v1/chat/completions` (image content) | **NEW v1.2**. Image analysis. Accepts `image_url(s)`, `image_data_url(s)`, or `image_path(s)` (local files auto-converted to data URLs). Default `zai-org/glm-4.6v` (fast/cheap); `gpt-4o` more accurate. Optional `image_detail` (low/high/auto). |
| `nanogpt_data` | `GET/POST /api/v1/data` | **NEW v2.0**. Unified Data API. No args → lists the 20-endpoint catalog. `endpoint="web.search"` + `payload={...}` → body-style dispatch. `endpoint="/api/v1/facebook/ads"` → raw-path passthrough for endpoints with no catalog ID (also reaches all **26** X/Twitter endpoints). Pass `max_charge_usd` on scraper runs. **This is the anti-drift tool** — new upstream endpoints work without a plugin release. |
| `nanogpt_video_generate` | `POST /api/generate-video` | **NEW v2.0**. 153 video models (Sora 2, Veo, Wan, Kling, Runway, Seedance, Pixverse). Async: returns `runId`, or `wait=True` to block. Default `wan-video-22`. |
| `nanogpt_video_status` | `GET /api/video/status` | **NEW v2.0**. Unified polling across every video backend by `runId`. Returns IN_QUEUE / IN_PROGRESS / COMPLETED / FAILED plus the video URL and final cost. |
| `nanogpt_usage` | `GET /api/v1/usage` | **NEW v2.0**. Free. Spend, requests, and tokens for the current API key, grouped by `day` / `model` / `day,model`. Optional `from_date`/`to_date` (UTC, must be paired, ≤366 days). Aggregates only — no prompts or per-request rows, and scoped to one key. |
| `nanogpt_moderate` | `POST /api/v1/moderations` | **NEW v2.0**. OpenAI-compatible text + image safety classification. 3 models (`omni-moderation-latest` is multimodal). `list_models=True` returns the catalog. |
| `nanogpt_nsfw_check` | `POST /api/nsfw/image` | **NEW v2.0**. Binary NSFW gate, ≤10 images/call, ~$0.0015/image, `x-api-key` auth. Much cheaper and faster than a vision model for gating. Accepts URLs, data URLs, or local paths. |
| `nanogpt_ai_detect` | `POST /api/v1/ai-detection` | **NEW v2.0**. Pangram-backed. `mode="ai"` or `"plagiarism"`. ~$0.01. Needs a few hundred words — short snippets score as AI. |
| `nanogpt_context_memory` | `POST /api/v1/memory` | **NEW v2.0**. Compresses a conversation into one memory message with no model inference. $5/1M in, $10/1M out. Short conversations return unchanged (nothing to compress). |
| `nanogpt_count_tokens` | `POST /api/v1/messages/count_tokens` | **NEW v2.0**. Free. Anthropic-format input token estimate for context budgeting before a large call. |

## NanoGPT Capabilities Not Yet Exposed as Tools

These are supported by the API but not wrapped in a plugin tool. Use via `terminal` + `requests` if needed:

| Capability | Endpoint | Notes |
|------------|----------|-------|
| **Anthropic Messages API** | `POST /api/v1/messages` | Drop-in for Anthropic SDK clients |
| **OpenAI Responses API** | `POST /api/v1/responses` | Stateful (`previous_response_id`), background mode, BYOK encryption, function calling |
| **Voice cloning** | `POST /api/voice-clone/{minimax,qwen}` + `/status` | Async two-step: submit → poll. MiniMax returns a reusable `customVoiceId` for its TTS models; Qwen returns a speaker embedding URL. |
| **Normalized Image API** | `POST /api/v1/images` | JSON-only t2i/i2i with `input_references`; `GET /api/v1/images/models/{id}/endpoints` exposes per-model params. `image_gen` uses the OpenAI-compatible `/v1/images/generations` path instead. |
| **Video extend** | `POST /api/v1/video/extend` | Extend a Midjourney video (taskId + index) |
| **Batch API** | `POST /v1/batches` | High-volume async chat jobs |
| **Evals / observability** | `/api/v1/evals/*` | Prompt + model experiments, frozen datasets, versioned scorers, traces |
| **Teams** | `/api/v1/teams/*` | Shared billing and member management |
| **TEE attestation** | `/api/v1/tee/{attestation,signature}` | Verify enclave-backed model runs |
| **Inline moderation** | request flag | Paid input safety preflight before generation (vs. calling `nanogpt_moderate` yourself) |
| **x402 Accountless Payments** | `GET /api/v1/x402/endpoints` | Pay per call with Nano (XNO) or USDC on Base, no API key needed for 6 endpoints. **Lightning/L402 is NOT supported** — do not assume otherwise. |
| **Provider selection** | Header `X-Provider: <name>` | Forces a specific backend. Bypasses subscription coverage (always paygo). |
| **Model routing suffixes** | `model:fast` / `:cheap` / `:throughput` / `:latency` / `:tools` / `:floor` | One-off routing preferences per request. Web search suffixes too: `:online`, `:online/sofya`, `:online/exa-deep-reasoning`, `:online/brave` |
| **TEE/ prefix** | e.g. `TEE/openai/gpt-5.2` | Models running inside verified trusted execution enclaves |
| **Alternative domains** | `ai.bitcoin.com`, `bcashgpt.com`, `cake.nano-gpt.com` | Same endpoints, different branding. Set via `NANOGPT_BASE_URL` env var |

## Using the Tools

All plugin tools are auto-discovered by Hermes when the plugin is loaded. Use them by describing the task naturally — the agent will pick the right tool based on descriptions:

- "Search the web for latest AI news" → `nanogpt_web_search`
- "Get the transcript of this YouTube video: https://..." → `nanogpt_youtube_transcribe`
- "Find restaurants in New York on Google Maps" → `nanogpt_google_maps`
- "Search X for posts about Hermes Agent" → `nanogpt_x_search`
- "Scrape Reddit for posts about hermes agent" → `nanogpt_reddit_scraper`
- "Translate this to Spanish: Hello world" → `nanogpt_translate` (or pass `model` to override)
- "Embed this text for semantic search" → `nanogpt_embeddings`
- "Rank these documents by relevance to: who is Jason Crabtree" → `nanogpt_rerank`
- "Edit this image: turn it into a watercolor sunset" → `nanogpt_image_edit`
- "Read this image aloud" → `nanogpt_tts` (text from a previous step) or built-in `/voice` for short snippets
- "Check my NanoGPT balance" → `nanogpt_check_balance`

## TTS Provider Options

The built-in `/voice tts` command uses `tts.provider` from config:
- `openai` — Routes through NanoGPT via `VOICE_TOOLS_OPENAI_KEY` + `OPENAI_BASE_URL`
- `edge` — Free, no API key, uses Edge TTS (fallback if OpenAI fails)

The `nanogpt_tts` plugin tool offers 80 models (Kokoro, OpenAI, ElevenLabs, MiniMax-Speech, music, SFX) but is a tool call, not the built-in `/voice` command. Both can coexist.

## Pitfalls

- **Requires `/reset` after config changes:** Tool changes and plugin registrations only happen at session start.
- **Plugin enabled in config but tools not showing:** Ensure `NANOGPT_API_KEY` is set in `.env` and run `hermes gateway restart` if running in gateway mode.
- **`OPENAI_BASE_URL` affects all OpenAI SDK calls:** Setting it to NanoGPT means any tool that uses the OpenAI Python SDK goes through NanoGPT. Currently only the built-in TTS uses this path.
- **Native web tools still use Exa:** The built-in `web_search`/`web_extract` tools use `web.backend: exa` (your Exa key). The `nanogpt_web_search`/`nanogpt_web_extract` plugin tools are separate — use those for NanoGPT billing. Both can coexist.
- **Plugin vs native tool naming:** Don't confuse `web_search` (native, Exa-backed) with `nanogpt_web_search` (plugin, NanoGPT-backed). The descriptions make the distinction clear.
- **Translate model selection matters:** The default `minimax/minimax-m3` is the current-gen model. For the cheapest reliable option, pass `model="google/gemini-2.5-flash"`. Avoid `xiaomi/mimo-v2.5-pro` for translation — it has documented hang/empty-content issues on large inputs (see `references/nanogpt-mimo-v2.5-pro-quirks.md` and `nanogpt-model-pitfalls.md`).
- **TTS model/voice compatibility:** Not all voices work with all models. Kokoro uses `af_bella`/`am_adam`/etc., OpenAI uses `alloy`/`echo`/`fable`/`onyx`/`nova`/`shimmer`, ElevenLabs uses any voice ID, music models ignore `voice` entirely.
- **Rerank uses cosine similarity, not a true cross-encoder:** NanoGPT has no dedicated rerank endpoint, so `nanogpt_rerank` embeds query+docs and scores by cosine. It's an approximation of a true reranker (BGE-reranker-large via embeddings gives the best signal but is still not a cross-encoder). For top-tier accuracy you'd need a self-hosted cross-encoder.
- **Image edit cost:** A single `gpt-image-1` edit runs ~$0.04. For iteration, use cheaper models like `nano-banana-edit` or `gemini-flash-edit`.
- **Image edit base64 sizing:** Base64-encoded payloads are ~33% larger than binary. The `image_path` helper handles encoding automatically.
- **Billing consolidation:** Image gen, TTS, YouTube, social scraping, web crawling, embeddings, and image edits all bill through NanoGPT. Native web search still uses Exa unless you explicitly use `nanogpt_web_search`. To go fully NanoGPT, always include "use NanoGPT" in your prompt or call the `nanogpt_*` tools directly.
- **NanoGPT `/v1/chat/completions` does NOT support all models listed in `/v1/models`:** Some models (e.g. Qwen variants like `Qwen/Qwen2.5-7B-Instruct`) appear in the catalog but return 400 when used with `/v1/chat/completions`. Always prefer well-supported models like `gpt-4o-mini`, `minimax/minimax-m3`, or `google/gemini-2.5-flash` for chat completions unless you've tested the specific model. NanoGPT's model catalog is the full union of all backends — the chat endpoint is a subset.
- **NanoGPT API domain — use `nano-gpt.com/api`, not `api.nanogpt.co`:** The endpoint `https://api.nanogpt.co/` exists but has TLS/SNI issues (`SSL: TLSV1_UNRECOGNIZED_NAME`) that cause connection failures. Always use `https://nano-gpt.com/api/v1/...` for all calls. The older co domain is a legacy alias that intermittently fails.
- **Deprecated endpoints may keep working — still migrate:** NanoGPT's old `/api/tts` (field `text`) and `/api/balance` (was 404) paths illustrate two failure modes. A 200 from a deprecated path is **not** a signal it's safe to leave — the field shape, auth header, or supported parameter set may differ. Use the canonical paths the docs prefer (`/api/v1/audio/speech` with field `input`, `POST /api/check-balance` with `x-api-key`). When the audit checklist says "legacy but still works," file the migration, don't ignore it.
- **Hardcoded model catalogs go stale fast:** The 9-model image catalog in `image_gen/nanogpt/__init__.py` covers ~5% of the 189 live models. The "9 of 189" gap is the same trap that any hardcoded catalog hits within months. For catalogs you don't control, fetch and cache at startup (`GET /api/v1/image-models?detailed=true`), don't hardcode. See `references/plugin-api-audit-checklist.md` for the full methodology.
- **`nanogpt_list_models` is now the fetch path — prefer it over hardcoding:** The v1.2 `nanogpt_list_models` tool wraps the four free catalog endpoints (text/image/audio/video). Use it to discover valid model IDs instead of hardcoding names in prompts/cron jobs. The embeddings catalog (`GET /api/v1/embedding-models`) is a separate fifth endpoint not covered by this tool.
- **Vision remote URLs are flaky — prefer local paths or data URLs:** `nanogpt_vision` passes `image_url` straight through to the model backend, and some hosts (e.g. certain wikimedia URLs) return `all_fallbacks_failed` while others (unsplash, raw.githubusercontent) work fine. Local file paths (`image_path`) are converted to base64 data URLs server-side and are the most reliable. If a remote URL fails, download it and pass the local path.
- **Chat model selection: not every catalog model works with `/v1/chat/completions`:** `nanogpt_chat` defaults to `minimax/minimax-m3` (verified working). An `all_fallbacks_failed` error means either a transient outage or an unsupported/chat-incompatible model — retry or switch to `gpt-4o-mini`/`gpt-4o`. This is the same catalog-union trap as the translate tool, now documented explicitly in the chat tool.
- **Hardcoded model *names* in chat workflows (translate, summarize) are silent-drift bugs:** A cron job using `model=X` will keep working even when X is two versions stale — you pay the new model's price for the old model's behavior, with no error to alert you. The translate tool's `minimax/minimax-m2.7` → `minimax/minimax-m3` bump (2026-06-03) was exactly this class of bug. Always expose `model` as a parameter on plugin tools that hit chat completions, even if you set a default.
- **`nanogpt_reddit_scraper` tool is BROKEN as shipped in v1.2 — API requires `searches`/`startUrls`, not `searchTerms`:** Fixed in repo v2.0. The v1.2 plugin at `~/.hermes/plugins/nanogpt-tools/__init__.py` sends `payload["searchTerms"]`, which the live API rejects with HTTP 400 "Provide at least one Reddit URL or search term." Correct payload: `{"searches": ["query"], ...}` for term search, or `{"startUrls": [{"url": "https://www.reddit.com/r/<sub>/search/?q=...&restrict_sr=1&sort=new"}]}` for subreddit-scoped search. Auth `Authorization: Bearer`. Response: `{"object": "reddit.scrape", "status": "SUCCEEDED", "items": [...]}`, item keys `url`, `dataType` ("post"/"community"), `title`, `body`, `communityName`, `createdAt`, `username`, `id`, `upVotes` (no `score`). See `references/nanogpt-social-scraper-api-format.md`.
- **Instagram's target field is `username` as an ARRAY, and it is not optional-plural:** `usernames` works on `/api/v1/instagram/profile` but 400s on `/posts` and `/reels`. A single string 400s too — `{"username": "nasa"}` fails, `{"username": ["nasa"]}` works. The same array accepts usernames, profile URLs, post URLs, and reel URLs interchangeably, so there is no separate `postUrls` field. This partial-compatibility pattern (legacy name surviving on one of three sibling endpoints) is why spot-checking one endpoint is not a test.
- **TTS ignores `response_format` and may return WAV — never trust the extension you asked for:** `Kokoro-82m` answers `response_format: "mp3"` with `Content-Type: audio/x-wav` and RIFF bytes. v1.2 saved those bytes as `.mp3`, which then broke `nanogpt_stt`: its multipart upload guessed MIME from the extension, and `/api/v1/audio/transcriptions` rejected the mismatch with HTTP 400 "Audio validation failed". Fixed in v2.0 by sniffing magic bytes on both the save and the upload. Any two tools that hand files to each other need content-based typing, not extension-based.
- **STT model IDs are not interchangeable across the OpenAI-compatible path:** on `POST /api/v1/audio/transcriptions`, `Whisper-Large-V3` ($0.001 for 3.5s) and `whisper-1` ($0.002) both accept a WAV/MP3 upload, but `gpt-4o-mini-transcribe` returns 400 "Audio file might be corrupted or unsupported" for the same file. Use `nanogpt_list_models(category="audio", audio_type="stt")` (17 models) and prefer `Whisper-Large-V3`.
- **Some scraper endpoints enforce a MINIMUM `maxTotalChargeUsd`:** `/api/v1/googlemaps/reviews` rejects anything under `0.6` with "maxTotalChargeUsd must be at least 0.6." A cap that is too low looks exactly like a malformed payload, so surface the response body before concluding the payload shape is wrong. v2.0 appends the API response text to every request error for this reason — a bare "400 Client Error: Bad Request" is unactionable and reads like a plugin bug.
- **Apify-backed scrapers are unbounded by default — always cap them:** Reddit, TikTok, Instagram, LinkedIn, and both Maps tools bill per item with result limits up to 5,000. v2.0 exposes `max_charge_usd` on all of them. Without a cap, "find some posts about X" can run into dollars.
- **`GET /api/v1/data/<id>` returns endpoint METADATA instead of dispatching:** for endpoints that do not support GET, the Data API path answers a GET with the public metadata object. `GET /api/v1/data/x` is the most useful of these — it lists all 26 X/Twitter endpoints, which is the only place that inventory is published.
- **Verify schema-property ↔ handler-argument mapping, not just imports:** a JSON schema property with no matching handler kwarg raises `TypeError: got an unexpected keyword argument` at *call* time, with a clean import and a clean compile. `verify_live.py` asserts this mapping for all 32 tools; it is the cheapest test in the repo and catches the most embarrassing failure.
- **Live catalog counts drift fast — re-probe, do not cite from memory:** 2026-06 → 2026-08 went 189→218 image, 121→153 video, 71→80 audio, 28→27 embedding models, and text models reached 634. Any number in this skill is a snapshot; `nanogpt_list_models` is the source of truth.

## File Locations

```
~/projects/hermes-nanogpt/                             # CANONICAL (v2.0, GitHub jcrabapple/hermes-nanogpt)
├── plugin.yaml                                        # manifest, kind: standalone
├── __init__.py                                        # register(): image gen provider + 32 tools
├── image_gen.py                                       # provider, live 218-model catalog w/ cache
├── tools.py                                           # 23 core tools (GENERATED — edit build_tools.py)
├── tools_platform.py                                  # 7 platform tools (Data API, usage, safety, memory)
├── tools_video.py                                     # 2 video tools
├── build_tools.py                                     # regenerates tools.py + applies audit patches
├── smoke_test.py / verify_live.py                     # live tests (~$0.30 each)
└── CHANGELOG.md                                       # audit findings per version

~/.hermes/plugins/nanogpt/                              # LIVE, installed from the repo (v2.0)
~/.hermes/plugins/image_gen/nanogpt/__init__.py         # LEGACY, disabled in config (old v1.2 provider)
~/.hermes/.env                                          # NANOGPT_API_KEY, VOICE_TOOLS_OPENAI_KEY, OPENAI_BASE_URL
~/.hermes/config.yaml                                   # Plugin enables, provider config, gateway flags
```

**`tools.py` is generated.** Edit `build_tools.py` and re-run it, or your change
disappears on the next rebuild.

## Related Skills

- `home-lab/nanogpt-tool-gateway` — this file
- `home-lab/nanogpt-tool-gateway/references/nanogpt-api-catalog-2026-08.md` — **current** probe data: catalog counts, verified request-field shapes, enforced `maxTotalChargeUsd` minimums, video pricing/async flow, re-probe recipe.
- `home-lab/nanogpt-tool-gateway/references/nanogpt-api-catalog-2026-06.md` — superseded prior probe data (image/video/audio/embedding model counts, x402 matrix, endpoint reference). The detailed numbers; this SKILL.md is the summary view.
- `home-lab/nanogpt-tool-gateway/references/plugin-api-audit-checklist.md` — reusable 7-step methodology for auditing any third-party API integration against its live upstream. Use this skill when any integration is older than ~3 months or the vendor publishes breaking changes.
- `home-lab/nanogpt-tool-gateway/references/nanogpt-social-scraper-api-format.md` — Reddit/TikTok scraper API format reference. Reddit scraper requires `searches` or `startUrls` (Apify format), NOT `searchTerms`. Includes response shapes, field mappings, and the workaround recipe.
- `creative/autonomous-novel-writing/references/nanogpt-mimo-v2.5-pro-quirks.md` — model-specific hang/empty-content issues
- `cron-debugging/references/nanogpt-model-pitfalls.md` — Qwen 3.5 empty-content, model selection for cron
- `creative/autonomous-novel-writing/references/openrouter-migration-from-nanogpt.md` — when to route around NanoGPT entirely
- `software-development/hermes-plugin-authoring/references/nanogpt-worked-example.md` — how to write a new NanoGPT-backed plugin tool
- `software-development/hermes-plugin-authoring/references/nanogpt-tools-plugin.md` — same, focused on the multi-module tools plugin pattern
- `software-development/openrouter-proxy-adaptation/references/patch_nanogpt.py` — OpenRouter↔NanoGPT translation shim
