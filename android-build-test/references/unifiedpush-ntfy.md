---
name: android-build-test
version: 1.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [android, unifiedpush, push-notifications]
    related_skills: [hermes-kanban-workflow]
---

# UnifiedPush + ntfy push notifications on Android

Use when building push notifications into an Android fediverse/Mastodon client via UnifiedPush (ntfy distributor). Protocol facts, server-side subscription APIs, and pitfalls discovered while adding push to Flare.

## Protocol facts

- **UnifiedPush is the layer; ntfy is one distributor.** The app ships an `org.unifiedpush.android.connector.PUSH_EVENT` intent-filter service (exported=false) subclassing `PushService` with `onNewEndpoint` / `onMessage` / `onRegistrationFailed` / `onUnregistered`. The user picks any UnifiedPush distributor app (ntfy = `io.heckel.ntfy` is the common one); never hardcode a distributor — enumerate with `UnifiedPush.getDistributors(context)` and let the user select; skip `UnifiedPush.register` entirely when none is saved or the saved one is no longer installed.
- **Registration passes VAPID keys.** `UnifiedPush.register(context, instance, messageForDistributor, vapid)`; the distributor returns a `PushEndpoint` whose `pubKeySet` carries the p256dh/auth keypair. If `pubKeySet == null` the distributor is misbehaving — treat as registration failure, do not register with the server without keys.
- **Instance string = your account key.** UnifiedPush routes messages back by the `instance` string you registered; use the app's account identifier. Parse it in every PushService callback; if it doesn't resolve to a known account, call `UnifiedPush.unregister` and drop the message.
- **Privacy pattern: push as a wake-up, not a payload.** `onMessage` ignores the (encrypted) body and enqueues a WorkManager fetch per account; the notification content comes from re-fetching the server timeline/notifications. This avoids leaking message content through the distributor and keeps notification rendering identical whether push or periodic fetch triggered it.

## Server-side subscription APIs (per fediverse platform)

- **Mastodon ≥ 4.0**: `POST /api/v1/push/subscription` with `endpoint`, `keys.p256dh`, `keys.auth`, and a `data` block of notification `events[]` to subscribe. Subscribe per account; delete the subscription when push is disabled for that account.
- **Misskey ≥ 13**: push subscription via `sw/register` with `endpoint`; pass `markAsRead=false` so messages still arrive after the client reads them, and honor the server's own push toggle (if the instance has push off, report push as disabled for that account rather than registering). HTTPS-only endpoints.
- **When push is turned off**, do best-effort server-side unsubscription per account (`push/subscription` DELETE on Mastodon) AND unregister every UnifiedPush instance locally — stopping only the local endpoint leaves dead server subscriptions that keep firing.

## Pitfalls

- **Don't launch durable work from PushService callbacks in a service-owned scope.** A PushService is short-lived; a `CoroutineScope` cancelled in `onDestroy()` can cancel the server-subscription POST in `onNewEndpoint` mid-flight, leaving the account silently unregistered. Use a process-wide scope (Koin-provided or `object` with `SupervisorJob() + Dispatchers.IO`) that is never cancelled, and guard each item in any batch loop with try/catch — one account whose server errors must not crash app start or skip the rest.
- **The one-distributor case must auto-save.** With exactly one distributor installed (the common 'user just installed ntfy' state) saving it as the selection is safe and expected; a flow that only records a selection when the user picks from a multi-item list leaves state 'no distributor saved' forever and the startup sync that skips when none is saved then becomes a permanent dead end. Also refresh the distributor list on screen resume — the cache predates the user installing the distributor app.
- **The app-start sync repairs, it does not own.** Settings toggles reconcile registration in the same interaction; the startup sync exists to heal out-of-band drift (endpoint changes, uninstalls). Wrapping the whole sync in a top-level catch (or guarded per-item) keeps one bad server key from crashing every launch.
- **The WorkManager default factory instantiates workers reflectively via `(Context, WorkerParameters)`.** Kotlin default parameters emit NO secondary constructor without `@JvmOverloads`, and a test that builds the worker directly through a test seam bypasses exactly that mechanism — pin it with a regression test that creates the worker through `WorkerFactory`/reflection the way WorkManager does.
- **Red-check the framework-path test.** Temporarily break the fix (e.g. comment out `@JvmOverloads`) and confirm the regression test fails, then restore; a green test nobody ever saw red can be testing the seam, not the mechanism.
- **Re-register on every app start.** Distributor selection, endpoints, and accounts all change out-of-band; a startup sync that re-registers every should-be-registered account and unregisters the rest self-heals stale state without a settings action.
- **ntfy itself is on F-Droid** (`https://f-droid.org/repo/io.heckel.ntfy_<versionCode>.apk`, versionCode via `https://f-droid.org/api/v1/packages/io.heckel.ntfy`) — useful for installing the distributor on a test device/emulator to exercise the full register → push → fetch loop.
