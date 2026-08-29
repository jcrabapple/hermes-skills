# NanoGPT Model Pitfalls for Cron Scripts

## Qwen 3.5 Thinking Models — Empty Content Field

**Models affected:** `qwen/qwen3.5-397b-a17b-thinking`, `qwen/qwen3.5-397b-a17b` (both variants)

**Symptom:** Pre-run script calls NanoGPT chat completions API, gets HTTP 200, but `msg["content"]` is always `""`. The actual output is in `msg["reasoning"]` (not `reasoning_content`).

**Root cause:** NanoGPT's Qwen 3.5 endpoint returns the model's chain-of-thought in a `reasoning` field. Even the non-thinking variant (`-a17b` without `-thinking`) exhibits this behavior on NanoGPT. The `content` field is empty string for every response.

**Detection:** Add a debug print after the API call:
```python
msg = resp.json()["choices"][0]["message"]
print(f"content: {repr(msg.get('content',''))}", file=sys.stderr)
print(f"reasoning: {repr(msg.get('reasoning',''))[:200]}", file=sys.stderr)
```

**Fix — read reasoning as fallback:**
```python
msg = resp.json()["choices"][0]["message"]
content = msg.get("content", "") or msg.get("reasoning", "")
```

**Better fix — use a model that returns content:**
```
google/gemini-2.5-flash    # Returns content field, fast, cheap
google/gemini-2.5-pro      # Higher quality, still returns content
```

**Why not just parse reasoning?** The reasoning field contains the full thinking process (analysis, alternatives considered, self-correction) mixed with the actual answer. Extracting the answer from this is fragile — the model may bury the JSON output in the middle of its reasoning chain, wrap it in different formats, or fail to produce a clean output at all. `gemini-2.5-flash` returns clean content directly.

## Model Selection for Cron Pre-Run Scripts

| Task | Recommended Model | Why |
|------|------------------|-----|
| Structured JSON output | `google/gemini-2.5-flash` | Returns clean JSON in content field |
| Summarization | `google/gemini-2.5-flash` | Fast, cheap, reliable |
| Complex reasoning | `google/gemini-2.5-pro` | Better quality, still returns content |
| Formatting only (no LLM needed) | Skip LLM call entirely | Save tokens |

**Rule of thumb:** If a cron script needs structured JSON from an LLM, do NOT use Qwen 3.5 variants via NanoGPT. Use Gemini Flash.
