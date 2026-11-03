# NanoGPT API Catalog — verified 2026-06-03

Concrete probe results from auditing the NanoGPT platform against our plugin.
Use this as a one-shot reference; refresh with the same probe recipe in the
Audit Checklist when things start looking stale.

## Headline numbers (live counts)

| Category | Available on NanoGPT | Known to our plugin |
|----------|----------------------|---------------------|
| Image models (`GET /api/v1/image-models?detailed=true`) | **189** | 9 (hardcoded in `image_gen/nanogpt/__init__.py`) |
| Video models (`GET /api/v1/video-models?detailed=true`) | **121** | 0 (we use the built-in `video_generate` only) |
| Audio models (`GET /api/v1/audio-models`) | **71** | ~5 (TTS/STT only) |
| Embedding models (`GET /api/v1/embedding-models`) | **28** | 0 |
| Chat models (`GET /api/v1/models`) | **620** | a few (used in cron / cron-debugging) |
| x402-supported endpoints (`GET /api/v1/x402/endpoints`) | **6** | 0 (we always require `NANOGPT_API_KEY`) |

The image model gap is the worst: ~95% of the catalog is invisible. Notable
absences include gpt-image-1.5 / 2 / mini, the full Flux 2 family (turbo /
flash / dev / flex / pro / max / klein-4b), nano-banana / pro / pro-ultra,
Imagen 3-4, Midjourney, Qwen Image 2.0 / Max, Wan 2.6 / 2.7, Seedream v3-v5,
Krea 2, Sora 2 (video), Veo 3 (video), Kling 2.6 / 3.0 (video).

## Endpoint reference

### Text

| Endpoint | Notes |
|----------|-------|
| `POST /api/v1/chat/completions` | OpenAI-compatible chat. Use `Accept: text/event-stream` for SSE. |
| `POST /api/v1/responses` | OpenAI Responses API. Stateful via `previous_response_id`, supports `background: true`, BYOK encryption headers (`x-encryption-key` / `x-encryption-passphrase`). |
| `POST /api/v1/messages` | Anthropic Messages-compatible. Useful if you want to swap backends without rewriting an Anthropic-protocol client. |
| `POST /v1/completions` | Legacy completions, "best-effort" per docs. Avoid for new code. |
| `POST /v1/batches` | High-volume async batch jobs. |
| `POST /api/talk-to-gpt` | Pre-OpenAI era, `x-api-key` header, `<NanoGPT>...</NanoGPT>` response envelope. Don't use. |

### Data / search / scrape

| Endpoint | Alias of | Use |
|----------|----------|-----|
| `POST /api/v1/data/web/search` | `/api/web` | Linkup-backed search. New canonical path. |
| `POST /api/v1/data/url/scrape` | `/api/scrape-urls` | Firecrawl-backed scrape. New canonical path. |
| `POST /api/v1/firecrawl` | — | Firecrawl map / scrape / crawl (full surface). |

The "data dispatcher" exposes the v1 paths as canonical and keeps the older
paths as working aliases. Migrating to the v1 paths is the right move for new
code, but old paths are not deprecated-yet.

### Audio

| Endpoint | Notes |
|----------|-------|
| `POST /api/v1/audio/speech` | **Canonical** OpenAI-compatible TTS + music. Field is `input`, not `text`. Supports `stream: true` for chunked delivery (OpenAI, ElevenLabs models). |
| `POST /api/v1/audio/transcriptions` | OpenAI-compatible STT. |
| `POST /api/tts` | Legacy path our `nanogpt_tts` tool uses. Field is `text`. **Still works** (verified: HTTP 200, identical MP3) but is a deprecation-debt trap. |
| `POST /api/transcribe` | Legacy STT path our `nanogpt_stt` tool uses. No migration flag yet. |

TTS models worth knowing: `Kokoro-82m` (cheap default), `gpt-4o-mini-tts`
(ultra-cheap with voice instructions), `tts-1` / `tts-1-hd`, `Elevenlabs-Turbo-V2.5`
/ `Elevenlabs-V3` (premium), `gemini-2.5-pro-preview-tts`, `Minimax-Speech-2.8-HD`,
`inworld-tts-1.5-max`. Music models (`MiniMax-Music-2.6`, `mureka-ai/mureka-v9`,
`google/lyria-3-pro`, `ACE-Step-v1.5`) all work through the same endpoint —
just set `model` to the music model and `voice` is ignored.

### Image

| Endpoint | Notes |
|----------|-------|
| `POST /v1/images/generations` | OpenAI-compatible text-to-image. `imageDataUrl` / `imageDataUrls` / `maskDataUrl` fields enable img2img and inpainting on capable models. |
| `POST /v1/images/edits` | Dedicated edit endpoint. JSON requests support x402; multipart uploads require normal auth. |
| `GET /v1/images/midjourney/{id}` | Async status check for Midjourney generations. |

**Response shape** (verified):
```json
{"created": 123, "data": [{"url": "..."}], "cost": 0.04, "paymentSource": "...", "remainingBalance": 12.34}
```
`data[i]` contains **either** `b64_json` (default) or `url` (when
`response_format: "url"`), never both. When `response_format: "url"` is
requested, the API may still fall back to `b64_json` if URL signing fails —
handle both branches.

### Video

| Endpoint | Notes |
|----------|-------|
| `POST /api/generate-video` | Unified entry point — t2v, i2v, v2v, extend, upscale, depending on model. |
| `GET /api/v1/video-status` | **Unified status check** across all backends. Don't poll per-model — use this. |
| `GET /api/v1/video-recover` | Recover a recent run. |
| `POST /api/v1/video-extend` | Extend a Midjourney video via `taskId` + `index`. |
| `GET /api/v1/video-content/{id}` | Proxy content retrieval for Sora 2. |

### Embeddings

| Endpoint | Notes |
|----------|-------|
| `POST /v1/embeddings` | OpenAI-compatible. Models: `text-embedding-3-small` / `-large`, BGE family, Jina (multilingual, code, CLIP). |

### Other

| Endpoint | Notes |
|----------|-------|
| `GET /api/balance` | Account balance (USD + Nano/XNO). |
| `GET /api/v1/x402/endpoints` | Machine-readable x402 support matrix. |
| `GET /api/v1/models` | All chat models with metadata. |
| `GET /api/v1/personalized-models` | User-personalized model list. |
| `POST /api/v1/messages/count-tokens` | Anthropic-compatible token estimator. |

## x402 Accountless Payments

Accountless API calls — no API key, no account required. Quote, pay in
**Nano (XNO)** or **USDC on Base**, replay with `X-PAYMENT` header or hit
the `completeUrl` from the 402 response.

| Endpoint | Supported | Streaming | Notes |
|----------|-----------|-----------|-------|
| `POST /api/v1/images/generations` | ✅ | ❌ | deterministic quote |
| `POST /api/v1/images/edits` | ✅ | ❌ | JSON only |
| `POST /api/v1/chat/completions` | ✅ | beta | non-streaming only is stable contract |
| `POST /api/v1/responses` | ✅ | beta | non-streaming only is stable contract |
| `POST /api/v1/data/web/search` | ✅ | ❌ | alias of `/api/web` |
| `POST /api/v1/data/url/scrape` | ✅ | ❌ | alias of `/api/scrape-urls` |

Supported schemes: `nano`, `nano-exact` (signed XNO), `x402-exact` (signed
USDC on Base), `base-usdc`. **Lightning/L402 is NOT supported** — don't
document it as such.

Useful as a fallback when `NANOGPT_API_KEY` is unset, or for agent-to-agent
micro-payments if you ever build that flow.

## Provider selection & model routing

For models that have multiple backends (most open-source models):

### Headers
- `X-Provider: <name>` — pin a provider, always pay-as-you-go at that
  provider's price (includes markup), bypasses subscription coverage.
- `X-Billing-Mode: paygo` — force pay-as-you-go when no provider is pinned
  and saved preferences would otherwise route to subscription traffic.

### Model suffixes
| Suffix | Picks |
|--------|-------|
| `:fast` / `:speed` | Fastest estimated completion |
| `:cheap` / `:price` / `:floor` | Cheapest provider |
| `:throughput` | Highest TPS |
| `:latency` | Lowest TTFT |
| `:tools` | Tools-capable routing |

**Watch out**: a suffix silently changes the upstream provider and the
billing. If you pin a model without a suffix for reproducibility, a different
provider may be picked on the next call if pricing changes. For cost-sensitive
cron jobs, prefer an explicit `X-Provider` over relying on `:cheap`.

### TEE prefix
`TEE/<model>` runs the model inside a verified trusted execution enclave.
Niche but useful when the user needs attestation of the inference environment.

## Alternative base domains

All endpoints and request formats are identical across:
- `https://nano-gpt.com` (primary)
- `https://ai.bitcoin.com`
- `https://bcashgpt.com`
- `https://cake.nano-gpt.com`

Configure via `NANOGPT_BASE_URL` env var (our plugin already honors it).
Useful if one domain rate-limits or for geographic routing.

## Caching

NanoGPT applies implicit prompt caching on providers/models that support it
(OpenAI, Gemini, many open-source routes). Most requests need no caching
flags. Pass top-level `"caching": true` to force capability-based routing
to a caching-capable provider, or fail if none available.
