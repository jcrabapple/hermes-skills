# Feature flags, module map, runtime choices
Source: `docs.rs/tokio/latest/tokio` ("A Tour of Tokio", "Feature flags", "Supported platforms").

## Feature flags
By default Tokio enables NOTHING. `full` = everything below EXCEPT `test-util` and unstable.
| Feature | What it enables |
|---|---|
| `full` | all listed features except `test-util` / unstable |
| `rt` | `tokio::spawn`, current-thread scheduler, `tokio::task` |
| `rt-multi-thread` | the multi-threaded work-stealing scheduler |
| `macros` | `#[tokio::main]`, `#[tokio::test]` |
| `io-util` | the `AsyncReadExt`/`AsyncWriteExt`-style IO combinators |
| `io-std` | `Stdout`, `Stdin`, `Stderr` |
| `net` | `TcpStream`, `UdpSocket`, `UnixStream`, `AsyncFd` (Unix), `PollAio` (FreeBSD) |
| `time` | `tokio::time` + the built-in timer in the schedulers |
| `sync` | all `tokio::sync` types |
| `fs` | `tokio::fs` |
| `signal` | `tokio::signal` |
| `process` | `tokio::process` |
| `test-util` | test infrastructure: paused time, `start_paused`, mocks |
| `parking_lot` | use parking_lot primitives internally (also needed for some `const` constructors; may raise MSRV) |
- `AsyncRead` / `AsyncWrite` traits need NO feature and are always available.
- Apps: `full` is the recommended default. Libraries: enable the minimum (guide example:
  `tokio = { version = "1", features = ["rt", "net"] }` for `tokio::spawn` + `TcpStream`).
- Every item on docs.rs lists its required feature above it - check there when unsure.

## Unstable features (`--cfg tokio_unstable`)
- `tracing` (tracing events), `io-uring` (Linux), `taskdump` (Linux). Also unlocks unstable APIs.
- The cfg cannot be set via a Cargo feature; pass it to rustc:
```toml
# in .cargo/config.toml (NOT Cargo.toml)
[build]
rustflags = ["--cfg", "tokio_unstable"]
```
```bash
RUSTFLAGS="--cfg tokio_unstable" cargo build        # *nix shells
$Env:RUSTFLAGS="--cfg tokio_unstable" cargo build   # Windows PowerShell
```

## Module map
| Module | Feature | Contents |
|---|---|---|
| `tokio::task` | `rt` | `spawn`, `JoinHandle`, `spawn_blocking`, `yield_now`, `block_in_place` |
| `tokio::runtime` | `rt` | `Runtime`, `Builder`, `block_on`, schedulers, `Handle` |
| `tokio::sync` | `sync` | `oneshot`, `mpsc`, `watch`, `broadcast`, `Mutex`, `RwLock`, `Barrier`, `Semaphore`, `Notify`, `CancellationToken` (in tokio-util) |
| `tokio::time` | `time` | `sleep`, `timeout`, `interval`, `pause`/`advance` (test-util) |
| `tokio::io` | `io-util` | `AsyncRead`/`AsyncWrite`/`AsyncBufRead`, `Ext` traits, `BufReader`/`BufWriter`, `copy`, `split` |
| `tokio::net` | `net` | TCP, UDP, Unix sockets |
| `tokio::fs` | `fs` | async filesystem (runs blocking file IO on threads) |
| `tokio::signal` | `signal` | `ctrl_c`, unix/windows signals |
| `tokio::process` | `process` | child process spawn/management |
| `tokio::stream` | - | DEPRECATED: utilities moved to `tokio-stream` |
| macros | `macros` | `join!`, `try_join!`, `select!`, `pin!`, `task_local!`, `#[main]`, `#[test]` |
- `tokio::spawn` is re-exported at crate root (`pub use task::spawn`, gated on `rt`).
- `join!` waits for ALL branches; `select!` returns on the FIRST and cancels the rest;
  `try_join!` completes when all are `Ok` or stops at the first `Err`.

## Choosing a runtime/scheduler
- **Multi-threaded (default, `rt-multi-thread`)**: worker threads = one per CPU core by
  default; override with `TOKIO_WORKER_THREADS`. Work-stealing. Use when tasks must make
  progress while the caller is doing something else.
- **Current-thread (`rt`)**: no background threads; only runs while `block_on` is active.
  Use behind a synchronous API bridge, or when you control all progress.
- Tunables on `tokio::runtime::Builder`: `worker_threads`, `max_blocking_threads`,
  `thread_keep_alive`, `enable_all()` (IO + timer drivers), `enable_io()`, `enable_time()`.

## Two kinds of threads: core vs blocking
- Core threads run async code; swapping happens only at `.await`.
- Blocking threads spawn on demand for work that cannot yield; they idle out after
  `thread_keep_alive` and the cap on their count is very high (configurable on `Builder`).
- API: `tokio::task::spawn_blocking(|| { ... })`, awaited like any task (panic propagates
  through the `JoinHandle`).
- CPU-bound work: use a dedicated pool (`rayon`), or an extra Tokio runtime that runs ONLY
  CPU-bound tasks (mixed IO on it behaves poorly). Send results back via a `oneshot` channel.
- There is no async file API: `tokio::fs` is blocking underneath.

## Supported platforms
Guaranteed: Linux, Windows, Android (API 21+), macOS, iOS, FreeBSD. Beyond that, anything
`mio` supports (may change); Wine counts as a distinct platform from Windows.
- WASM: without `tokio_unstable` only `sync`, `macros`, `io-util`, `rt`, `time` compile;
  enabling `full` FAILS. `time` needs a wasm target with timers; an idle runtime panics
  rather than block on platforms without time.
- Unstable WASM: `tokio::net` on wasm32-wasi works with `tokio_unstable`, but sockets must be
  created via `FromRawFd` (WASI cannot create sockets).

## Pitfalls
- Missing feature flag is the top compile error: `#[tokio::main]` needs `rt` + `macros`;
  `tokio::time` needs `time`; `Mutex`/channels need `sync`.
- `full` does NOT include `test-util` nor `tracing` (tracing is unstable and needs the cfg).
- Setting `rustflags` in `Cargo.toml`: it belongs in `.cargo/config.toml`.
- Building for WASM with `full` -> guaranteed compile failure.
