# Getting started
Source: guide `tokio.rs/tokio/tutorial` (overview) + `.../setup` + `.../hello-tokio`.

## Prerequisites (what the guide itself asks for)
- Rust toolchain via [rustup]; check with `rustc --version`. The guide requires a minimum of
  Rust `1.45.0` (current Tokio MSRV is higher - see `references/releases-and-repo.md`).
- Familiarity with Rust; networking experience helps; Redis knowledge not needed.
- Tutorial scaffold: `cargo install mini-redis`, then run `mini-redis-server` and
  `mini-redis-cli get foo` (expects `(nil)`). Tutorial code lives in
  `github.com/tokio-rs/mini-redis`; the site's example code in
  `github.com/tokio-rs/website/tree/master/tutorial-code`.
- Getting help: Discord `discord.gg/tokio`, GitHub discussions.

## First program
```bash
cargo new my-redis && cd my-redis
```
```toml
[dependencies]
tokio = { version = "1", features = ["full"] }
mini-redis = "0.4"
```
```rust
#[tokio::main]
async fn main() -> Result<()> {
    let mut client = client::connect("127.0.0.1:6379").await?;
    client.set("hello", "world".into()).await?;
    let result = client.get("hello").await?;
    println!("got value from the server; result={:?}", result);
    Ok(())
}
```
Run: `cargo run` -> `got value from the server; result=Some(b"world")`.

## The concepts this code teaches
- **Sync-looking async**: only the `.await` operator marks the operation as async.
- **Synchronous programming** blocks the thread on anything that can't finish immediately
  (a TCP handshake). **Asynchronous programming** suspends the operation to the background
  and the thread keeps working; when it completes the task resumes where it left off.
- **Lazy**: calling an `async fn` does NOT execute its body; it returns a value implementing
  `std::future::Future`. `.await` starts it. Proof from the guide:
```rust
let op = say_world();
println!("hello");   // prints first
op.await;            // now `say_world` runs
```
- **`#[tokio::main]` desugars**:
```rust
fn main() {
    let mut rt = tokio::runtime::Runtime::new().unwrap();
    rt.block_on(async { println!("hello"); })
}
```
  Async functions must be executed by a runtime (scheduler + evented I/O + timers); the
  runtime does not start on its own.
- **Compile-time green threading**: `async fn` bodies are transformed at COMPILE time into a
  state machine; `.await` yields control back to the thread.
- **Cargo features**: `full` turns on everything (TCP, UDP, Unix sockets, timers, sync
  utilities, multiple schedulers). Applications can use `full`; libraries should opt into
  only the features they use to keep compile time and footprint down.

## Tokio's role and advantages (guide overview)
- Three high-level components: a multi-threaded runtime, an asynchronous version of the
  standard library, and a large ecosystem of libraries.
- Async Rust code does not run by itself - a runtime must execute it. Tokio is the most
  widely used runtime (more than all others combined).
- Tokio mirrors `std` naming wherever it makes sense, so std code ports easily.
- Claims: fast (zero-cost abstractions, hand-written code shouldn't beat it), reliable
  (Rust eliminates the memory-unsafety class ~70% of high-severity security bugs), easy,
  flexible (multi-threaded work-stealing down to lightweight single-threaded, with knobs).

## When NOT to use Tokio
- **CPU-bound parallelism** -> `rayon`. Tokio targets IO-bound work where each task mostly
  waits. Mixing both is fine (see ryhl.io/blog/async-what-is-blocking).
- **Reading lots of files**: OSes generally have no async file API, so Tokio gains nothing
  over an ordinary threadpool.
- **A single web request**: use the blocking version of the client library (e.g. blocking
  `reqwest`). Tokio still works but adds no advantage. If the library is async-only, see
  `references/bridging-and-shutdown.md`.

## Help
- Discord: https://discord.gg/tokio
- GitHub discussions: https://github.com/tokio-rs/tokio/discussions
- Guide: https://tokio.rs/tokio/tutorial - API docs: https://docs.rs/tokio
