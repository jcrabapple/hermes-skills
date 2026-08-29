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
- `max_tokens: 16000+` — reasoning tokens eat the budget.
- Add surrounding context the reviewer can't see (claim/retry invariants,
  autoescape on, etc.) after the code block.

## Firing: one Hermes background process per slice

Do NOT shell-background with a trailing `&` (Hermes loses track). Use
`background=true` + `notify_on_complete=true` on each terminal call — each
review arrives as its own completion notification; compile findings when they
land (~2-5 min each in parallel).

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
