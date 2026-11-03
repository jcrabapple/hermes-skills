# Monitoring OpenRouter Model Providers

## The Problem

OpenRouter model provider pages (`https://openrouter.ai/{provider}/{model}/providers`) are rendered with Next.js. ChangeDetection.io's default `system` fetcher only captures the static HTML shell — provider data loaded client-side is invisible in snapshots. However, the raw HTML *does* contain the provider data embedded in Next.js React Server Component (RSC) flight chunks (`self.__next_f.push()`), making extraction possible.

## Approaches

### Approach 1: `web_extract` (partial — use with caution)

`web_extract` on the `/providers` URL returns the static page content, but **misses dynamically-loaded provider tables**. The extracted markdown shows the page description and the "OpenRouter routes requests..." boilerplate, but does NOT include the actual provider list with names, uptime percentages, and pricing tiers.

In May 2026, `web_extract` on `https://openrouter.ai/xiaomi/mimo-v2.5-pro/providers` returned only the introductory text — the provider table itself was absent from the extraction.

**When to use:** Quick sanity checks only. Do NOT rely on `web_extract` alone to enumerate providers.

### Approach 1b: Browser tools with interaction (required for full provider enumeration)

To see the actual provider list on OpenRouter, use `browser_navigate` + `browser_click` to expand collapsible sections:

```
browser_navigate(url="https://openrouter.ai/{provider}/{model}/providers")
browser_click(ref="@Expand details")  # or the relevant expand button ref
browser_snapshot()
```

The provider data lives inside an `<article>` with a `<sectionheader>` containing the provider name link (e.g., "Xiaomi") and various metric badges. After clicking the expand button, the snapshot shows "Data Policy", "Supported Parameters", "Recent Uptime", and "Context and pricing" regions.

**This is the only reliable way to confirm the full provider list** for OpenRouter model pages. `web_extract` and `browser_snapshot` without interaction both miss the collapsible provider table.

### Approach 2: Parse Next.js RSC flight data from raw HTML

The raw HTML contains JSON payloads in `self.__next_f.push([1, "..."])` chunks. The `variantGroups` field inside these chunks contains the provider endpoints array. Search for `"variantGroups"` or `"provider_name"` in the raw response.

**When to use:** When `web_extract` is unavailable or you need the full structured data without the markdown wrapping.

### Approach 3: OpenRouter API (most reliable for provider enumeration)

The OpenRouter REST API provides structured provider data via the model's **canonical slug**:

```bash
# Step 1: Get the model's canonical slug from the models list
curl -s "https://openrouter.ai/api/v1/models" | jq '.data[] | select(.id=="xiaomi/mimo-v2.5-pro") | .canonical_slug'
# Returns: "xiaomi/mimo-v2.5-pro-20260422"

# Step 2: Query the endpoints API using the canonical slug
curl -s "https://openrouter.ai/api/v1/models/xiaomi/mimo-v2.5-pro-20260422/endpoints"
```

The endpoints response contains an `endpoints` array where each entry has:
- `provider_name` — human-readable provider name (e.g., "Xiaomi", "Together", "Fireworks")
- `model_id` — the model identifier
- `tag` — provider-specific tag (e.g., `xiaomi/fp8`)
- `quantization` — quantization level (e.g., `fp8`, `bf16`)
- `context_length`, `max_completion_tokens`
- `pricing` — per-token pricing
- `status`, `uptime_last_1d`, `uptime_last_30m`

**Why the canonical slug matters:** The endpoints API requires the model's `canonical_slug` (which includes a date suffix like `-20260422`), not just the base model ID. Querying with the base `id` (e.g., `xiaomi/mimo-v2.5-pro`) returns 404.

**This is the most reliable way to enumerate providers** — it avoids all the client-side rendering issues of the web page and returns structured JSON directly.

## What "new provider" looks like

The default/first provider is always the model creator (e.g., "Xiaomi" for MiMo). Third-party providers (Together, Fireworks, DeepInfra, etc.) appear as additional entries in the `endpoints` array.

The signal you're looking for:
- **Via API:** `len(endpoints) > 1` or any `provider_name` != model creator
- **Via web_extract:** Multiple provider sections in the markdown
- **Via RSC parsing:** `variantGroups[0].endpoints` with `len > 1`

## Common Pitfall: `last_changed` without actual content change

ChangeDetection.io tracks ANY page diff — including template updates, CSS changes, or minor text adjustments. A non-zero `last_changed` does **NOT** guarantee a meaningful change to the provider list.

**Always cross-check with a live source** (OpenRouter API, browser snapshot, or web_extract) before reporting "new provider available." The `viewed: false` flag is equally unreliable — it only tracks whether someone clicked "Mark as viewed" in the CD web UI.

Example from May 4, 2026:
- `last_changed: 1777563960` (Apr 30, 2026)
- `viewed: false`
- Actual provider count: still 1 (Xiaomi only)
- The change was cosmetic — not a provider addition.

## Cron job flow (tested)

When running as a cron job checking for new OpenRouter providers:

1. Query ChangeDetection.io watch details via `GET /api/v1/watch/UUID`.
2. If `last_changed` == 0, respond `[SILENT]`.
3. If `last_changed` is nonzero but equals the saved baseline AND `last_checked` > `last_changed` (no new changes detected in the most recent check), respond `[SILENT]`.
4. If `last_changed` differs from the saved baseline:
   - **Query the OpenRouter API** using the model's `canonical_slug`:
     ```python
     models = requests.get("https://openrouter.ai/api/v1/models").json()["data"]
     model = next(m for m in models if m["id"] == "xiaomi/mimo-v2.5-pro")
     slug = model["canonical_slug"]  # e.g., "xiaomi/mimo-v2.5-pro-20260422"
     endpoints = requests.get(f"https://openrouter.ai/api/v1/models/{slug}/endpoints").json()["data"]["endpoints"]
     providers = [e["provider_name"] for e in endpoints]
     ```
   - Compare `providers` against saved baseline
   - Report any new providers beyond the model creator
   - **Update saved baseline** with both the CD `last_changed` timestamp AND the provider list
5. **If API returns 404 for endpoints:** Fall back to `browser_navigate` + `browser_click` to expand provider sections, or parse RSC flight data from raw HTML.

**Do NOT attempt to trigger a CD recheck via `/check`** — it returns 405/404 on PikaPods. Rely on CD's scheduled checks.

**Do NOT rely on `web_extract` alone** for provider enumeration — it misses dynamically-loaded provider tables on OpenRouter pages. Always verify with the API or browser tools.

## Historical Findings

- **May 4, 2026:** MiMo-V2.5-Pro had only one provider: Xiaomi (`xiaomi/fp8`). No third-party providers available yet. The `last_changed: 1777563960` (Apr 30, 2026) was a cosmetic/template change, not a provider addition.
- **Key lesson discovered:** The OpenRouter API endpoints DO work when using the `canonical_slug` (with date suffix). Querying `https://openrouter.ai/api/v1/models/xiaomi/mimo-v2.5-pro-20260422/endpoints` returns the full structured provider list. This is the most reliable method — better than `web_extract`, browser interaction, or RSC parsing.
- **Key lesson:** For JS-rendered pages, the site's own API is always preferable to scraping. Check the site's API documentation or inspect browser network requests to find structured data endpoints before resorting to HTML parsing.
