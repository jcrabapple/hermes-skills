# Post-Upgrade Audit Reference

Detailed procedure for auditing a Hermes Agent installation after a version upgrade. Companion to the `hermes-audit` skill's Post-Upgrade Audit Workflow section.

## Why this exists as a separate workflow

The periodic full audit covers "is your setup lean and healthy?" Post-upgrade audit answers a different question: "did the upgrade change anything that affects my specific config?" The shapes are different — periodic is breadth, post-upgrade is delta.

## Full Procedure

### Step 1: Confirm the upgrade landed

```bash
hermes --version
hermes doctor
```

`hermes doctor` should report "Config version up to date". If it reports a version mismatch, follow the migration prompts before proceeding. The doctor output is the source of truth for "what config shape does this version expect."

### Step 2: Diff config against pre-update snapshot

Hermes creates state snapshots automatically under `~/.hermes/state-snapshots/`. Find the most recent pre-update snapshot and diff:

```bash
ls -lt ~/.hermes/state-snapshots/ | head -5
diff ~/.hermes/state-snapshots/<pre-update-timestamp>/config.yaml ~/.hermes/config.yaml
```

If the diff is empty, no config-level migration was needed (you were already on the right side of all new defaults, OR Hermes silently migrated values you didn't have set). If the diff shows changes, review each one against the release notes' described change.

### Step 3: Read release notes — categories that matter for an audit

Don't read the entire release notes linearly. Skim for these specific categories:

- **Default changes** for any setting you have in `config.yaml` (write_mode → write_approval, curator.consolidate, Hindsight recall_types, etc.)
- **Tool API changes** (e.g., `image_generate` gaining image-to-image support)
- **Tool removals** (e.g., agent-callable `send_message` removed)
- **Provider changes** (Hindsight default narrowing, Honcho gateway gating, etc.)
- **Config key deprecations** (boolean replacing tri-state, etc.)

For each relevant change, classify into one of four buckets (see Step 4 in SKILL.md).

### Step 4: Classify findings

| Bucket | Definition | User action |
|---|---|---|
| **Nothing to do** | Your existing config already matches the new default | Verify with `grep`, note in report, move on |
| **Decision needed** | New default is restrictive vs your workflow | Show the user the trade-off, let them decide |
| **Quiet upgrade** | New feature usable without config changes | Flag it so the user can opt in |
| **Migration required** | Old config key deprecated, new key required | Update config, verify with `hermes doctor` |

### Step 5: Memory hygiene check

If the upgrade changed the `memory` tool's API (e.g., v0.17.0 atomic batch operations), check current memory state and consider a cleanup pass. Memory entries that are purely operational (hostnames, version pins, build commands) become more obviously droppable when there's a new affordance for efficient cleanup.

### Step 6: Report

Format the response as:
1. **No config changes required** — small table showing existing-value vs new-default alignment
2. **Decision(s) for the user** — the specific knob and trade-off
3. **Quiet upgrades** — features now available
4. **Memory hygiene result** — before/after if cleanup was performed
5. **Skip** — features that don't apply to this user's setup (be honest about what's relevant vs. irrelevant)

## Example: v0.17.0 Audit (June 19, 2026 release)

Concrete findings from an actual post-v0.17.0 audit:

### Pre-audit state

- `hermes --version`: v0.17.0 (2026.6.19)
- `hermes doctor`: "Config version up to date (v30)" — clean
- Config diff: empty (no migration needed)

### Config alignment table

| Setting | User value | v0.17.0 default | Action |
|---|---|---|---|
| `memory.write_approval` | `false` | `false` | Nothing |
| `skills.write_approval` | `false` | `false` | Nothing |
| `curator.consolidate` | `false` | `false` | Nothing |
| `curator.auxiliary.model` | `null` | n/a | Nothing |
| Hindsight `recall_types` | unset | observation-only | Decision |
| `provider: hindsight` | yes | yes | Nothing |

### Decision surfaced

Hindsight's default `recall_types` narrowed to observation-only (#34079). User's task-oriented usage favors signal over breadth — recommended leaving the default. Documented as "watch for recall feeling too literal" rather than overriding pre-emptively.

### Quiet upgrades flagged

- `image_generate` now supports image-to-image editing (#48705). User has `image_gen` in multiple toolset profiles — usable immediately.
- `delegate_task(background=true)` (#40946) for fire-and-collect research.

### Skip (not relevant to user)

- iMessage via Photon (user is Discord-primary)
- Honcho / OpenViking / Supermemory provider changes (user uses Hindsight)
- Grok Composer via xAI OAuth (user has OpenRouter keys)

### Memory hygiene performed

User's inline `memory` tool was at 98% (2,157/2,200 chars). Atomic batch operations made cleanup a one-call job: 4 outright drops (operational hostnames, version pins, cron model inventory) + 4 trims (mixed entries → kept pointer, dropped detail) = 954 chars saved. Now at 54% headroom.

## Pitfalls

- **Don't blindly trust `hermes doctor`'s "config up to date" claim.** Verify the migration actually mapped old keys to new ones. Example: if user had `write_mode: confirm` in pre-update config, did it become `write_approval: true` post-update? Or did it silently drop? Read the diff.
- **Don't add new memory entries for things that are re-derivable from the version itself.** "v0.17.0 supports atomic memory ops" — `hermes --version` and skill description cover this. Memory budget is finite.
- **Do add new memory entries for things that change user workflow but aren't visible in config.** Guardrails ("blog posts must never mention X") and workflow rules ("uses Y not Z for this one workflow") belong in memory.
- **The release notes are descriptive of new behavior; they don't tell you what YOU need to do.** That's the audit's job. The mapping between "what changed in the software" and "what should change in your config" is the value-add.
- **Quiet upgrades are easy to miss because nothing in your config forces attention to them.** Force yourself to list them.
- **Skip recommendations should be honest about non-applicability, not omission.** If the user uses Hindsight, say "Honcho gateway changes don't apply" — don't just leave Honcho off the list silently.