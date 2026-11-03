# Tasks and spawning
Source: guide chapter `tokio.rs/tokio/tutorial/spawning` ("Spawning"). API: `tokio::spawn`, `tokio::task::JoinHandle`.

## The accept-loop shape (canonical server skeleton)
```rust
#[tokio::main]
async fn main() {
    let listener = TcpListener::bind("127.0.0.1:6379").await.unwrap();
    loop {
        let (socket, _) = listener.accept().await.unwrap();
        tokio::spawn(async move { process(socket).await }); // socket moved in
    }
}
```
- Without `spawn`, the loop blocks on each connection: one-at-a-time processing.
- Tokio type names deliberately mirror `std` (e.g. `TcpListener`), with `async fn` methods.
- Concurrency != parallelism: many tasks run concurrently on ONE thread; parallelism needs threads.

## What a task is
- A task is an async green thread created by passing an `async` block to `tokio::spawn`.
- `tokio::spawn` returns a `JoinHandle`; `.await` it to get the block's return value.
- `JoinHandle.await` yields `Result<T>`: `Err` when the task panicked OR was forcefully cancelled because the runtime shut down.
- Spawning submits the task to the scheduler; it may run on the spawning thread, another
  worker, and can migrate between threads while suspended.
- Cost: one allocation and 64 bytes of memory. Spawning thousands or millions is expected.

## Bounds the spawned future must satisfy: `Send + 'static`
### `'static`
- A spawned task owns its data; it may not borrow locals of the spawning function.
- The compiler does NOT auto-capture by move:
```rust
task::spawn(async { println!("{:?}", v); }); // E0373: async block may outlive
task::spawn(async move { println!("{:?}", v); }); // fixed: v moved in
```
- `T: 'static` means the TYPE would still be valid if kept forever (the compiler cannot know
  how long a spawned task lives). It does NOT mean a leak.
- Data shared by several tasks must go through `Arc` (or a channel), not a borrow.

### `Send`
- Only data held **across** `.await` points must be `Send`, because the runtime may move the
  task to another thread at each yield. Data dropped before the `.await` is irrelevant.
- Failing example (does not compile):
```rust
tokio::spawn(async {
    let rc = Rc::new("hello");
    yield_now().await;     // rc used after await -> future is !Send
    println!("{}", rc);
});
```
- Fix: scope it so it is dead before the `.await` (the `Rc` case above works when the `Rc` is
  dropped in an inner block before `yield_now().await`).
- Error signature to recognize: `future cannot be sent between threads safely` /
  `T: Future + Send + 'static, required by this bound in tokio::task::spawn`.

## Related tools
- `tokio::task::yield_now()` - explicit cooperative yield (used above).
- Per-connection `async move` blocks are the standard way to own a socket inside a task.
- `std::sync::Arc` for shared handles; the guide calls any value that provides access to
  shared state a **handle**.
- `bytes::Bytes` instead of `Vec<u8>` when payloads get cloned: shallow, ref-counted clone
  (roughly an `Arc<Vec<u8>>` with extra capabilities). Dependency: `bytes = "1"`.

## Pitfalls
- Spawning without `move` on borrowed data -> E0373. Compiler suggests the fix.
- Holding a non-`Send` value (e.g. `std::sync::MutexGuard`, `Rc`) across `.await` -> the
  `Send` bound error above, even if the code looks fine.
- Fire-and-forget `spawn` swallows panics until you `.await` the handle.
- Accept loops that process inline serialize all connections; spawn per connection.
