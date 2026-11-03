---
name: browser-jev
description: Use when a simple browser task should run fast via Jev.
version: 0.1.0
metadata:
  hermes:
    tags: [browser, automation, jev, typesafe, openrouter]
---

# Browser-Jev

Fast browser agent for Hermes: indexed DOM snapshot + TypeSafe Jev decisions
(via the hermes-jev plugin's OpenRouter transport) + executor. Port of
browser-use/jev-ultrafast (MIT), adapted to Hermes' browser_exec CDP
passthrough.

## When to use

- Bounded goals on ordinary pages: searches, forms, filters, click-through navigation, scrolling.
- Measured: Wikipedia article lookup 3.9s / 2 steps; httpbin form fill 7.7s / 5 steps; article scrolling 6 actions 0->2800px.
- Visibility-style goals ("stop when X is visible") are weak: the model can claim DONE without
  scrolling. Prefer goals verifiable from the final URL/history.
- NOT for: shadow DOM, iframes, file uploads, popup tabs, canvas apps, complex keyboard widgets. Fall back to the normal browser_exec workflow (AX tree + js/cdp) there.

## How to run

Inside `browser_exec` (needs the live browser session):

```python
import sys, os
sys.path.insert(0, os.path.expanduser("~/.hermes/skills/browser-jev/scripts"))
from jev_browser import run
result = run("https://example.com", "<goal>", cdp=cdp)
print(result["status"], result["steps"], result["url"])
```

Returns `{status: done|blocked, steps, elapsed_ms, url, title, text_calls, omitted_actions, history}`.
`omitted_actions` > 0 means the 250-candidate snapshot cap truncated the action space.
`blocked` means the loop stalled (3 no-change actions, step budget, invalid
model response, or target occlusion) — inspect `history` and the final URL
before retrying; do not just rerun blindly.

## Architecture (one decision = one round trip)

1. `snapshot.js` (one Runtime.evaluate): visible interactive controls with ARIA
   names/values, code-owned node IDs (WeakMap), visible text ≤6K chars, ≤250
   candidates, scroll/wait actions. No screenshots in the loop.
2. Jev (`typesafe/jev-1.13` via OpenRouter `/api/alpha/decisions`): one request
   answers operation (CLICK/TYPE_TEXT/SELECT/WAIT/DONE/BLOCKED) plus speculative
   target heads; only the chosen operation's head is consumed.
3. TYPE_TEXT values come from a small OpenRouter chat model (`JEV_TEXT_MODEL`,
   default `google/gemini-3.8-flash`), strict `{"text": ...}` JSON.
4. Executor re-checks freshness + occlusion immediately before input. Model
   output never becomes selectors or JS. Stale page → re-observe, decision is
   discarded (no retry of a consumed action).

## Ops

- Key: `OPENROUTER_API_KEY` from `~/.hermes/.env` (loaded automatically).
- Cost: Jev ≈ $0.042/M input tokens, $0 output; text helper flash-model rates.
- Uses the hermes-jev plugin client (`~/.hermes/plugins/hermes-jev`); does NOT
  touch its gate or context engine (gate_mode stays off).
- Runs in an owned background tab (focus emulation), closes it on exit. Safe
  default: verify the outcome after DONE from the returned URL/title/history,
  same rule as jev-ultrafast — the model's DONE is a claim, not proof.
- Failure handling: text-helper failure, decision errors, or a page that never
  settles degrade the run to `blocked` with history preserved; they never throw
  out of `run()`.
- Known page quirk: lazily-rendering widgets (e.g. Wikipedia Vector 2022
  Appearance popup) make the semantic marker oscillate for a few evaluations;
  the loop recovers by re-observing, but expect a few wasted decisions there.
