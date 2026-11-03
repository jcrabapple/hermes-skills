# Releases, MSRV, repo layout, related crates
Source: `github.com/tokio-rs/tokio` README.md at master (raw) + repo tree. Verify against
`tokio/CHANGELOG.md` when a specific fix matters.

## What Tokio claims to be
- "A runtime for writing reliable, asynchronous, and slim applications with Rust":
  Fast (zero-cost abstractions), Reliable (Rust ownership/type system/concurrency model),
  Scalable (minimal footprint, backpressure and cancellation handled naturally).
- Components: multithreaded **work-stealing task scheduler** + **reactor** backed by the OS
  event queue (epoll, kqueue, IOCP) + **async TCP/UDP sockets**.
- License: MIT. Contributing guide: `docs/contributing/README.md`.

## Repo layout (workspace crates)
| Path | Crate |
|---|---|
| `tokio/` | the main runtime crate |
| `tokio-util/` | utilities (e.g. `CancellationToken`, `TaskTracker`, codecs) |
| `tokio-stream/` | `Stream` adapters, `StreamExt` |
| `tokio-macros/` | `#[tokio::main]`, `#[tokio::test]`, `select!`/`join!` macros |
| `tokio-test/` | test helpers (`tokio_test::io::Builder`) |
| `examples/`, `benches/`, `tests-integration/`, `tests-build/`, `stress-test/` | example/bench/integration trees |
- Each crate has its OWN changelog: `tokio/CHANGELOG.md`, `tokio-util/...`, `tokio-stream/...`,
  `tokio-macros/...`, `tokio-test/...`.
- Docs/features reference: https://docs.rs/tokio/#feature-flags

## MSRV policy
- Rolling policy: MSRV is raised only for Rust versions released at least 6 months ago, and
  only in a minor release (never automatic).
- **Current MSRV: Rust 1.85** (applies from tokio 1.54 to now).
- History: 1.48-1.53 -> 1.71; 1.39-1.47 -> 1.70; 1.30-1.38 -> 1.63; 1.27-1.29 -> 1.56;
  1.25 (guide-era tutorial text says 1.45) etc.
- A dependency can transitively raise the effective MSRV; each minor release pins a set of
  dependency versions that work at its MSRV.

## Release cadence and LTS
- No fixed schedule, but typically ONE minor release per month; patch releases as needed.
- Designated LTS minors receive backported bugfix patches for at least a year.
- **Current LTS:** `1.51.x` until March 2027 (MSRV 1.71), `1.53.x` until September 2027
  (MSRV 1.71).
- Pin an LTS minor with a tilde: `tokio = { version = "~1.51", features = [...] }`.
- Previous LTS: 1.8, 1.14, 1.18, 1.20, 1.25, 1.32, 1.36, 1.38, 1.43, 1.47 (each now ended).
- NOTE: GitHub's rendered README and older copies of this skill may show MSRV 1.71 - that
  was true up to 1.53. The raw README at master says 1.85; re-check before quoting.

## Related projects maintained by the Tokio team
- `toasty` - async ORM (SQL and NoSQL).
- `axum` - ergonomic, modular web application framework.
- `hyper` - fast, correct HTTP/1.1 and HTTP/2.
- `tonic` - gRPC over HTTP/2.
- `warp` - composable web server framework.
- `tower` - modular client/server middleware components.
- `tracing` (formerly tokio-trace) - application-level tracing and async diagnostics.
- `mio` - low-level cross-platform OS I/O abstraction that powers Tokio.
- `bytes` - byte buffer utilities.
- `loom` - concurrency testing tool.

## Example versions seen in the source
- README's Cargo example: `tokio = { version = "1.53.3", features = ["full"] }`.
- Tutorial (older): `tokio = { version = "1", features = ["full"] }`, `mini-redis = "0.4"`.
- Tutorial's stated minimum Rust: `1.45.0` - a guide-era number, superseded by the MSRV table.

## Help channels
- Guides: https://tokio.rs/tokio/tutorial - API docs: https://docs.rs/tokio/latest/tokio
- Discord: https://discord.gg/tokio
- Discussions: https://github.com/tokio-rs/tokio/discussions
- Example code: `github.com/tokio-rs/tokio/tree/master/examples`, real-world `mini-redis`
  (github.com/tokio-rs/mini-redis)
