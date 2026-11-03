# Interaction Policies (GoToSocial-only)

Per-post rules for who may reply, boost, or favourite. Mastodon has no equivalent; GTS exposes
the policy on every status and accepts one on compose, so a client can both SET and ENFORCE
it. Nothing about it is federated for you — enforcement in the UI is yours to compute, which
is why it is a differentiator rather than a checkbox.

Confirm every field name against the running instance's swagger before coding: the docs' prose
and the API's keys differ (the docs say "always" / "with approval"; the API says
`automatic_approval` / `manual_approval`).

## Wire shape

A status carries `interaction_policy` with three rules — `can_favourite`, `can_reblog`,
`can_reply` — each holding two arrays: `automatic_approval` (allowed outright) and
`manual_approval` (allowed as a request the author approves). Entries are either a keyword
(below) or an ActivityPub URI naming one specific account.

Read a live one before trusting any schema:

```bash
curl -s "https://<instance>/api/v1/statuses/<id>" | jq .interaction_policy
```

Compose accepts `interaction_policy` as a JSON-encoded STRING parameter beside the usual
fields.

## Keyword vocabulary

`public`, `followers`, `following`, `mutuals`, `mentioned`, `author`, `me`.

- `author` — the post's author.
- `me` — **the user making the request: the VIEWER, not the author.** The instance's own
  swagger defines it that way. It is request-relative, so the same policy document reads
  differently to every reader, and a client that treats `me` as "the author" denies the very
  viewers the policy covers. (A review gate proposed exactly that inversion — get this from
  the spec, not from a reviewer's summary.)
- `followers` / `following` / `mutuals` — relative to the AUTHOR: who follows them, who they
  follow, who is mutual.
- `mentioned` — accounts mentioned in the post.

## Set-side trap: setting ANY rule restricts the unspecified ones

Leave one sub-policy at "default" in the composer and the server normalizes that unset rule to
the RESTRICTIVE value — likes lock to the author even though the UI showed Default. A composer
that posts only the sub-policies the user touched silently locks the rest. Either send all
three rules explicitly with the values the UI is displaying, or warn before saving. Verify by
reading the policy back off the created status, never by trusting the response to compose.

Summaries must filter the server's auto-appended entries: GTS adds `author`, `mentioned`, and
`me` to the arrays itself, so a naive join renders "followers + only the author + mentioned +
you" for a policy the user set with one word. Summarize the meaningful keywords and the
EFFECT ("replies from people you follow"), not the raw set.

## Enforce-side: gate the affordance, keep the server authoritative

- Gate locally only on keywords decidable from data the client holds — the viewer's own id
  (`me`), `author`, `mentioned`, and `public` when nothing else constrains the rule. The
  relationship keywords need the author's follower graph, which the client does not have for a
  remote author; treat those as undecidable and let the server answer.
- **A restrictive policy with no decidable keyword is NOT a pass.** Defaulting an unknown
  keyword to "allowed" ships a button that renders and then fails, on a post whose author
  asked to prevent exactly that. Unknown means gated for a third party.
- Never fold the author's own restriction into the undecidable set: a "nobody may interact"
  policy evaluated as undecidable leaves every action enabled for outsiders.
- Whatever the client computes, the server decides. Keep the local gate for affordance only,
  and surface the server's refusal if one arrives anyway.

## Verifying live

Post with a restrictive policy through the real composer, read the created status's
`interaction_policy` back through the API, view the post as a reader outside the allowed set
(second token, or the API as a non-follower), and confirm the chips and the disabled
affordances. Delete the test post afterwards — a policy is real state on the account, not a
preview.
