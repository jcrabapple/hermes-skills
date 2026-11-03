# Parallel Bounded-Slice Review via Direct API Calls

Pattern for getting a senior-model second opinion (e.g. `moonshotai/kimi-k3` via
OpenRouter chat/completions) on a multi-file code change, verified in the
FeedEcho Bluesky feature review. Same class of work as the mid-inference
`openrouter:advisor` tool, but offline and batched.

## Slicing: keep every payload under ~15K chars of user content

Kimi K3 (and most reasoning models) only seriously review the head of a long
prompt. For a multi-file change, build 2-4 bounded slices and fire them in
parallel instead of one giant concatenation:

- **Whole small module**: `Path('bluesky.py').read_text()` — only if the file
  is under ~15K chars.
- **One region of a large file**: Python regex extraction with a lookahead
  terminator — the anchor is what bounds the slice:
  ```python
  m = re.search(r"def _bsky_session\(.*?(?=\ndef _queue_for_digest)", src, re.S)
  assert m, "section not found"
  ```
- **UI/template changes**: `git diff HEAD~1 HEAD -- templates/... static/...`
  — send the diff, not the whole files.
- **Assert every extraction** and **print each payload's byte + user-content
  char size** before firing, so a silently oversized payload never gets
  truncated mid-review.

## Prompting

- System prompt: "meticulous senior code reviewer... rank findings by severity
  [critical]/[major]/[minor]/[nit] with file:line references and concrete fix
  suggestions; only findings, no praise."
- Give each slice a topic line naming the files and the focus areas (e.g.
  "SSRF safety, facet byte-offset correctness, AT Protocol API semantics") so
  the reviewer knows what to scrutinize.
- `max_tokens: 60000` — reasoning tokens eat the budget, and 16K/8K are
  NOT enough for full-diff or business reviews. Sep 2026: max_tokens
  8000 truncated BOTH google/gemini-3.8-flash (1285 chars out) and
  anthropic/claude-opus-5 (562 chars) with `finish_reason: "length"`;
  re-firing the identical payload at max_tokens 60000 completed
  (9700/12701 chars). Same failure class as Kimi K3's 16K truncation.
  Always check `finish_reason == "stop"` before trusting content;
  re-fire at 60K on "length". Non-Kimi model IDs are findable via `GET
  /api/v1/models` (public, no auth).
- **A `length`-stopped REVIEW is usually still complete — read it before
  re-firing.** Findings come out as a numbered list before any closing prose, so
  a review that ran 60K+ tokens and got cut off typically carries every finding;
  scan it, salvage the verdicts, and state that the response was truncated. Only
  re-fire when a finding is visibly severed mid-item. Re-rolling a review that
  already answered pays twice for the same thinking.
- Add surrounding context the reviewer can't see (claim/retry invariants,
  autoescape on, etc.) after the code block.

## Generation consults (the ask is an ARTIFACT, not a review)

A different failure mode with its own fix. asked to author an SVG, Kimi K3 wrote
51K chars of "Let me design this carefully..." narration and hit
`finish_reason: "length"` with no artifact emitted at all; its
`output_tokens_details.reasoning_tokens` was `0`, i.e. the deliberation arrived
as ordinary `content`, so capping the provider's reasoning budget or raising
max_tokens only buys more narration.

- **Recover with a continuation turn, do not re-roll the prompt.** Put the
  partial reply back as an `assistant` message and continue with an explicit
  stop. The thinking is already banked, so the artifact usually lands in one
  turn:
  ```python
  messages=[{"role": "user", "content": brief},
            {"role": "assistant", "content": prev_content},
            {"role": "user", "content": "STOP designing. Your deliberation is done. "
                                        "Output ONLY the complete final artifact in a "
                                        "fenced block. No prose. Under 4000 tokens."}]
  ```
- **Send the spec, not the picture, and ask for one fenced block.** These
  consults are text-only: paste the exact frame markup, palette values, and the
  constraints already learned (e.g. "the coil must read as a coil", "one eye
  only", "no feature below the sub-pixel floor"). Ask for a single `` ```svg ``
  block so the reply extracts without prose parsing.
- **Verify the artifact is complete before using it**: regex-extract the fenced
  block, then assert a closing `</svg>` exists — a missing close tag is
  truncation, not a compact file.
- **Keep the authoritative copy outside the build tree.** A generated file
  written straight into a repo directory can be wiped by a build that runs
  between generation and inspection, and the resulting broken render reads as
  "the model emitted garbage". Save the raw content in a stable review/tmp
  directory, copy it into the project, and check the file still exists (bytes and
  hash) before rendering.
- **A generated artifact gets reviewed like any other draft.** It inherits none
  of the constraints you did not type, so render/inspect it before shipping.

## Routes: prefer the regional variant on 5xx

- Model route IDs can carry a regional suffix — the bare `moonshotai/kimi-k3`
  returned 502 on three straight attempts and then a 500 mid-generation, while
  `moonshotai/kimi-k3:US` answered on the first try. Iterate a candidate list
  (`:US` variant, bare id, `~moonshotai/kimi-latest`), 2-3 attempts each with
  backoff, and print `e.read()[:300]` per failure so the error body is on the
  record. Declare the model down only after the list is exhausted.
- **Nous Portal is a valid alternate route** when the user asks for it by name:
  token and base URL come from the Hermes auth store, never hardcoded —
  `json.load(open('~/.hermes/auth.json'))['providers']['nous']` gives
  `access_token` + `inference_base_url`; POST to `{base}/chat/completions`.

## Firing: one Hermes background process per slice

Do NOT shell-background with a trailing `&` (Hermes loses track). Use
`background=true` + `notify_on_complete=true` on each terminal call — each
review arrives as its own completion notification; compile findings when they
land (~2-5 min each in parallel).

**Never host one of these calls in `execute_code`**: its kernel is capped
around 300s, shorter than a reasoning-model call, so the timeout kills the
kernel mid-request and the answer is lost. Put the request in a small python
script run through a background terminal that dumps `content`, `finish_reason`
and `usage` to a JSON file in `/tmp`, then read that file when the process
exits.

Credential: `OPENROUTER_API_KEY` is often absent from the shell env. Pull via
`eval "$(infisical-env)"`, write the key to a chmod-600 temp file, reference
it as `$(cat /tmp/or_key)` in the curl header, delete after.

## Resilient response parse

```bash
| python3 -c "import sys,json; r=json.load(sys.stdin); c=r.get('choices',[{}])[0].get('message',{}); print(c.get('content') or json.dumps(r))" > /tmp/kimi-review-a.md
```

The `c.get('content') or json.dumps(r)` fallback writes the raw API error into
the output file when a call fails, instead of an empty file that looks like a
successful-but-blank review.
