# Plaid Liabilities Integration (credit-card sync)

Verified against the live production API. Re-check the docs if this is stale.

## Quota reality
- Trial/developer plans give a LIFETIME number of connected Items. Unlinking or deleting an
  Item does NOT free the slot. Never let any automated process (subagent, test, cron) create
  Items — reserve live Link completions for the user clicking through in their browser.
- Production keys are rejected by the sandbox environment (INVALID_API_KEYS) and vice versa.
  That error means wrong env, not bad keys.

## What works (verified request shapes)
- `/link/token/create` with `products=["liabilities"]`,
  `account_filters={"credit":{"account_subtypes":["credit card"]}}`, `client_name`,
  `language`, `country_codes:["US"]`, `user.client_user_id` succeeds on production.
- `redirect_uri` is OPTIONAL for desktop/mobile-web Link: without it, Link opens the bank's
  OAuth in a popup (new tab on mobile) and works. Passing an unregistered redirect_uri
  returns 400 INVALID_FIELD. Only add `redirect_uri` after registering the exact URL in
  dashboard (API -> Allowed redirect URIs); redirect flows are only needed for webviews
  (browsers embedded in mail/chat apps).
- Update mode (re-auth a login_required Item): same endpoint with the item's access_token
  and NO products/filters.

## Response mapping notes
- Plaid amounts are float dollars; convert with `Decimal(str(x)) * 100` rounded half-up.
- `balances.current` is positive = amount owed; clamp negatives to 0.
- Card APR: if `credit.aprs[]` entries have `balance_subject_to_apr > 0`, use the
  balance-weighted average of `apr_percentage` (handles promo-balance buckets); else fall
  back to the `purchase_apr` entry; empty array -> keep the manually-entered APR.
- `minimum_payment_amount` and `next_payment_due_date` may be null -> keep existing values.
- Sync'd balances are the source of truth: record a balance_log row only on change, freeze
  the month's plan balance at the first sync of the month, and don't let manual payment
  logging mutate a synced card's balance (the payment posts to the bank within days).

## Storage
- Access tokens are secrets: Fernet-encrypt before storing, decrypt only at call time, and
  never return them from any API route or export. Never log request bodies (they carry the
  client secret) or tokens.

## Testing
- Mock the HTTP layer with `httpx.MockTransport` injected into the client wrapper; tests
  never touch plaid.com. Add a one-off CLI (reads the same env, prints per-item status)
  for the daily-sync systemd timer, exiting 0 even when an item needs re-login.
