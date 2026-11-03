# Shared state
Source: guide chapter `tokio.rs/tokio/tutorial/shared-state` ("Shared state").

## Choose a strategy first
1. **Mutex-guarded state** - for simple data with cheap, non-async operations (a `HashMap`,
   `insert`/`get`).
2. **Dedicated task + message passing** - when the shared resource needs async work, e.g.
   an I/O primitive. Message-passing details are in `references/channels.md`.
Rule of thumb from the guide: first for simple data, second for I/O resources.

## The standard wiring
```rust
type Db = Arc<Mutex<HashMap<String, Bytes>>>;

let db = Arc::new(Mutex::new(HashMap::new()));
loop {
    let (socket, _) = listener.accept().await.unwrap();
    let db = db.clone();            // clone the HANDLE, not the data
    tokio::spawn(async move { process(socket, db).await });
}
```
- `Arc` lets many tasks, potentially on many threads, reference the same value.
- `bytes::Bytes` values make clone-in-`get` cheap (ref-counted, not copied).

## `std::sync::Mutex` vs `tokio::sync::Mutex`
- Use `std::sync::Mutex` in async code by default. Do NOT reach for the Tokio mutex
  unconditionally - that is a common mistake.
- An async mutex yields at `.await` while waiting, but it internally uses a synchronous
  mutex, so it usually buys nothing performance-wise.
- Guide's rule of thumb: a synchronous mutex is fine in async code as long as contention is
  low AND the lock is not held across `.await`.
- `tokio::sync::Mutex`'s one real feature: safe to hold across `.await`. It is more
  expensive, so prefer restructuring or message passing first.

## Holding a `MutexGuard` across an `.await`
Failing shape:
```rust
async fn increment_and_do_stuff(mutex: &Mutex<i32>) {
    let mut lock = mutex.lock().unwrap();
    *lock += 1;
    do_something_async().await;   // guard still alive -> !Send
}
```
- `std::sync::MutexGuard` is not `Send`, and the runtime moves tasks between threads at
  every `.await`.
- Fix 1: end the scope before the await (a real block, not `drop(lock)` - the compiler
  currently decides `Send` from scope information only, so explicit `drop()` still fails).
- Fix 2: wrap the mutex in a struct and expose only NON-async methods that lock internally:
```rust
impl CanIncrement { fn increment(&self) { let mut l = self.mutex.lock().unwrap(); *l += 1; } }
async fn f(c: &CanIncrement) { c.increment(); do_something_async().await; }
```
  This removes the guard from every async fn signature -> no `Send` error, no deadlock.
- Fix 3: `tokio::sync::Mutex` (`let mut lock = mutex.lock().await;`).
- Fix 4: message passing to a dedicated task.

## Why not just dodge the `Send` bound
If a task is suspended while holding the lock, another task may be scheduled onto the same
thread and try the same lock -> deadlock: the waiter blocks the holder. The waiter's thread
IS the holder's thread.
**Exception:** some mutex crates implement `Send` for their guards. Then there is no compiler
error at all - the code compiles and deadlocks silently.

## Contention
- Multi-threaded scheduler (default): a contended lock blocks the current task AND every
  other task scheduled on that thread.
- `current_thread` flavor (single-threaded): the mutex can never be contended. Good when
  only a few tasks and a handful of sockets; also good as the async core behind a sync API
  bridge (`tokio::runtime::Builder::new_current_thread`).
- When a sync mutex becomes the bottleneck, switching to the Tokio mutex is RARELY the fix.
  Prefer: (a) dedicated task + message passing, (b) shard the mutex, (c) restructure away
  from the lock.

## Sharding
```rust
type ShardedDb = Arc<Vec<Mutex<HashMap<String, Vec<u8>>>>>;
fn new_sharded_db(n: usize) -> ShardedDb { /* Vec of n Mutexes, wrapped in Arc */ }
let shard = db[hash(key) % db.len()].lock().unwrap();
shard.insert(key, value);
```
- Works when keys are independent (as in the key-value server).
- The simple version needs a fixed shard count decided at construction.
- Alternatives: `dashmap` (sophisticated sharded map), `leapfrog`, `flurry` (a port of Java's
  `ConcurrentHashMap`).
- Whatever you pick: still never hold the guard across an `.await` (compiler error or
  deadlock, depending on the guard type).

## Pitfalls
- Cloning `Arc<Mutex<T>>` before `spawn` is required - borrows of locals fail `'static`.
- Reaching for `tokio::sync::Mutex` by reflex adds cost and usually changes nothing.
- Sharding with `hash % len` needs a stable, decent hash or hot shards dominate.
