# Glossary
Source: `tokio.rs/tokio/glossary` (the guide's own definitions).

| Term | Definition (guide's wording, condensed) |
|---|---|
| Asynchronous | Code using Rust's `async`/`await`, letting many tasks run concurrently on a few (or one) threads. |
| Concurrency vs parallelism | Parallel implies concurrent; concurrent does not imply parallel. Alternating between two tasks is concurrency without parallelism. |
| Future | A value storing the current state of an operation, with a `poll` method that advances it until it must wait. Calls to `poll` return quickly. Futures are built by combining others with `.await` in async blocks. |
| Executor / scheduler | Drives futures by calling `poll` repeatedly. No executor in std; Tokio provides the most widely used one. It swaps the running task at `.await` points. Long stretches without `.await` = blocking the thread / not yielding. |
| Runtime | An executor plus the utilities that integrate with it (timing, IO). `std` has none. (Separate sense: "Rust has no runtime" = no GC/JIT.) |
| Task | An operation running on the Tokio runtime, created by `tokio::spawn` or `Runtime::block_on`. `.await` and `join!` do NOT create tasks - those parts are "in the same task". Multiple tasks are needed for parallelism; one task can still do several things concurrently. |
| Spawning | Creating a task with `tokio::spawn` (or a thread with `std::thread::spawn`). |
| Async block | `async { ... }` builds a future that runs the code when executed; it does nothing until spawned or `.await`ed. |
| Async function | A function whose body becomes a future; equivalent to `fn f(..) -> impl Future<Output = ..>` wrapping an `async move` block. Calling it does nothing until the future runs. |
| Yielding | What a future does when it returns from `poll`, letting the executor swap in another future. A future can only yield at an `.await`. |
| Blocking | Two meanings: (1) waiting for something, (2) a future spending a long time without yielding. Tokio docs always mean (2) - say "blocking the thread" to be explicit. |
| Stream | The async version of `Iterator`; iterate with `while let Some(x) = stream.next().await`. Also loosely used for `AsyncRead`/`AsyncWrite`. Tokio's utilities live in `tokio-stream` until `Stream` lands in std. |
| Channel | A message-passing primitive. Tokio: `mpsc` (many->one), `oneshot` (one value), `broadcast` (every receiver sees all), `watch` (newest value only). `async-channel` covers many->many where each message goes to one consumer. `std::sync::mpsc` and `crossbeam::channel` block threads. |
| Backpressure | Designing so a slow receiver pushes back on the sender (e.g. bounded `mpsc`), preventing unbounded memory growth. |
| Actor | A spawned task that manages a resource on behalf of the rest of the app, communicating over channels (see the channels chapter). |

Cross-references: `references/async-in-depth.md` (futures/executor/waker mechanics),
`references/tasks-and-spawning.md`, `references/channels.md`, `references/streams.md`.
