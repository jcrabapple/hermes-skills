# Model-Release Research Checklist

Procedures for researching a newly released LLM. Triggers: "research the <vendor> <model> model", new-provider onboarding, model/provider switch questions.

## Where the facts live (in order)

1. **Vendor product page** — positioning, pricing table, benchmark scoreboards. Marketing: treat every claim as vendor-graded.
2. **Vendor technical report / blog** — base model lineage, training recipe, full benchmark tables with footnote caveats. This is the highest-value primary source; grep the saved extract for `weights|license|limitation|context` before paging the whole file.
3. **API docs** — rate limits, errors, supported endpoints, parameter defaults. Errors and rate-limit pages often leak serving infrastructure (e.g. upstream-provider error codes) that the product page omits.
4. **`GET /v1/models`** — returns model IDs, usually NOT context length or pricing. Its emptiness is data, not failure.
5. **Third-party roundups** (release-summary aggregators, community analyses) — weak signal; useful for catching marketing conflation (e.g. "open model" claimed while weights are "coming soon") and for quoting the vendor's own caveats back to the vendor. Never state their numbers as verified.
6. **HN Algolia** for reception: `curl 'https://hn.algolia.com/api/v1/search?query=<model>&tags=story'` — check the hit is about the model, not a homonym (name collisions are common; "ultramarine" matches an N-body simulation paper).

## Reading vendor benchmark claims

- Distinguish **beat-the-base** claims (defensible, base-relative) from **beat-the-labs** claims (check every board row; a model can top 3 of 6 boards and still say "improves on it across all six").
- Internal benchmark suites ("PI Knowledge Work", per-vendor X) are self-graded in the vendor's harness. Accept only with an external-correlation stat (e.g. r=0.8+ vs Artificial Analysis) and label them internal.
- RL-for-domain-X post-trains usually regress on coding/agent benchmarks vs their base. Compare coding rows against the BASE model's scores, not just the released one.
- "Cost per task" figures depend on each model's reasoning setting and official pricing at a point in time; the comparison set matters more than the number.

## Verifying an undisclosed context window (API probe)

When neither docs nor `/v1/models` publish a serving context length, the API's own validation error will state it. Rejected requests cost nothing.

1. **Check funds and limits first:** `GET /v1/usage` (or equivalent) returns balance, TPM/RPM limits, and period usage. Confirm the accepted-branch cost is affordable: input tokens x input price.
2. **Calibrate the filler string.** Estimate chars/token is unreliable per model; send one modest probe, read `usage.prompt_tokens`, and compute the real ratio. Highly compressible filler (repeated common words) yields ~6+ chars/token, not the naive 4.
3. **Ladder targets, stop at first 400.** Start above the suspected cap (e.g. 400K, then 900K, then 1.5M). On a 400, the body usually names the cap verbatim (e.g. `The input (389627 tokens) is longer than the model's context length (262144 tokens)`), so the middle rung already succeeded.
4. **Minimize accepted-branch cost:** `max_completion_tokens: 16`, `reasoning_effort: low` (or omit), non-streaming, one trivial user message. If a rung is ACCEPTED, stop — don't keep climbing without a decision to spend.
5. **Build oversized payloads in Python** (`urllib.request`, JSON written from a filler string), not a shell heredoc; multi-MB bodies are routine. Run as a background terminal process if the ladder could exceed the foreground timeout, then poll.

Pitfalls:
- **Training context != serving context.** A technical report's agent-loop context window (e.g. the RL training spec) and the hosted API's actual cap are different numbers; base-model context (from the base model card) is a third number, usually the largest. Never report one as another.
- **"Open model" may mean open base, not open weights.** Read the product page's weights section, not the headline. If weights are unreleased, no local `config.json` or `/api/show` exists to answer context questions — the API probe is the only ground truth.
- **Don't set `model.context_length` in config from marketing or base-model claims.** Set it from the probe result (or leave the fallback) and cite the error message when asked why.
