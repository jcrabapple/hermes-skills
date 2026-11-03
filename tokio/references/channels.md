# Channels
Source: guide chapter `tokio.rs/tokio/tutorial/channels` ("Channels").

## Why message passing (the manager-task pattern)
- Scenario: many tasks need one `Client` that requires `&mut self` (single connection).
  A `std::sync::Mutex` cannot be held across the required `.await`; a `tokio::sync::Mutex`
  serializes to ONE in-flight request and wastes a pipelining-capable connection.
- Solution: spawn ONE task that owns the resource. Everyone else sends it a message.
- The channel doubles as a buffer: requests queue while the manager is busy, then drain.
  Better throughput, and it extends naturally to connection pooling.
- Message shape is an enum, one variant per command, with a reply channel inside:
```rust
enum Command { Get { key: String, resp: Responder<Option<Bytes>> },
               Set { key: String, val: Bytes, resp: Responder<()> } }
type Responder<T> = oneshot::Sender<mini_redis::Result<T>>;
```

## The four Tokio channels
| Channel | Producers/consumers | Semantics |
|---|---|---|
| `tokio::sync::mpsc` | many -> one | bounded queue of many values; backpressure |
| `tokio::sync::oneshot` | one -> one | exactly one value; capacity is always 1 |
| `tokio::sync::broadcast` | many -> many | every receiver sees every value (history kept) |
| `tokio::sync::watch` | many -> many | no history: receivers only see the newest value |
- For many-to-many where each message goes to exactly ONE consumer, use the `async-channel`
  crate (Tokio has no such primitive).
- `std::sync::mpsc` and `crossbeam::channel` BLOCK the thread while waiting - not allowed in
  async code.

## mpsc usage
```rust
let (mut tx, mut rx) = mpsc::channel(32);   // capacity 32
let tx2 = tx.clone();                       // one clone per producing task
// ... inside spawned tasks: tx.send(cmd).await.unwrap();
while let Some(cmd) = rx.recv().await {
    // handle cmd
}
```
- When full, `send(...).await` sleeps until the receiver frees a slot (this IS backpressure).
- The `Receiver` cannot be cloned (mpsc = single consumer); move `rx` into the manager task.
- `recv().await` returning `None` == every `Sender` dropped == channel closed. Treat it as
  the shutdown signal for the manager (close the resource and exit the loop).
- Always `.await` the `JoinHandle`s of the senders/manager before `main` returns, or the
  process may exit before commands complete.

## oneshot usage (the reply path)
```rust
let (resp_tx, resp_rx) = oneshot::channel();
let cmd = Command::Get { key, resp: resp_tx };
tx.send(cmd).await.unwrap();
let res = resp_rx.await;              // Result<Result<T>>
// manager side:
let _ = resp.send(result);            // NO .await - oneshot::Sender::send completes immediately
```
- No capacity argument, no cloneable handles.
- `send` returns `Err` if the receiver already dropped (caller lost interest) - usually safe
  to ignore with `let _ = ...`.
- The receiving half of a oneshot is also a normal `Future`, so it can go in `select!`.

## Backpressure and bounded queues (guide's reliability section)
- Unbounded queues eventually exhaust memory and fail unpredictably; bound everything.
- Tokio avoids IMPLICIT queuing because futures are lazy: `loop { async_op(); }` never runs
  anything (no `.await`), whereas eager runtimes/callback systems keep queueing. With
  `.await`, the loop naturally waits for completion before repeating.
- Concurrency is always EXPLICIT. The four ways to add it: `tokio::spawn`, `select!`,
  `join!`, `mpsc::channel`.
- Bounds to pick per app: max open sockets in an accept loop, channel capacity, total
  in-flight tasks. Picking good bounds is a core part of writing reliable Tokio applications.

## Pitfalls
- Sharing a `&mut` resource across tasks without a channel: either `Arc<Mutex<_>>` (serializes)
  or a manager task (pipelines).
- Forgetting to clone `tx` for each task, or moving `rx` out of the loop.
- Treating `recv() == None` as an error instead of a normal close signal.
- Unbounded `mpsc::unbounded_channel` / `Vec` queues in a hot path.
