# Async in depth: futures, executors, wakers
Source: guide chapter `tokio.rs/tokio/tutorial/async` ("Async in depth").

## Futures
- A future is any value implementing `std::future::Future`:
```rust
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context) -> Poll<Self::Output>;
}
```
- `Output` is the result produced on completion; `Pin` is what lets async fns borrow.
- Rust's future is NOT a background computation - it IS the computation. The owner advances
  it by calling `poll`. Async Rust is lazy: calling an `async fn` builds a future and runs
  nothing until `.await` polls it.
- Futures compose: polling the outer future polls the inner ones.
- An `async fn` desugars to an anonymous enum-like state machine (`State0` -> `State1(inner)`
  -> `Terminated`), which is why everything held across an `.await` is stored in the task.

## Executors
- The executor is whatever calls `poll` on the outermost future: `tokio::spawn` or the
  `#[tokio::main]` future. That is the whole contract - async/await is traits, so third-party
  crates (Tokio) supply execution.
- A naive executor (the guide's Mini Tokio) just loops over a queue polling everything: it
  never sleeps and burns CPU. Real runtimes sleep until a waker fires.

## Wakers
- `Context::waker()` returns a `Waker` bound to the current task; `Waker::wake()` tells the
  executor to schedule that task again.
- **Contract: returning `Poll::Pending` obligates you to signal the waker at some point.**
  Forgetting = the task hangs forever. This is the single most common hand-written-future bug.
- Signaling when not actually ready is legal but causes a busy loop (wasted CPU, immediate
  re-poll).
- Wakers must be `Send + Sync` (they can cross threads and be cloned). Executor plumbing is
  usually a channel: `wake()` pushes the task onto the schedule queue.
- Mini Tokio's task harness: `TaskFuture { future, poll }` + `impl futures::task::ArcWake`
  (from the `futures` crate) avoids hand-rolling `RawWakerVTable` unsafe boilerplate.

## Spurious wake-ups and migration
- Spurious wake-ups are allowed - even AFTER a future returned `Ready`. But polling a future
  that already returned `Ready` is NOT allowed and panics. Guard: only poll if
  `self.poll.is_pending()`.
- A future can move between tasks while running (e.g. it is polled once, then spawned into
  another task and awaited there). Therefore **each `poll` may pass a DIFFERENT waker.**
  You must store the waker and replace it when `!waker.will_wake(cx.waker())`.
- Consequence for hand-rolled futures: spawn the background thread only on the first poll,
  but keep updating the stored waker on every later poll.

## Using `tokio::sync::Notify` instead of raw wakers
```rust
async fn delay(dur: Duration) {
    let notify = Arc::new(Notify::new());
    let n = notify.clone();
    thread::spawn(move || { /* sleep then */ n.notify_one(); });
    notify.notified().await;
}
```
- `Notify` handles waker bookkeeping (including the recorded-waker problem). Reach for it
  before implementing `Future` by hand.

## Send / Sync (the guide's definitions)
- `Send`: may be moved to another thread (most types; `Rc` is not).
- `Sync`: may be concurrently accessed through `&T` (`Cell` is `Send` but not `Sync`).
- These bounds are exactly why `tokio::spawn` requires `Future + Send + 'static` - see
  `references/tasks-and-spawning.md`.

## Mental model summary
1. async Rust is lazy; it needs a caller to poll.
2. Wakers link a future to the task polling it.
3. Not ready -> `Poll::Pending` + record the waker.
4. Ready -> resource calls `wake()`; executor schedules the task.
5. Executor polls again; progress happens.

## Pitfalls
- Returning `Pending` without arming a waker: silent hang.
- Storing the first waker forever: task migrated, wake goes to the wrong task.
- Polling a completed future: panic (`'async fn' resumed after completion`, see
  `references/select.md`).
- Re-polling after `Ready` in a hand-rolled executor: panic; check `is_pending()` first.
