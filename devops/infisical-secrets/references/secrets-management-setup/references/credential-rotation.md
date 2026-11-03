# Rotating a provider API key across every consumer

Use when a provider rotates or leaks a key and the old value must be replaced
everywhere. The failure mode is not a missed swap, it is a swap that *looks*
done: a no-op regex, a merged env file, or an unread secrets manager that
surfaces weeks later as 401s from exactly one consumer.

## 1. Inventory before touching anything

Grep for the **value**, not the variable name — one provider key is often stored
under several names (a generic `OPENAI_API_KEY` pointing at a non-OpenAI
endpoint is the classic).

```bash
grep -rl "<old-key-prefix>" ~/.hermes ~/.local/bin ~/.config ~/projects 2>/dev/null \
  | grep -vE '\.git/|node_modules|\.venv/'
```

Locations that are easy to forget: every `.env` alias, `config.yaml`, the
secrets manager, remote hosts, stale copies in temp/workspace dirs, and docs or
repo files holding placeholders (real key never belongs in a repo — confirm the
hits are placeholders and leave them).

## 2. Fingerprint, never print

Assign each location a short hash so you can reason about which value it holds
without putting the key into a transcript or a log:

```bash
fp() { printf %s "$1" | md5sum | cut -c1-8; }
```

Expect surprising fingerprints. A location that matches neither the old nor the
new key is its own finding, not a rounding error — likely a leftover from an
earlier rotation that nobody noticed because that consumer was not being used.

## 3. Swap, then prove the swap

- **Count the key length correctly.** A pattern like `sk-nano-[A-Za-z0-9]\{44\}`
  fails silently when the real key is 44 chars *including* the prefix. Derive the
  pattern from the actual value shape before using it.
- **`sed` exits 0 whether or not it matched.** Never treat a clean exit as
  evidence of a substitution. After every swap, re-grep for remnants AND
  re-fingerprint the result.
- Prefer a literal-string replacement over a regex when the value is known.

## 4. Restart processes that hold the key in their environment

Daemons, gateways, and long-running services read env vars at start. Editing
files does not reach them. Restart after the swap, then confirm the new process
actually picked up the new value rather than assuming it.

## 5. Treat the secrets manager as its own consumer, not a mirror

This is the step most likely to be skipped and most likely to be the only
remaining breakage:

- Wrapper scripts that source `~/.hermes/.env` *and then* overlay manager values
  mean a failed or empty fetch silently falls back to the local file. The output
  looks correct either way, so wrapper output is not evidence about the manager.
- Read the manager's stored value back and fingerprint it. If it matches neither
  old nor new, test it live — a rotated-out key usually returns
  `invalid_api_key` rather than a normal response, which confirms it was dead
  and would have broken every `infisical run` consumer.
- Verify a write with a read-back fingerprint or a direct API call. A secrets
  CLI can print a success-looking table (or help text from a rejected flag)
  while writing nothing.

## 6. Verify end to end, then sweep

1. Authenticated live call using the value **pulled from each store** — not the
   copy already sitting in the shell, which may predate the swap.
2. Remnant sweep: repeat the step-1 grep for the old value across every location.
3. Remaining consumers: cron jobs and scheduled scripts pick up the new value on
   their next run; a manual run once proves the wiring.

## Checklist

- [ ] Every location that held the old value was found (grep by value, not name)
- [ ] Each location now fingerprints to the new key
- [ ] No location fingerprint matches the old key or an unexplained third value
- [ ] Long-running services restarted and confirmed on the new value
- [ ] Secrets manager holds the new key, verified by read-back + live call
- [ ] Live API call succeeds using values sourced from each store independently
- [ ] Old key demonstrably dead (rejected by the provider), so a missed consumer
      fails loudly instead of silently half-working
