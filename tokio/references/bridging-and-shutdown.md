# Bridging sync/async and graceful shutdown
Sources: guide topics `tokio.rs/tokio/topics/bridging` and `.../topics/shutdown`.

## Bridging with sync code
`#[tokio::main]` expands to:
```rust
fn main() {
    tokio::runtime::Builder::new_multi_thread().enable_all().build().unwrap()
        .block_on(async { /* your main */ });
}
```
- `block_on(future)` enters the async context from a synchronous caller and returns the
  result. Everything below is variations on that.
- `enable_all()` turns on the IO and timer drivers. Without it the runtime cannot do IO or
  timers (a classic "my sleep never fires" cause).

### Approach 1: store a `Runtime`, call `block_on`
```rust
pub struct BlockingClient { inner: Client, rt: Runtime }
impl BlockingClient {
    pub fn connect<T: ToSocketAddrs>(addr: T) -> Result<BlockingClient> {
        let rt = tokio::runtime::Builder::new_current_thread().enable_all().build()?;
        let inner = rt.block_on(Client::connect(addr))?;
        Ok(BlockingClient { inner, rt })
    }
    pub fn get(&mut self, key: &str) -> Result<Option<Bytes>> { self.rt.block_on(self.inner.get(key)) }
}
```
- Use `current_thread` when you do one thing at a time: it spawns no threads.
- **Warning from the guide:** a `current_thread` runtime only runs while `block_on` is in
  progress. Once `block_on` returns, spawned tasks FROZEN until the next `block_on`. Use
  `multi_thread` if background tasks must keep running.
- Non-async methods on the wrapped type are called directly, no runtime involved.

### Approach 2: `Runtime::spawn` background tasks
```rust
let runtime = Builder::new_multi_thread().worker_threads(1).enable_all().build()?;
let mut handles = Vec::new();
for i in 0..10 { handles.push(runtime.spawn(my_bg_task(i))); }
// ... do sync work while tasks run ...
for handle in handles { runtime.block_on(handle).unwrap(); }   // JoinHandle is a future
```
- MUST be `multi_thread`: on a `current_thread` runtime, spawned tasks only run inside
  `block_on`, so a blocking `std::thread::sleep` would finish before any task starts.
- Getting results back: `.await` the `JoinHandle`s via `block_on`, use `tokio::sync::mpsc`,
  or mutate a `Mutex`-protected shared value (good for a GUI progress bar read each frame).
- `Runtime::spawn` also exists on `tokio::runtime::Handle`, which is cheap to clone - each
  handle can spawn onto the same runtime.
- Use case given: background network requests in a GUI app (GUI thread stays free).

### Approach 3: runtime on its own thread + message passing (most flexible)
```rust
let (send, mut recv) = mpsc::channel(16);
let rt = Builder::new_current_thread().enable_all().build().unwrap();
std::thread::spawn(move || {
    rt.block_on(async move {
        while let Some(task) = recv.recv().await { tokio::spawn(handle_task(task)); }
        // recv() returns None when all senders drop -> thread exits
    });
});
// caller side (sync): send.blocking_send(task)  -- blocking, right for sync callers
```
- Build the runtime BEFORE spawning the thread so `unwrap()` failures surface cleanly.
- `blocking_send` is the sync-side counterpart of `send().await`; its `Err` means the runtime
  has shut down.
- This is an [actor] (ryhl.io/blog/actors-with-tokio). Add a `tokio::sync::Semaphore` to cap
  concurrency, or a second channel for replies.

### Choosing
| Situation | Approach |
|---|---|
| sync API over an async library | 1: `block_on` (current_thread) |
| sync app that fires background work | 2: `runtime.spawn` (multi_thread) |
| long-lived bridge / high control | 3: dedicated thread + channel |
| a few blocking calls INSIDE async code | `tokio::task::spawn_blocking` (see below) |

## Graceful shutdown - three parts
1. **Decide when** - usually an OS signal:
```rust
match signal::ctrl_c().await { Ok(()) => {}, Err(err) => eprintln!(...) }
```
   Multiple triggers (internal + ctrl_c) -> an unbounded mpsc + `tokio::select!` over
   `signal::ctrl_c()` and `shutdown_recv.recv()`.
2. **Tell everyone** - `tokio_util::sync::CancellationToken`:
   - `let token = CancellationToken::new();` clone it into every task that must stop.
   - Inside a task: `tokio::select! { _ = token.cancelled() => {...} _ = work => {...} }`.
   - `token.cancel()` on any clone cancels ALL of them (clones are indistinguishable).
   - Because it is a notification, not a kill, the task can flush buffers, send a goodbye
     frame, or commit before exiting.
3. **Wait for everyone** - `tokio_util::task::TaskTracker`:
```rust
let tracker = TaskTracker::new();
for i in 0..10 { tracker.spawn(some_operation(i)); }
tracker.close();          // close AFTER spawning everything
tracker.wait().await;     // resolves only when all contained futures are done
```

- Working reference implementation: mini-redis `src/server.rs` + `src/shutdown.rs`.

## Pitfalls
- `current_thread` + non-`block_on` periods => tasks silently frozen (the #1 bridging bug).
- Forgetting `.enable_all()` => no IO, no timers.
- Creating a fresh `Runtime` per call (per request) leaks threads; keep one runtime or use
  `block_in_place`/`spawn_blocking` inside an existing one.
- Shutting down by dropping the runtime while tasks are mid-write: cancel tokens + tracker
  exist so work can finish cleanly.
- `blocking_send`/`recv` from INSIDE async code blocks a worker thread - use `send().await`.

[actor]: https://ryhl.io/blog/actors-with-tokio/
