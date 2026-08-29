# Feature Proposal (Design Tracking Issue)

Use this template when proposing a non-trivial feature to a third-party
upstream **before** opening the first PR. The body is the canonical
design doc; each PR links back here. Best for repos where:

- The change is too big to fit in one reviewable PR (>500 LOC).
- The repo's maintainers prefer discussion before code.
- Multiple PRs need to ship in a known order (schema first, then
  connector, then wiring).
- You need to surface scope / out-of-scope decisions for sign-off.

Keep the issue body skim-friendly: 1-paragraph *Why*, 1-line *TL;DR*,
the *PR sequence table* (this is the load-bearing part), the
*storage/data model* if the change touches schema, the *auth/oauth*
shape if the change adds a new permission, an explicit *out of scope*
list (so reviewers don't argue about things you intentionally deferred),
a *validation plan* (what you'll run per PR), and 2-3 *questions for
maintainers* at the end. Linking the PR table cells back to the
relevant section makes review painless.

---

## Why

<One paragraph. What user-visible problem does this solve? Who is it
for? Why now?>

## TL;DR

<One or two sentences. Small / focused PRs, ~N LOC total, additive
only, all work builds on existing control plane.>

## Proposed PR sequence

| # | Title | What it adds | LOC | Depends on |
|---|---|---|---:|---|
| 1 | `<type(scope): short description>` | <one-line description of what lands> | ~N | — |
| 2 | `<type(scope): short description>` | <one-line description> | ~N | #1 |
| 3 | `<type(scope): short description>` | <one-line description> | ~N | #1, #2 |
| ... | | | | |

Keep PRs ≤700 LOC and reviewable in ≤15 min. If a PR would exceed
that, split further. The `Depends on` column makes the ship order
unambiguous.

## Data model (if schema-touching)

```sql
-- New table or migration here. Use SQL DDL directly; it forces you
-- to commit to column names + types in the proposal.
CREATE TABLE new_thing (
    ...
);
```

Explain *why* the model is shaped this way — call out alternatives
rejected and the tradeoff (e.g. typed-vs-key-value, separate-vs-merged
OAuth, additive-vs-migrating).

## Auth / OAuth (if permission-touching)

- New flow name and trigger command
- Required scopes and why
- Token storage path and file permissions
- Whether the new flow reuses an existing OAuth client or needs a
  new one (Google explicitly requires separate clients for Workspace
  vs Fitness scopes on unverified apps — call this out)

## Out of scope (intentionally)

- <thing that might be obvious to include but isn't, with a one-line
  reason it was deferred>
- <another>

The out-of-scope list is the single best defense against "while you're
here, can you also…" review comments. Update it during discussion.

## Validation per PR

Each PR runs against:

- `<secret-scan / lint / type-check command>` (the pre-push tripwire;
  blocks on staged secrets or local artifacts)
- `<test command for the touched scope>`
- `<integration test command, if applicable>` — e.g. for plugin
  changes, run the live end-to-end command and include observed
  before/after metrics in the PR body

## Questions for maintainers

1. <specific design decision the maintainer should weigh in on, with
   a recommended default>
2. <another, with default>
3. <another, with default>

Keep these to the decisions you genuinely cannot make alone. If you
have a strong default, state it — "I'd default to X unless you
disagree" makes the maintainer's job easier than a blank question.

## Local dev context

<If the proposal is informed by a personal setup the agent already
runs, link it. Maintainers like knowing you have skin in the game
and a real fixture to validate against.>

---

## Worked example

A real instance of this template is the [Google Health / Fitbit
connector proposal for `hermes-health-apollo`][example] — 8 PRs,
~3,100 LOC, additive-only schema, separate OAuth from existing
Workspace scopes. Body opens with the same `Why → TL;DR → PR table →
storage → OAuth → out of scope → validation → questions` flow.

[example]: https://github.com/Infinite-Labs-AI/hermes-health-apollo/issues/9
