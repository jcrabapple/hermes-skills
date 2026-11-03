# Third-party plugin rollout

Staircase for adopting an extension that can gate tool calls or rewrite model context:
observe first, give it authority only after its own receipts justify it.

## The staircase

| Stage | Settings | What you are watching |
|-------|----------|----------------------|
| 0. Installed, inert | gate OFF, context engine off/shadow | nothing runs on its own |
| 1. Observe | gate OFF, context in shadow | receipts grow only if something calls the tools |
| 2. Advisory | gate = advisory (evaluates + records, never blocks) | false-positive rate on real calls |
| 3. Enforce / apply | gate = enforce, context mode = apply | only if stage-2 receipts are clean; user's call |

0 -> 1 is one install. Each later promotion deserves its own confirmation from the user;
never jump to enforce because the tooling supports it.

## Install and freeze

```bash
hermes plugins install owner/repo          # clones default-branch HEAD
hermes plugins list --plain                # source / version / status
hermes plugins doctor <name>               # tools + hooks the plugin registered
hermes config set plugins.entries.<name>.settings.<key> <value> --force
hermes gateway restart
# pin to the tree you actually reviewed:
git -C ~/.hermes/plugins/<name> checkout <sha>
```

Check `~/.hermes/.env` for keys the plugin needs before asking the user for one; a plugin
whose transport is an existing provider often needs nothing new.

## Proving tools really load

Three levels of evidence, weakest to strongest: `hermes plugins list` (discovered) ->
`hermes plugins doctor` (registration count) -> a live probe in a fresh session (executes).
Only the last survives a `check_fn` returning False or a gateway that was never restarted.

```bash
hermes chat -q "Call the <plugin_tool> tool once. Then reply with exactly: <field>=..., <field>=... from its output."
```

Grep the transcript for the plugin's own provenance value (transport name, version, mode).
Hallucination cannot produce it. Then, for a scheduler-driven plugin, also make the tool
report its mode so you can confirm which settings actually took effect.

The fresh probe is decisive and cheap. Verifying via an exported past transcript costs
more calls for weaker evidence; if you do go that route, check
`hermes sessions export --help` for the argument shape first.

## Cron watchdogs for the staircase

Two one-shot jobs, both delivering to a gateway platform (a TUI session gets no delivery):

1. **Receipts review**, a few days after install. Prompt the agent to `ls -la` the plugin's
   state dir, then summarize receipts/ledger with python3 or jq: total decisions, per-tool
   counts, live-provider-call count, distinct models, error rate, anomalies, cost. Require a
   one-line verdict (`HEALTHY` / `CONCERNING: why` / `NO ACTIVITY`). "NO ACTIVITY" is a real
   and expected outcome — receipts only exist if something called the tools.
2. **Mode promotion**, after that review. Prompt: the exact `hermes config set` command, the
   exact verification command, a STRICT LIMITS paragraph naming what must NOT be touched
   (enforce modes, adjacent engines), and the reminder that running sessions keep old
   settings.

Create both with `enabled_toolsets: ["terminal"]` and resnap them to the current inference
resolution right after creating.

## Worked example: hermes-jev (Typesafe Jev decision receipts)

`keeltrace/hermes-jev` registers `jev_*` decision tools plus an optional pre-tool gate and
an optional context engine. Safe install = gate off, context shadow.

- Transport: OpenRouter's alpha decisions endpoint, so it needs `OPENROUTER_API_KEY` —
  already present in `~/.hermes/.env`, so no user prompt was required.
- Install-time scanner flags `printenv` inside `gate.py`'s read-only bypass allowlist. False
  positive: that list names commands the plugin skips evaluating, not commands it runs.
- Live probe: `jev_stats` returns `transport=local-telemetry` and a receipt count, which is
  the proven-registration signal for that plugin.
- Staircase used: gate off + shadow context; receipts review scheduled a few days out; a
  second one-shot job flips `gate_mode` to `advisory` only.
