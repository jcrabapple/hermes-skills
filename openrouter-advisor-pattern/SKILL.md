---
name: openrouter-advisor-pattern
description: OpenRouter Advisor tool pattern — primary model delegates ambiguous decisions to a senior advisor model mid-inference. Use for cost-effective log audits, content moderation, or triage.
category: research
---

# OpenRouter Advisor Pattern

The `openrouter:advisor` tool allows a fast/cheap primary model (e.g. `deepseek/deepseek-v4-flash`) to delegate specific, ambiguous decisions to a senior advisor model (e.g. `anthropic/claude-opus-4.8`) during completion.

## How it Works
1. Primary model processes the bulk context (e.g. 80K characters of logs).
2. Primary model invokes `openrouter:advisor` with targeted instructions/context when it hits an ambiguous case.
3. Advisor model returns a concise decision/judgment.
4. Primary model incorporates the decision into its final output.

## Request Structure

```json
{
  "model": "deepseek/deepseek-v4-flash",
  "messages": [
    {"role": "system", "content": "Analyze logs... Use advisor tool for ambiguous cases."},
    {"role": "user", "content": "..."}
  ],
  "tools": [
    {
      "type": "openrouter:advisor",
      "parameters": {
        "model": "anthropic/claude-opus-4.8",
        "instructions": "Determine if this error is ACTIVE or NOISE.",
        "forward_transcript": false
      }
    }
  ]
}
```

## Advantages
- **Cost reduction:** 95%+ of context processed at Flash prices ($0.14/M input), Opus used only for few-token judgments.
- **Accuracy:** Complex/borderline cases get senior-model evaluation.
- **Single API call:** Handled natively by OpenRouter during generation.

## Robust Parsing & Pitfalls
- **NDJSON / Streamed Response Boundaries:** Even when requesting a standard JSON completion without `stream: true`, OpenRouter Advisor calls can sometimes return chunked NDJSON or concatenated JSON objects line-by-line if the server tool emits intermediate streams.
- **Handling Parsing in Scripts:** Instead of a bare `json.loads(resp.read())`, handle multi-line or streaming NDJSON responses gracefully:
  ```python
  raw_bytes = resp.read()
  raw_text = raw_bytes.decode("utf-8", errors="replace")
  try:
      data = json.loads(raw_text)
  except json.JSONDecodeError:
      # Fallback for line-delimited NDJSON responses
      lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
      for line in reversed(lines):
          try:
              data = json.loads(line)
              if "choices" in data or "usage" in data:
                  break
          except json.JSONDecodeError:
              continue
  ```
- **Truncated bodies are a separate failure mode:** The NDJSON line-scan only rescues multi-line responses. A genuinely truncated body (response cut mid-object, e.g. `Expecting value: line 187 column 1 (char 1023)`) still fails. Deployed scripts should (a) retry the request once on parse failure — transient truncation usually clears on retry, and (b) dump the raw body to a debug file before raising so a repeat failure is diagnosable. See `nightly_review_advisor.py` (~/.hermes/scripts) for a working implementation: `parse_response()` + 2-attempt loop + `~/.hermes/logs/advisor_response_debug.txt` dump.
- **Tool-call-only responses come back with empty `content`:** A completion can return `message.content == ""` with only `tool_calls` populated when the primary model spends its entire output budget on `openrouter:advisor` calls and never writes the final answer. A script that reads only `message.content` then reports "No analysis produced" while spend logs show `output_tokens` pinned at the cap. This silently disabled `nightly_review_advisor.py` for several nights (confirmed 2026-10-19: output_tokens pinned at 4096 on Oct 16/17/19/20, debug dump pure whitespace). Never ship an advisor script that reads only `message.content`. Handle it one of three ways: (a) loop — feed each `tool_calls[i]`'s arguments result back to the model and request the final report; (b) reserve output headroom / cap advisor calls so a final answer is forced; or (c) on `content == ""` with `tool_calls` present, retry with a hard "write the report now, no more tool calls" instruction.

## OpenRouter API Endpoints & Routing
- For detailed provider routing, latency/throughput percentile controls, and provider-pinning configurations, see [references/routing_preferences.md](references/routing_preferences.md).
- For offline second opinions from a senior model (bounded slices, background firing, artifact-generation consults, alternating routes on 5xx), see [references/bounded-parallel-review.md](references/bounded-parallel-review.md).
- `GET https://openrouter.ai/api/v1/credits`: Returns `{"data": {"total_credits": float, "total_usage": float}}`. Useful for checking overall lifetime credits and total usage.
- `GET https://openrouter.ai/api/v1/key`: Returns metadata on the active API key, including `usage`, `usage_daily`, `usage_weekly`, `usage_monthly`, `byok_usage_*`, and spending caps (`limit`, `limit_remaining`, `limit_reset`).

## Cost Tracking Integration
When calling OpenRouter Advisor or Fusion in pre-run scripts (which run outside Hermes session tracking), log completion costs to `~/.hermes/spend/fusion_costs.jsonl` so the spend dashboard includes them in daily spend:

```python
import json, os, datetime

def log_advisor_cost(feature, model, cost_usd, input_tokens, output_tokens):
    log_file = os.path.expanduser("~/.hermes/spend/fusion_costs.jsonl")
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "feature": feature,
        "model": model,
        "cost_usd": cost_usd,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens
    }
    with open(log_file, "a") as f:
        f.write(json.dumps(entry) + "\n")
```

## Starter Template
A template pre-run script using the OpenRouter Advisor tool is available in `templates/advisor_prerun_template.py`.

