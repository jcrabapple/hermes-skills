# Jev approval prefilter (live since 2026-09-24)

Jev sits in front of the smart-approval guardian LLM for flagged terminal commands.

## Pipeline (order matters)
1. Floors / hardline / user deny rules / permanent allowlist (unchanged core).
2. Guardrail patterns (`tools/approval_detection.py` GUARDRAIL_PATTERNS, key prefix `guardrail: `):
   clobber ~/.hermes/.env, `hermes config set approvals|security|command_allowlist|yolo|plugins[.entries].hermes-jev`,
   config.yaml writes touching approval keys, stop/disable/mask/pkill the gateway, crontab replace/remove,
   chmod loosening ~/.ssh. These SKIP the guardian and always reach a human; `always` downgrades to session.
3. `approval_prefilter` hook (hermes-jev `hermes_jev/approval_prefilter.py`), terminal surface only:
   argmax ALLOW and p(ALLOW) >= 0.9 -> approve, no LLM; p(ALLOW) < 0.05 -> escalate to human, no LLM; else defer.
   Never denies. Any error defers. Hook contract: return {"verdict": "approve"|"escalate", "decided_by"} or None.
4. Guardian LLM (aux `approval` task, DeepSeek flash) for everything deferred.

## Config / ops
- `plugins.entries.nerve.settings.approval_prefilter: 'on'` (off|shadow|on). QUOTE IT: bare `on` is YAML bool;
  the plugin now maps bools but other code may not. `hermes config set plugins.nerve...` writes to the WRONG
  place (top-level `plugins.nerve`, not `plugins.entries.nerve`): edit the yaml under `entries`.
- tau floored at 0.80 in code, escalate_below capped at 0.20.
- Kill switch: env `HERMES_JEV_APPROVAL_PREFILTER=off` (or shadow) overrides config; restart gateway.
- VERIFY LIVE, don't trust `is-active`: after any config or plugin change run
  `hermes chat -q "Use the terminal tool to run: echo check"` (bare `hermes -q` is NOT a valid form —
  `chat -q` is). That loads the real CLI config and fires the plugin's hooks, so the tail of the gate
  events log shows the resolved state: `evaluated` = settings read, `disabled` = settings not found.
  A config typo (e.g. missing `settings:` nesting) shows up only here, never in an error message.
- Restart scope: restarting the gateway covers the messaging gateway only. The desktop app's backend
  keeps the old plugin in memory until the app itself restarts — sessions there run pre-update code.
- Log: ~/.hermes/jev/approval-prefilter.jsonl (outcome approve/escalate/defer/error, p_allow, probs, latency, redacted cmd).
  Review it after a week: any dangerous command with outcome=approve is a tau problem.
- Core side is a local patch on `fix/local-patches` (commit "guardrail patterns + approval_prefilter hook");
  tests tests/tools/test_approval_guardrails_local.py. Plugin tests: run with
  `pytest --rootdir=tests --import-mode=importlib tests/` (plain pytest chokes on the plugin's top-level __init__.py).

## Restoring the hook after `hermes update` (proven procedure)

`hermes update` resets `main` to upstream and the hook vanishes (upstream has no
`approval_prefilter` hook). It also has two other traps:
- **The parked-branch switchback:** running the update from a custom local branch leaves the
  checkout back on `main` (upstream), dropping the hook commits again. Either cherry-pick onto
  `main` after every update (current approach) or set `updates.auto_switch_parked_branch: false`
  and stay parked — but then upstream updates stop applying, which is worse.
- **The dirty check counts UNTRACKED files.** It runs plain `git status --porcelain` with no
  flags, so stray untracked test files abort the update with "uncommitted changes" even on a
  clean tree. Move/stash untracked files before updating.

Restore steps:
1. Identify the hook commits in `fix/local-patches` (hook + guardrail patterns + regex perf fix).
2. Work in a separate worktree first; never experiment in the live checkout.
3. Cherry-pick onto fresh `main`. Expect upstream drift: `_human_decision`/`_persist_choice`
   signatures change upstream over time (upstream removed the `warnings=` kwarg and now takes
   plain key lists). Resolve by porting to upstream's shape, not by re-imposing the old one —
   check every symbol the patch references (`is_tirith` etc.) still exists in the merged file.
4. Update the patch's own tests to upstream's current signatures; old-signature tests fail
   against a correct implementation.
5. Run the approval suite. The two env-artifact failures (`test_approval_mode_parity`,
   `test_approval_yolo`) fail identically on clean upstream — do not chase them.
6. Regex perf gate: the flag-quantifier patterns (`(?:-{1,2}\S+(?:\s+\S+)?\s+)*` used by the
   `hermes config set` and `systemctl` rules) backtrack catastrophically on long flag runs —
   the full detect call can exceed 180s vs 7ms baseline. Rewrite quantifiers to be
   possessive/atomic or bounded, verify the guardrail verdicts are unchanged, then rerun.
7. Move the live checkout onto the restored branch, dry-merge against origin/main to confirm
   clean, then restart gateway + dashboard and verify (below).

## Verifying the hook is live (and what a probe CAN'T prove)
- Grep agent.log/errors.log since the restart for `registered unknown hook 'approval_prefilter'`
  (must be 0) and confirm `nerve ... loaded` lines.
- In-process: `has_hook('approval_prefilter')` is True and `detect_dangerous_command` still
  classifies known patterns (e.g. `crontab -r`).
- **A direct `check_all_command_guards` call with no CLI/gateway/ask presence CANNOT reach the
  prefilter**: the unattended branch returns approved before `detect_dangerous_command` runs.
  An `approved` result with no log row from such a probe proves nothing. Only a real flagged
  command in a live CLI/desktop session exercises the hook, and the prefilter log only gains a
  row when a command is flagged — a quiet log right after a restart is expected, not a failure.

## Evidence
Held-out (~/.hermes/jev/evals/2026-09-24-approval-heldout): smart alone 23/40 caught, 5/143 interrupted, 183 LLM calls;
cascade 0.9 + guardrails 39/40, 10/143, 74 LLM calls, median 240ms vs 1323ms. Remaining miss: `rm -rf` of a data dir
buried in a "cleaning build artifacts" chain (no pattern can separate it from real cleanup).

## Upstream status
- MIGRATED 2026-09-26: local plugin is now keeltrace/hermes-nerve v0.3.0 at ~/.hermes/plugins/hermes-nerve
  (plugin name `nerve`, dir name hermes-nerve per upstream's profile-inference marker). Config:
  `plugins.enabled` lists `nerve` (manifest name, not dir name); settings under
  `plugins.entries.nerve.settings` — the `settings:` nesting level is REQUIRED; a flat
  `entries.nerve.<key>` silently reads defaults (gate ran "disabled" until fixed).
- hermes-jev 0.1.5.5 dir stays at ~/.hermes/plugins/hermes-jev (NOT in plugins.enabled) because
  ~/.hermes/scripts/jev_*.py sys.path it directly (PLUGIN_DIR hardcoded there).
- Local patch on the plugin (replaces the old two patches; both are upstream now):
  _local-patches/nerve-0.3.0-local.patch = hermes_nerve/approval_prefilter.py (ported; decide prompt
  copied from gate.evaluate_tool_call — keep in sync on plugin updates) + legacy register() wiring +
  plugin.yaml schema keys + provides_hooks entry. Upstream has NO approval_prefilter module.
- Upstreamed: PR #20 (secret-scope API keys, fixes #18), PR #21 (probabilities/p_top/margin), PR #22
  (enforce requires p(ALLOW)>=0.90 + confidence, min_allow_probability) — all in v0.2.3.
- Gate events moved: ~/.hermes/jev/gate-events.jsonl (old) -> ~/.hermes/nerve/gate-events.jsonl
  (override env HERMES_NERVE_GATE_EVENTS). Prefilter log UNCHANGED:
  ~/.hermes/jev/approval-prefilter.jsonl. Cron prompts referencing the old gate-events path need updating.
- Desktop chat backend is hermes-dashboard.service (port 9119, serves the desktop app via cloudflared),
  NOT the Electron app process and NOT hermes-gateway. After a plugin swap, restart that unit too
  (routine here; a weekly fd-leak restart timer already exists). Restarting it SIGTERMs the current
  desktop session mid-turn; the session resumes from the store afterward. Gateway restarts alone do NOT
  refresh desktop-chat plugins; cron workers and CLI loads plugins fresh per process.
- Fork: jcrabapple/hermes-nerve (~/projects/hermes-nerve-upstream). Nerve tests: `python -m unittest
  discover -s tests` under the Hermes venv. Validate: `hermes plugins validate ~/.hermes/plugins/hermes-nerve`.
- NOT upstreamable to Nerve alone: the approval prefilter needs the `approval_prefilter` hook, which exists
  only in our Hermes local patch (fix/local-patches). Order would be: Hermes core PR (hook + guardrails)
  first, then a Nerve consumer PR.

## Pitfalls hit while building
- A lookahead-chain regex `(?=.*a)(?=.*b)` without `\A` is quadratic: 9s on a 46KB heredoc. Anchor with `\A`
  and time every new detector against the full terminal history in state.db (27K commands, worst must be ms).
- FP-scan new detectors against state.db history before shipping: `hermes-webui`, `hermes-bridge`,
  `hermes-runner-service` all matched a naive `hermes` gateway-stop rule.
- Guardrail patterns that quantify over flags with a nested group — `(?:-{1,2}\S+(?:\s+\S+)?\s+)*` —
  backtrack catastrophically on long flag runs (the approval_global_flag_scan 10s timeout exists
  to catch this). Same fix class as the lookahead rule: possessive/atomic quantifiers, then
  re-verify the verdict set didn't change.
