# Correctness Task Set & Verifier Patterns

Proven benchmark tasks for scoring LLM correctness alongside latency. Temperature 0, generous max_completion_tokens (reasoning models spend the budget on thinking first).

## Task types

- **Math word problems** (3 tiers: classic bat-and-ball trap, two-step multiplication/halving, multi-leg rate problem). Require a trailing `ANSWER: <value>` marker; verify by substring match on the tail of the response, not the whole text.
- **Code generation**: `merge_intervals` style — write a function, then execute the model's fenced block plus fixed asserts via `subprocess.run([sys.executable, tmpfile], timeout=15)` and check for a sentinel print (e.g. `ALL_PASS`). Extract with `re.search(r"```(?:python)?\s*\n(.*?)```", text, re.S)`.
- **Structured extraction**: seed a short synthetic document (order record, invoice), ask for strict JSON with a computed field (e.g. `total` = sum of line items). Parse with `json.loads` after regex-extracting `{.*}`, then assert field values. Decide whether type strictness matters (models may emit `order_id: 4471` as int when the doc says #4471) and state the rule in the test.
- **Format compliance**: "list 1-10, one per line, digits only" — count lines and verify contents; catches instruction drift cheaply.

## Verifier rules

- A FAIL is only scored after a retry with 2-3x the token budget. Truncation at the cap is an artifact, not a capability failure.
- Report per-task PASS/FAIL plus the verifier detail line; save full texts in the results JSON for the quality spot-check in the final report.
- Needle-in-haystack: synthetic shift-report paragraphs from seeded RNG vocab lists, facts planted at 25% and 75% of target length, answer format `CODE: <x> COMBO: <y>`, verified by exact string match. Target ~24K words and ~95K words; the tokenizer reports true prompt_tokens for prefill rate.

## Concurrency probe

Thread-pool the same small prompt at levels 8/16/32. Record: wall time, ok/error counts, aggregate tok/s (total output tokens / wall), p50 per-request total, and sample error strings. Zero errors with rising aggregate tok/s is the good shape; errors or flat aggregate means a limiter.
