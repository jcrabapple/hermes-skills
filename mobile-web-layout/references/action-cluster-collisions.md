# Action-cluster collisions in table cards (mobile)

Pattern hit live on FeedEcho's admin page (v1.26.4, 2026-08-28). Full session
detail: `feedecho` skill, `references/admin-mobile-actions-1.26.4.md`.

## Symptom

A data row's action cell holds several controls side by side — standalone
buttons plus select+button / input+button pairs — and on a phone they overlap
at the right edge: a label clips under the floating dropdown, "Extend trial"
cuts off, and `white-space: nowrap` stops labels from wrapping.

## Fix (mobile media block only; desktop untouched)

```css
td[data-label="Actions"] { display: block; white-space: normal; }  /* one cluster per line */
/* each cluster stays an internal flex row: dropdown beside its button */
td[data-label="Actions"] .inline-form { display: flex; align-items: center; gap: .5rem; }
td[data-label="Actions"] select,
td[data-label="Actions"] input { max-width: 9rem; min-height: 44px; }
```

Standalone buttons land on their own line; paired controls (plan dropdown +
Set plan, days input + Extend trial) keep their side-by-side cluster. Cap
select/input widths (9rem worked) and enforce 44px touch targets.

## Selector gotcha — the silent no-op

Before writing a class-based mobile rule, confirm the class actually exists on
the page you are fixing. The admin table's action cells never carried
`.action-cell` — that class exists only on the accounts/feeds/echoes/history
tables, so `grep -c action-cell` found hits ONLY inside inlined CSS, never in
the admin template's markup. A `.action-cell` rule therefore matched zero
elements and the first fix did nothing, silently.

Rules that came out of it:
1. Grep the TEMPLATE for the class, not just the CSS, before targeting it.
2. Prefer hooking what the page demonstrably renders — `td[data-label="Actions"]`
   (the admin rows do carry that data-label; the CSS class they don't).
3. When a rendered screenshot still shows the old layout after a CSS edit,
   assume the rule is not in the served CSS at all: grep the rendered CSS for
   the rule, check the media block landed where you think (a patch can orphan
   rules outside their media query), and grep the template for the selector.
   A broken-looking screenshot after a "fix" is usually a selector that
   matches nothing, not a CSS cascade problem.

## Verification

Render the real page (TestClient, seeded rows), headless Chrome at 390px
before/after + 1280px regression guard, and pin the contract with tests that
assert the rule targets the selector the page actually renders. Red-check
against the pre-fix tree. Bump the stylesheet cache-buster and prove the live
page serves it.
