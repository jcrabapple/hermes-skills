# Full UI/UX review pipeline (Phosphor, 2026-10-16)

What worked, in order. Reuse for any multi-batch model review of a SvelteKit app.

1. Key: `eval "$(infisical-env)"`, then write `OPENROUTER_API_KEY` to a 600-mode scratch file. Delete it after the run.
2. Batch the source by feature area, not by directory. Eight batches of 30-80K chars each worked. Prefix every line with its line number so the model can quote and cite.
   - Glob bug: `[id]` and `[[slug]]` route paths break glob. Use `glob` only for `*` patterns and take literal paths as-is.
   - Check each batch for missing literal paths before sending.
3. Pinned facts in the system prompt. Verify each one in the repo before sending. Several I wrote from memory were wrong or unverified (a `data-js` attribute, the mail-icon hide rule, the `$app/env` usage). Unverified pins make the model either suppress real findings or assert false ones.
4. Parallel calls with ThreadPoolExecutor(8). Retry on `finish_reason=length` with a larger budget. Kimi K3 used about 9K reasoning tokens on the largest batch, so `reasoning.max_tokens` 14K and `max_tokens` 60K were enough.
5. Triage every finding against the source. Quotes can be right while the claim is wrong. In Phosphor's run, Panel renders its title as an h2, so "no heading at all" was false.
6. Measure the findings that matter with a throwaway Playwright probe. Place it where the mobile project matches (`testMatch`), write output to a file, then delete the probe. Read the file before reporting numbers.
7. Probe selectors must hit the intended element. A selector returning the wrong element (`.key` matched a nav item) or null (`#log-action` on mod/log) looks like a measurement but is not one.

Cost reference: the largest batch (80K chars in, 11K completion tokens) cost about $0.27.
