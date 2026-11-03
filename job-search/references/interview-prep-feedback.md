# Technical Interview Prep Feedback Pattern

When Jason practices answers to technical support interview questions, use this
framework to evaluate and improve his responses.

## Feedback Structure

1. **Acknowledge the strength** — what's good about the answer and why
2. **Explain the "why"** — connect the answer to the underlying principle
3. **Suggest additions** — what would make the answer stronger
4. **Provide code examples** — when the question involves implementation, show the improved version
5. **Connect to platform knowledge** — tie recommendations back to the specific product/company

## Key Evaluation Criteria

### Error Diagnosis
- Match error messages to root causes (e.g., "malformed or expired" → check both)
- Distinguish between provider-side and client-side issues
- Look for the simplest explanation first (max_tokens, wrong model, bad key)

### Architecture Thinking
- Identify single points of failure (single API key across instances)
- Suggest queuing/retry patterns for rate limiting
- Recommend fallback chains for resilience
- Externalize hardcoded values to config

### Platform Knowledge
- Understand model routing (auto router vs explicit models)
- Know rate limit mechanics (per-account vs per-key)
- Model lifecycle (deprecation follows upstream providers)
- Cost/quality tradeoffs per model tier

### Code Quality
- Use `httpx` over `requests` for streaming (per-chunk timeouts)
- Implement exponential backoff with jitter
- Set explicit timeouts on all network calls
- Handle partial failures gracefully

## Common Technical Support Interview Topics

### API Authentication (401 errors)
- Key expiration, format validation, account status
- Check error metadata for "malformed or expired"
- Verify Bearer token format in headers

### Rate Limiting (429 errors)
- Architecture fixes before requesting limit increases
- Request queuing + exponential backoff
- Model routing to distribute load
- Separate API keys for observability

### Streaming Issues (SSE)
- `requests.iter_lines()` has no per-chunk timeout → use `httpx`
- Proxy/load balancer timeout is the usual culprit for silent disconnects
- `max_tokens` truncation sends `finish_reason: "length"`, not silent close
- Implement retry with `stream_index` for resume

### Model Deprecation (404)
- Don't pin to snapshot versions (e.g., `gpt-3.5-turbo-0301`)
- Use base model names that auto-resolve (e.g., `gpt-3.5-turbo`)
- Implement fallback model chains
- Externalize model string to config

### Billing Discrepancies
- Check usage breakdown by model — expensive default model is the usual cause
- System prompt verbosity affects output token costs
- Right-size the model for the task (4o-mini for chatbots, 4o for complex reasoning)

### Response Consistency
- `openrouter/auto` routes to different models per request → inconsistent
- High temperature (0.9) adds randomness even on same model
- For analytical tasks: temperature 0.4-0.5, explicit model, fallback chain

## OpenRouter-Specific Knowledge

- **Auto router**: distributes across models based on availability/load/cost — causes inconsistency
- **Rate limits**: per-account, not per-key (separate keys help with observability, not limits)
- **Model deprecation**: follows upstream provider lifecycle
- **Cost tiers**: gpt-4o-mini (~$0.15/M input) vs gpt-4o (~$2.50/M input) vs claude-sonnet-4 (~$3/M input)
- **Streaming**: use `httpx` with `timeout=httpx.Timeout(read=30)` for per-chunk timeout handling
- **Fallback models**: `route: "fallback"` tries primary first, only falls back on failure (vs auto router's load balancing)
