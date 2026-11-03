---
name: stripe-subscription-billing-ops
description: Use when operating Stripe subscriptions and promo codes.
license: MIT
metadata:
  tags: stripe, billing, subscriptions, promo-codes, customer-portal
---

# Stripe subscription billing operations (merchant side)

Operating a live Stripe account for a subscription product: applying promo
codes to existing subscriptions, repairing bad prorations, issuing credits,
configuring the customer portal, and proving the end state. Buyer-side checkout
is a different skill (`agent-shopping`).

Read-only recon first, every time: subscription (`items`, `discounts`,
`status`, `trial_end`, `cancel_at_period_end`, period bounds), customer
(`currency`, `balance`), upcoming invoice preview, portal configuration. Never
mutate before you have captured the "before" state — a repair you cannot prove
is not a repair.

## Non-negotiables

- **Set the HTTP method explicitly, never conditionally.** A curl wrapper that
  appends `-X DELETE` only when the request has a body sends body-less writes
  as GETs; Stripe answers `200` with the object unchanged and no error, which
  reads exactly like "the API refuses this" or "the key lacks permission".
  `deleted: true` in a response is the only proof a delete happened. When a
  write returns 200 with unchanged state, suspect your request method before
  the key's scopes.
- **Verify every write by reading the object back, then read the downstream
  effect** — upcoming-invoice preview, app DB row, webhook delivery. Absence of
  an error is not evidence.
- **Attribute the actor before you take or assign credit for a change.**
  Reconstruct from your app's request log (its own API calls), the object's own
  timestamps (invoice-item `created`, `canceled_at`, period start), and the
  portal/dashboard. Customers can change their own plan inside the portal; do
  not record it as your change, and do not assume an unexplained timestamp came
  from the code.
- **Deployed app code that never calls proration/invoice-item APIs means every
  proration line came from Stripe itself** (plan change, interval switch,
  trial end). Check the deployed source before hunting an app bug.
- Restricted keys are partial: some endpoints answer
  `more_permissions_required` (e.g. `tax/settings`) and some are not listable
  (`/v1/accounts/`). Confirm the endpoint is unreachable before declaring the
  state unknowable, and say which key scope you were missing.

## Applying a promo code to an existing subscription

```bash
curl -sS https://api.stripe.com/v1/subscriptions/$SUB -u "$KEY:" -X POST \
  -d "discounts[0][promotion_code]=$PROMO_ID"      # promo id, not the code string
curl -sS -X DELETE "https://api.stripe.com/v1/subscriptions/$SUB/discount" -u "$KEY:"
```

- A discount applied mid-period affects future invoices; it does not refund the
  current period.
- **`duration: once` on a trial subscription burns the discount on the next
  invoice — often a tiny trial-end proration, not the annual charge.** For
  "first year discounted" intent use `duration=repeating` with
  `duration_in_months=12` (`forever` ignores `duration_in_months`; `repeating`
  requires it), or the customer gets cents off instead of the deal. Card-on-file
  trial + once-coupon + any plan change reproduces this every time; treat it as
  a product defect in the trial→paid path, not a one-off.
- Changing the deal means a new coupon AND a new promotion code — a coupon's
  duration cannot be edited. Deactivate the old code (`active=false`) and create
  a replacement with the **same code string**: codes resolve by string at
  checkout, so whoever holds the old string keeps working. Re-state
  `max_redemptions` on the replacement, because caps do not carry over.
- Check which price the code was designed for before applying it. A percentage
  coupon works on any price, but a "half off the yearly plan" deal applied to a
  monthly subscription is $2, not the discount the customer was quoted — ask
  which plan they meant and fix the plan, not just the discount.
- Re-applying the same discount consumes extra redemptions: `times_redeemed`
  moves on the promotion code AND the coupon. Check `max_redemptions` before
  treating that as damage — an uncapped coupon makes it cosmetic. Verify with
  `GET /v1/promotion_codes` and `GET /v1/coupons/<id>`.

## Prorations, credits, drafts

- Standalone invoice items delete with `DELETE /v1/invoiceitems/<id>`.
- Proration lines that belong to a draft invoice created by a subscription
  cannot be removed — Stripe refuses with "You can't delete invoices created by
  subscriptions"; an empty $0 draft is only voidable from the dashboard.
- Customer credit: set a negative balance (`POST /v1/customers/$CUS -d
  "balance=-<cents>"`). It applies to the next invoice and carries forward.
- Preview repeatedly while working —
  `POST /v1/invoices/create_preview -d subscription=$SUB` — and read `total`,
  `amount_due`, `starting_balance`, `ending_balance`, `currency`, and the line
  items. A pending proration still shows in the preview after the underlying
  item is gone, so do not "fix" it twice.
- Reason in cents everywhere; the API returns integers.

## Rebuilding beats repairing

When a subscription has accumulated stray prorations, a spent discount, and an
interval switch, stop patching invoice items. Cancel it and create a FRESH
subscription on the target price so one real payment settles the intent — a
clean paid invoice is the proof the repair worked, and it resets the period
math to something a customer can read.

- Create the new subscription first, then cancel the old one. Both events reach
  the app; a cancel handler scoped `WHERE ... AND stripe_subscription_id = ?`
  no-ops on the stale event, while an unscoped one lapses the customer to trial
  seconds after activating them. Read the handler's WHERE clause before
  swapping, and read the app DB row (plan, status, subscription id) after.
- A log line is not a row. Handlers commonly log "canceled — lapsed to trial" on
  the 0-row path too, so a scary log line next to a correct DB row means the
  scoping held; check the row before declaring an app bug.
- Settle the money, not the paperwork. Test whether a credit or an extended
  period is silently deferring the charge (`customer.balance`, the preview's
  `starting_balance`) before you tell anyone when the customer will pay, and
  reverse any credit you added for a repair once the repair is done — a leftover
  credit swallows the next invoice and manufactures a "no charge until <year>"
  promise you then have to retract.
- Trial→paid conversion should bill at conversion. When the customer chose to
  start paying now, the first charge belongs on today's invoice at the
  discounted price, and the next one a period later at the standard price.

## Customer portal configuration

- `GET /v1/billing_portal/configurations` → `features.subscription_update`
  (`enabled`, `default_allowed_updates`, `products`) and `subscription_cancel`.
- **With `subscription_update.enabled: false` the portal offers no plan-change
  UI and no promo-code field at all** — customers with a code in hand have
  nowhere to type it and will open a ticket.
- All of it is API-settable — do not repeat the claim that promo-code entry is
  a dashboard-only toggle:

  ```bash
  curl -sS -X POST https://api.stripe.com/v1/billing_portal/configurations/$BPC -u "$KEY:" \
    -d "features[subscription_update][enabled]=true" \
    -d "features[subscription_update][default_allowed_updates][]=price" \
    -d "features[subscription_update][default_allowed_updates][]=promotion_code"
  ```

  `promotion_code` in `default_allowed_updates` is what puts "Add promotion
  code" on the update flow's confirm screen.
- `features.subscription_update.products` may be missing from the response
  schema on the API version you pin, and writes to it can no-op silently. The
  plan selector still renders every price on the product, so a missing
  `products` key is not by itself a failure and not worth more attempts.
- Prove it in a session, not in the config payload — see
  `references/customer-portal-verification.md` for the mint-and-walk recipe.
- Portal sessions are created per visit with a `return_url`, are not listable
  afterwards, and their URL is a bearer secret for that customer's billing
  page: save it to a temp file for the browser, delete the file afterwards, and
  keep it out of summaries.

## Reading a customer's portal screenshot

- Date it before trusting its numbers: the status-bar clock is the customer's
  local time (Europe/Lisbon is UTC+1 in summer). A screenshot taken during an
  incident shows the pre-fix total.
- "You will be charged in [currency]" is presentment/display text and can differ
  from the account's price currency for a foreign-issued card. Do not infer a
  repricing from it — confirm with `GET /v1/prices?product=<id>` (list every
  currency) and the customer's `currency` field. All-USD prices plus a USD
  customer means no EUR charge exists to explain.

## Reporting a billing repair

Give the verified end state as a short table (subscription status, discount,
credit, next invoice amount and amount_due, app DB row, error count), then name
any of your own mistakes plainly. Flag only durable defects and the settings the
user must change themselves (dashboard-only toggles, key scopes). Never present
an intended state as an observed one — read the object after every write.

- Re-derive every number you are about to state — the next charge, its date,
  the discount — from the live objects and their timestamps, especially when
  correcting something you said earlier. A self-correction announced from hand
  arithmetic that is itself wrong costs more trust than the original error; say
  "let me verify" and check first.
- Confirm the money actually moved. A paid invoice, or a payment intent with
  `status: succeeded`, is the proof; reporting the subscription object reports
  intent, not payment.
- When the customer's own model of the deal disagrees with the schedule, the
  schedule is what is wrong. Name the discrepancy, then change the schedule to
  match the deal rather than explaining the schedule back to them.
