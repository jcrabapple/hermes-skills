# Verifying customer-portal capabilities in a real session

A configuration read proves what the API stored, not what the customer sees.
Before telling anyone the portal is fixed — or that it is broken and they must
use the dashboard — mint a session and walk it.

## Mint a session

```bash
curl -sS -X POST https://api.stripe.com/v1/billing_portal/sessions -u "$KEY:" \
  -d "customer=$CUS" -d "return_url=https://<site>/settings"
```

The response `url` is a bearer secret for that customer's billing page. Write it
to a temp file for the browser, then delete the file; it is not listable again
and it expires.

## Walk the flow (read-only)

1. Open the session URL. The subscription panel shows the current price, `Your
   next billing date is <date>`, the card on file, and the invoice history — the
   cheapest reliable way to date a screenshot the customer sent you.
2. Click `Update subscription`. The plan selector renders every price on the
   product; the current plan is marked `Selected`.
3. Select a DIFFERENT plan and click `Continue`. The confirm screen is where
   promo codes live: an `Add promotion code` control (the input's
   `aria-label` is `Add promotion code`) with `Apply`, above the card and the
   `Confirm` / `Go back` buttons.
4. Leave with `Go back` or by closing the tab. **Never click `Confirm`** on a
   live customer's session you are only inspecting.
5. Re-read the subscription afterwards and confirm price, period bounds, and
   `cancel_at_period_end` are unchanged, so you can say you inspected without
   touching anything.

## What the entry points depend on

- `features.subscription_update.enabled: true` — without it there is no update
  screen, therefore nowhere to type a code.
- `default_allowed_updates` must include `promotion_code` (and `price`, for the
  selector). Both are API-settable; see the parent skill.
- The customer needs an active subscription; the update flow hangs off one.

## Where a code can and cannot be entered

Checkout at signup is the only place a code applies to a new subscription. A
customer who already entered a card (trial, card on file) has exactly two ways
to redeem a code that reached them late:

- customer self-serve: Update subscription → Continue → Add promotion code →
  Confirm;
- operator: `POST /v1/subscriptions/$SUB -d
  "discounts[0][promotion_code]=$PROMO_ID"`.

Confirm which price the code was quoted against before claiming it is applied:
50% off a monthly plan is a different number than 50% off the yearly one, and a
customer holding a yearly-plan deal on a monthly subscription will notice.
