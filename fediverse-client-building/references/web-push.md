# Web Push for a Fediverse Client

Server: GoToSocial 0.22.x (advertises VAPID, implements the Mastodon push API). Client:
browser subscription plus service-worker handlers. The capability splits across two owners,
and that split is what makes verification the hard part.

## 1. Discovery, scope, and the key

- `GET /api/v2/instance` → `configuration.vapid.public_key`: the instance's VAPID public key,
  base64url. Read it at runtime, never hardcode it, and treat its absence as "this instance
  has no push" rather than an error.
- The OAuth grant needs the `push` scope alongside `read write follow`. A token minted
  without it fails at register time, so check the granted scopes before debugging the
  subscription.
- Decode the base64url key (strip padding, `-_` → `+/`) into a `Uint8Array` before passing it
  as `applicationServerKey`.

## 2. Subscribe and register

```js
const reg  = await navigator.serviceWorker.ready;
const sub  = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes });
const saved = await api('POST', '/api/v1/push/subscription', {
  subscription: sub.toJSON(),                       // endpoint + keys.p256dh + keys.auth
  data: { alerts: alertMap, policy: 'all' },
});
```

- Alert keys are per notification type and are the toggles the Settings UI exposes.
  GTS accepts the Mastodon six (`mention`, `follow`, `reblog`, `favourite`, `poll`,
  `update`) plus its own: `follow_request`, `status` (new post from a followed account),
  `admin.sign_up`, `admin.report`. "Full notification controls" means all ten, grouped
  (engagement / follows / moderation) — exposing only the six leaves the Settings panel
  lying about what the subscription actually delivers.
- Add an in-app TEST notification to that panel: build a synthetic payload locally and
  render it through the real display path. A headless harness can never prove a banner (see
  below), so this gives the user a way to confirm the plumbing without waiting for a real
  federated mention.
- Reconcile toggles with the server echo on login: seed the UI from the stored
  subscription's alert map, not from local assumptions — a second client or a fresh token
  can hold a map the local UI never wrote (a subscription belongs to a token, not the
  account).
- A toggle change is a `PUT` to the same endpoint carrying the COMPLETE alert map, not a
  partial patch: GTS normalizes unspecified sub-fields to restrictive once any field is set,
  so sending only the changed key silently locks the rest down.
- Disabling is `DELETE /api/v1/push/subscription` plus `sub.unsubscribe()`, in that order.
- Read the response back instead of trusting the write: the server echoes the alert map and
  reports `standard: true` for a modern RFC8291 (VAPID/aes128gcm) subscription. `standard:
  false` means the browser fell back to a legacy protocol and delivery behaviour will differ.

## 3. Service worker

```js
self.addEventListener('push', (e) => {
  const d = e.data ? e.data.json() : {};
  e.waitUntil(self.registration.showNotification(d.title || 'New notification', {
    body: d.body,
    tag: String(d.notification_id ?? Date.now()),   // one post = one live banner
    data: { id: d.notification_id, url: notificationRoute(d) },   // the LIST route, not a status URL
    icon: '/icon-192.png',
    badge: '/favicon.png',
  }));
});
```

- Tag by notification id so repeat activity on one post replaces its banner instead of
  stacking six of them.
- The service worker has no session and no API access; encode everything the click needs
  (notification id, target URL) into the notification's `data`.
- `notificationclick` must do three things: `close()` the notification, try `clients.matchAll({ type: 'window', includeUncontrolled: true })` and focus an existing window (navigating it to the tap target), and fall back to `clients.openWindow(url)`. Without the focus branch every tapped banner opens a new tab.

### The tap target: the payload carries a NOTIFICATION id, not a status id

`d.notification_id` is the id of the *notification*, and GTS has no
`GET /api/v1/notifications/{id}` to resolve it with — so a handler that builds
`#/statuses/<notification_id>` asks the thread view for a status that does not exist, and the
user taps a banner into "post unavailable". Check that the payload actually carries the
TARGET's own id before deep-linking by it; the field name is not evidence.

The resolution contract that works with list endpoints alone:

- The handler navigates to the notifications LIST carrying the id as a query param
  (`#/notifications?n=<id>`); both the focus branch and `clients.openWindow` use that URL.
- The view reads the param, finds the row, and resolves it:
  - **Status-bearing types** (mention, reblog, favourite, poll, update) go straight to
    `#/statuses/<n.status.id>` — the id comes from the LOADED notification, never the payload.
  - **Types with no status** (follow, follow_request) cannot open a thread: scroll the row
    into view and highlight it, then clear the highlight after a beat.
  - If the id is not on the first page, page deeper (cap it at two extra pages) before
    giving up, and land on the list rather than an error view when it cannot be found.
- Stamp `data-notification-id` on the row so the scroll-and-highlight target is findable
  without a second lookup pass.
- Keep the push and click handlers in the SAME service worker that serves the app shell, and
  note that a new handler only takes effect once the updated worker is active: subscribe
  after the update has settled, or the first push arrives at a worker that ignores it.

## 4. Verification ladder (prove each leg separately)

1. **Client subscribe.** No exception, and `pushManager.getSubscription()` returns the
   endpoint that was just registered.
2. **Server registration.** `GET /api/v1/push/subscription` with the SAME token shows your
   endpoint plus the alert map you sent.
3. **Trigger a real notification.** Post a mention of the account from a DIFFERENT instance so
   federation produces a genuine mention. A post from the same account never generates one,
   and a synthetic API call would only test your own code.
4. **Delivery.** Read the instance's own logs for the push-service POST:
   `podman logs gotosocial --since 10m 2>&1 | grep -iE 'fcm|push|WebPush'`
   A `POST` to the push service answering `201 Created` for your endpoint is delivery
   accepted. This is the authoritative end of harness-verifiable proof. The two log shapes
   matter: the accepted send is an INFO line quoting the push-service POST and its status
   code, while failures are ERROR lines (`error sending Web Push notification ...`) naming a
   subscription token. Match the endpoint in the INFO line against the endpoint your client
   registered; an ERROR line alone does not mean your registration failed, and an INFO line
   for a different endpoint does not mean yours was delivered.
5. **The banner and its tap target.** Real device, installed PWA, app closed. Hand this leg to
   the user and say exactly what to do.

## Pitfalls

- **A headless browser cannot prove the notification.** `registration.getNotifications()`
  returns `[]` because headless Chrome has no notification surface holding the render, so it
  is not evidence that the push handler failed. Firing more test mentions or polling it does
  not change that. Prove legs 1 to 4 in the harness, then stop and hand leg 5 to the user.
- **A subscription belongs to a login TOKEN, not to the account.** `GET
  /api/v1/push/subscription` with an older token returns 404 while the account plainly has a
  subscription registered. That is correct behaviour, not a lost registration: re-subscribe
  from the session that is actually running instead of chasing the mismatch.
- **Other clients' orphaned subscriptions error on every push and pollute the log.** The
  failure line names the offender (`error sending Web Push notification for subscription with
  token ID <id>`), so read that token ID before touching your own registration. A subscription left behind
  by a client that lost its token, or a relay whose TLS certificate lapsed
  (`tls: failed to verify certificate`), fails on every notification while YOUR registration
  answers 201 in the same second. Flag it to the user so the noise is not re-diagnosed as a
  bug in the new feature; there is no API to prune another client's subscription server-side.
- **Clean up the federated test posts** made from the other instance once the run is done.
- **Verify a deep link by navigating to the URL the HANDLER builds, on a payload that came
  from a real notification** — then read the final URL and confirm the target content
  rendered. A tap that lands on some valid page proves nothing about the id it carried, so
  drive the handler's own output rather than clicking around the app. An id that cannot be
  found must land on the list, never on a not-found view.
- **Push is not a substitute for the in-app notification list.** The client's own list comes
  from the API and its freshness depends on your polling or streaming, so a push that lands
  while the app is open is delivered independently of what the list shows.
