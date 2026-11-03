# Plugin-vs-Upstream API Audit Checklist

The methodology used to produce the 2026-06-03 NanoGPT audit. Reusable for
auditing any third-party API integration against its live upstream.

## When to use

- A plugin / tool integration is older than ~3 months
- A platform published breaking changes, deprecations, or new endpoints
- The agent's behavior depends on a hardcoded model list, endpoint path, or
  request field name
- A new maintainer needs a fast way to know "what's actually current"
- You suspect silent drift (e.g., hardcoded model is two versions stale)

## Step 1 — Pull the docs index, not just the landing page

Third-party API docs almost always have an `llms.txt` (LLM-friendly index) or
equivalent sitemap. Fetch it once and walk the tree, instead of reading
docs page by page.

```bash
curl -sS https://docs.<vendor>/llms.txt
```

The index reveals endpoints you wouldn't have guessed from the intro page.
For NanoGPT this surfaced x402, `/api/v1/responses`, `/api/v1/messages`,
`/v1/batches`, and the video-status unified endpoint that I would have missed
otherwise.

## Step 2 — Probe the live catalog, don't trust the docs

Docs lag reality. Hit the model / endpoint listing endpoints directly and
count what's actually available:

```python
import requests
H = {"Authorization": f"Bearer {API_KEY}"}

# For NanoGPT specifically:
for path in ["/api/v1/models",
             "/api/v1/image-models?detailed=true",
             "/api/v1/video-models?detailed=true",
             "/api/v1/audio-models",
             "/api/v1/embedding-models",
             "/api/v1/x402/endpoints"]:
    r = requests.get(f"https://nano-gpt.com{path}", headers=H, timeout=30)
    items = r.json().get("data", r.json())
    print(f"{path:50s} → {len(items)}")
```

Save the output. Comparing these numbers against what the local plugin
hardcodes is the single highest-signal audit step.

## Step 3 — Verify the canonical paths the docs say to prefer

For each documented endpoint, check whether the path your plugin uses is:
- **Canonical** (current, recommended) → leave alone
- **Legacy alias** (still works) → file a migration ticket
- **Deprecated / broken** → fix immediately

For NanoGPT TTS this found:
- Old: `POST /api/tts` with field `text` — still returns 200, identical MP3
- New: `POST /api/v1/audio/speech` with field `input` — also returns 200
- Both work, but the docs say "prefer the new path for OpenAI SDK
  compatibility." That's a soft deprecation — file it, don't panic.

The recipe:
```bash
# Make the same call to both paths, diff the outputs
for path in /api/tts /api/v1/audio/speech; do
  curl -sS -X POST "https://nano-gpt.com${path}" \
    -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
    -d '{"input":"test","model":"Kokoro-82m","voice":"af_bella"}' \
    -o /tmp/tts_$(echo $path | tr / _).mp3 -w "HTTP %{http_code} | size: %{size_download}\n"
done
diff /tmp/tts__api_tts.mp3 /tmp/tts__api_v1_audio_speech.mp3 && echo "identical"
```

## Step 4 — Cross-reference each plugin tool against the live surface

Build a table with one row per tool in the plugin. Columns:
- Plugin tool name
- Endpoint it hits
- Endpoint field shape (camelCase? snake_case? `text` vs `input`?)
- Hardcoded values (model names, voice IDs, default limits)
- Status: ✅ current, ⚠️ alias / soft-deprecated, ❌ broken, 🆕 missing-from-plugin

Auto-discover all the plugin's hardcoded values with:
```bash
grep -nE '"(model|text|input|voice|imageDataUrl|outputType)":' \
  ~/.hermes/plugins/<plugin>/__init__.py
```

## Step 5 — Categorize gaps, don't list them flat

A flat "here are 20 things wrong" report gets skimmed and ignored. Sort into
tiers:

| Tier | Definition | Action |
|------|------------|--------|
| **Tier 1** | Concrete bugs in production code (wrong model, deprecated path with breaking field rename, etc.) | Fix this turn, single line each |
| **Tier 2** | Major missing capabilities (we have 0 of 121 video models, 0 of 28 embeddings) | Add a tool, ~30-100 lines |
| **Tier 3** | Doc / skill drift (skill says 9 models, reality is 189) | Patch the SKILL.md |

Present the user with the tiered list and let them pick what to act on. Don't
silently start refactoring.

## Step 6 — Verify the bug before reporting it

"Aha, the TTS uses `text` but docs say `input`" might be a real bug, OR
might be a documented backward-compat shim. Hit both endpoints with
`curl`, compare the output bytes, and confirm before filing.

```bash
# Does the old field name still work on the new endpoint?
curl -sS -X POST "https://nano-gpt.com/api/v1/audio/speech" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"text":"test","model":"Kokoro-82m"}' \
  -o /tmp/legacy_field.mp3 -w "HTTP %{http_code} | size: %{size_download}\n"
```

## Step 7 — Capture the probe output in a references file

The probe data is perishable (counts change every week) but the *shape* of
the catalog and the *re-discovery recipe* are durable. Save:

```
references/<vendor>-api-catalog-YYYY-MM.md
  ├── Headline numbers (live counts at audit time)
  ├── Endpoint reference (current canonical paths, aliases, fields)
  ├── Capability surface (x402, model routing, alternative domains)
  └── Re-probe recipe (so the next audit can refresh the numbers)
```

## Pitfalls

- **Don't trust doc text for "this still works" claims.** Verify with
  curl. Vendors leave soft deprecations undocumented for months.
- **Static model dicts rot the moment the vendor adds a model.** For
  catalogs you don't control, fetch and cache at startup, don't hardcode.
- **Field renames (`text` → `input`) are usually backward-compat
  shimmed.** That's good news — you have time to migrate, but you should.
- **Hardcoded model names for non-image workflows (translate, summarize)
  are the #1 silent-drift bug.** A cron job that always uses
  `model=X` will keep working even when X is two versions stale, charging
  you the new model's price for the old model's behavior.
- **x402 is real but not free.** If you build a fallback to it, budget for
  crypto payment UX; it's not a drop-in for "missing API key."
- **"Best effort" in vendor docs means "may break without notice."** For
  NanoGPT this applies to `/v1/completions` (legacy) and `/api/talk-to-gpt`
  (pre-OpenAI). Don't build new features on them.
