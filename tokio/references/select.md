# select! and per-task concurrency
Source: guide chapter `tokio.rs/tokio/tutorial/select` ("Select"). Macro: `tokio::select!` (feature `macros`).

## Core semantics
```rust
tokio::select! {
    val = rx1 => { println!("first: {:?}", val); }
    val = rx2 => { println!("second: {:?}", val); }
}
```
- Waits on multiple async computations, returns as soon as ONE completes.
- **The losing branches are dropped.** Dropping a future IS cancellation; all state in it is
  gone. Work already performed is not rolled back.
- Branch syntax: `<pattern> = <async expression> => <handler>,` - max 64 branches.
- Every async expression starts immediately and runs concurrently. When one finishes, its
  result is matched against `<pattern>`; on match, the rest are dropped and `<handler>` runs.
- If the result does NOT match the pattern, that branch is DISABLED and the others keep
  running (a `None` from a closed channel does not end the select).
- `else => { ... }` runs when no branch remains enabled (e.g. all channels closed).
- Polling order is randomized by default to prevent starvation across `loop` iterations.
  Only one branch's value is consumed per evaluation; nothing is lost in other channels.

## Return values, `?`, and preconditions
- `select!` returns the `<handler>` expression's value; ALL handlers must evaluate to the
  same type. Use `()` when the result is unneeded.
- `?` inside an async expression propagates out of THAT expression (its output becomes a
  `Result`); `?` inside a handler propagates out of the whole `select!`.
- A branch may carry a precondition: `res = &mut operation, if !done => { ... }`. It is
  checked before polling; false disables the branch.

## Patterns
- Any Rust pattern works: `Some(v) = rx1.recv() => ...`. Non-matching results disable the
  branch rather than panic.
- `_ = expr => {}` when the value is irrelevant (typical for an accept-loop branch).

## Borrowing (the big advantage over `spawn`)
- Unlike `tokio::spawn`, branches do NOT need to own their data: they may borrow.
- Multiple branches may borrow the same value immutably, or ONE branch may borrow it mutably.
- Because only one handler ever runs, each handler may mutably borrow the same data.
```rust
let mut out = String::new();
tokio::select! { _ = rx1 => out.push_str("rx1"), _ = rx2 => out.push_str("rx2") }
```

## Running one operation across many selects
```rust
let operation = action();
tokio::pin!(operation);            // required: awaiting a reference needs a pinned future
loop {
    tokio::select! {
        _ = &mut operation => break,
        Some(v) = rx.recv() => { if v % 2 == 0 { break; } }
    }
}
```
- Call the async fn ONCE, outside the loop, and select on `&mut operation` so every
  iteration resumes the SAME future instead of starting a new one.
- Missing `tokio::pin!` produces `no method named 'poll' found for struct
  Pin<&mut &mut impl Future>` plus a note that `Unpin` is not satisfied -> pin the future.
- Resetting an in-flight operation: `operation.set(action(Some(v)))` (`Pin::set`).
- Awaiting a reference to an ALREADY COMPLETED future panics with
  `'async fn' resumed after completion` - disable the branch with `, if !done` once done.

## Cancellation propagation (two-phase)
- Dropping a receiver notifies the sender: `oneshot::Receiver`'s `Drop` closes the channel,
  and the sender can observe it with `tx1.closed()` (a future) and abandon its own work:
```rust
tokio::select! {
    val = some_operation() => { let _ = tx1.send(val); }
    _   = tx1.closed()      => { /* operation cancelled; drop it */ }
}
```
- Types can implement `Drop` to clean up background resources this way.

## Interruptible accept loop
```rust
tokio::select! {
    _ = async {
        loop { let (socket, _) = listener.accept().await?;
               tokio::spawn(async move { process(socket) }); }
        Ok::<_, io::Error>(())
    } => {}
    _ = rx => println!("terminating accept loop"),
}
```
- The trailing `Ok::<_, io::Error>(())` helps the type inferencer in async blocks.

## spawn vs select: two different concurrency models
- `tokio::spawn` = a new TASK, an independent scheduling unit. Tasks can run simultaneously on
  different OS threads; like a spawned thread, they cannot borrow.
- `select!` = multiplexes branches on the SAME task. Branches never run simultaneously;
  they interleave at `.await` points, and they can borrow.
- A spawned task has the same restriction as a spawned thread: no borrowing.

## Pitfalls
- Assuming a losing branch's side effects survive: it is dropped, mid-operation.
- Forgetting `else` when patterns can fail to match -> the macro must still yield a value.
- Handlers of differing types -> compile error.
- Starvation: without randomized polling, a permanently-ready first channel starves the rest.
- Resuming a completed future via `&mut` -> panic; add a precondition.
