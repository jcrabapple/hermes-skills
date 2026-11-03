---
name: tokio
description: Build async Rust applications on the Tokio runtime.
license: MIT
version: 0.1.0
author: Hermes
metadata:
  tags: rust, async, runtime, networking, futures
  related_skills: egui, backend-engineering
---

# Tokio

Structured notes on Tokio 1.x, distilled from the `tokio-rs/tokio` repo, the official guide at `tokio.rs/tokio/tutorial`, and `docs.rs/tokio`. It covers the runtime's mental model, the guide's task/channel/concurrency recipes, and the feature-flag and release policy. It does NOT replace the API docs: use it to pick the module and pattern, then read the exact signature on docs.rs. Knowledge only, no scripts.

## When to Use
- "nothing runs until I `.await`", "my async server stalls", "this task never fires"
- Choosing between `tokio::spawn`, `tokio::task::spawn_blocking`, and a rayon/thread pool
- Picking a channel (`oneshot` / `mpsc` / `watch` / `broadcast`) or a `select!` shape
- Reading bytes off a socket, framing them into messages, writing an echo-style server
- Graceful shutdown, bridging blocking sync code, testing async code, `tracing` setup
- "which feature flags do I need", "which version do I pin" (MSRV / LTS)

## Prerequisites
- Rust toolchain installed via rustup; the guide assumes basic Rust.
- Applications: `tokio = { version = "1", features = ["full"] }` in `Cargo.toml`.
- Libraries: enable only what you use, e.g. `features = ["rt", "net"]` or `["sync"]`.
- The tutorial is built around `mini-redis` (`cargo install mini-redis`); the recipes here stand alone.
- Load a chapter on demand: `skill_view(name="tokio", file_path="references/<file>.md")`.

## Core mental models
- **async fn is lazy.** Calling an `async fn` only builds a value implementing `std::future::Future`; the body runs when that future is `.await`ed. A runtime must drive it.
- **`#[tokio::main]` is sugar.** It rewrites `async fn main()` into `fn main()` that builds a `tokio::runtime::Runtime` and calls `block_on(...)`.
- **Tasks are green threads on a work-stealing scheduler**, plus a reactor backed by the OS event queue (epoll, kqueue, IOCP). Worker threads default to one per CPU core; `TOKIO_WORKER_THREADS` overrides the count.
- **A task only yields at an `.await`.** Long CPU or blocking work in a task starves every other task on that worker. Escape hatches: `spawn_blocking` for blocking work, `block_in_place` to keep it on a worker thread.
- **Cancellation is dropping.** Dropping a future at an `.await` point stops it, and any `select!` arm not chosen is dropped. Work already started is not undone.
- **Backpressure is a channel property.** Bounded channels with slow consumers naturally slow producers; unbounded ones let memory grow.
- **Green threads are cheap but not free.** Zero-cost abstraction means hand-written equivalent code should not beat it, but per-task state still adds up.

## When NOT to use Tokio (from the guide)
- CPU-bound parallelism -> `rayon`. Mixing both is fine.
- Reading lots of files: OSes have no async file API, so a threadpool does as well.
- A single web request: prefer the blocking client API; otherwise see `references/bridging-and-shutdown.md`.

## Quick Reference
| Need | Reach for |
|---|---|
| run async fn at startup | `#[tokio::main]` or `Runtime::new().block_on(...)` |
| fire a task | `tokio::spawn` (needs `rt`) |
| await many tasks | `join!` / `try_join!` (needs `macros`) |
| blocking work | `tokio::task::spawn_blocking` |
| timers | `tokio::time::{sleep, timeout, interval}` (needs `time`) |
| 1:1 handshake | `tokio::sync::oneshot` |
| task-to-task stream of values | `tokio::sync::mpsc` (bounded = backpressure) |
| latest-value broadcast | `tokio::sync::watch` |
| many consumers, all get it | `tokio::sync::broadcast` |
| shared mutable state | `Arc<Mutex<T>>` (`tokio::sync::`) |
| wait for first branch | `tokio::select!` (needs `macros`) |
| sockets | `tokio::net::{TcpListener, TcpStream, UdpSocket}` (needs `net`) |
| byte buffers | `bytes` crate, `tokio::io::{AsyncReadExt, AsyncWriteExt}` |
| streams | `tokio-stream` crate (`StreamExt`) |
| process / signals | `tokio::process`, `tokio::signal` |
| CPU or file work | `spawn_blocking` / `rayon` |

## How to Run
Facts come from `docs.rs/tokio`, the guide at `tokio.rs/tokio/tutorial`, and the repo `README.md`/`CHANGELOG.md`. Load the matching reference file with `skill_view`, then read live signatures with `web_extract` on `https://docs.rs/tokio/latest/tokio/<module>/`. Confirm version-specific claims against `tokio/CHANGELOG.md` before asserting them.

## Procedure
1. Identify the shape of the problem: IO-bound concurrency, blocking work, shared state, byte framing, or shutdown.
2. Load the matching reference file below (`skill_view` with `file_path`).
3. Copy the pattern's structure; confirm exact API names and feature flags on docs.rs before writing code.
4. Set `Cargo.toml` features explicitly: `full` for apps, minimal set for libraries.
5. Build with `cargo build`, test with `cargo test`.

## Pitfalls
- Missing feature flag = compile error: `#[tokio::main]` needs `rt` + `macros`, `tokio::time` needs `time`. `full` is the quick fix.
- Calling an `async fn` without `.await` does no work and gives no error; the future is just dropped.
- Holding a lock guard across an `.await` can deadlock, especially on the single-threaded `current_thread` runtime.
- `select!` cancels the losers: a future that must run to completion should not be a dropped arm.
- There is no truly async file read; `tokio::fs` runs blocking file IO on a threadpool.
- Most stream utilities live in `tokio-stream`, not the deprecated `tokio::stream` module.

## Verification
```bash
cargo --version && rustc --version
```
Then compile a `#[tokio::main]` hello world in a scratch crate; a clean `cargo build` proves runtime, macros, and features are wired.

## Reference files (load on demand)
| File | Load when |
|---|---|
| `references/getting-started.md` | starting a Tokio app, `async`/`await` semantics |
| `references/tasks-and-spawning.md` | spawning tasks, `JoinSet`, awaiting many tasks |
| `references/shared-state.md` | `Arc<Mutex<_>>`, guards across awaits, deadlocks |
| `references/io-and-framing.md` | sockets, splitting, codecs and frame pipelines |
| `references/channels.md` | choosing a channel, capacity, backpressure |
| `references/select.md` | `select!` syntax, cancellation, randomized polling |
| `references/async-in-depth.md` | futures, executors, wakers, `Poll`/`Pin` contract |
| `references/streams.md` | `Stream`/`StreamExt`, `tokio-stream`, async iteration |
| `references/bridging-and-shutdown.md` | calling sync code from async, graceful shutdown |
| `references/testing-and-tracing.md` | `#[tokio::test]`, `tokio-test`, `tracing` setup |
| `references/features-and-api.md` | feature flags, module map, scheduler choice |
| `references/releases-and-repo.md` | version pinning, MSRV, LTS, repo layout, related crates |
| `references/glossary.md` | term lookups (task, future, reactor, waker, ...) |
