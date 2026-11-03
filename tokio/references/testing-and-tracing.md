# Testing async code and tracing
Sources: guide topics `tokio.rs/tokio/topics/testing` ("Unit Testing"), `.../tracing`, `.../tracing-next-steps`.

## Testing: paused time
- `tokio::time::pause()` freezes the clock: time-based futures resolve as soon as nothing
  else can make progress, so a 500 ms `sleep` completes instantly (`start.elapsed() == 0ms`).
- Whole-test fast-forward:
```rust
#[tokio::test(start_paused = true)]
async fn paused_time() { /* sleeps and intervals run at zero wall cost */ }
```
- `start_paused` requires the `test-util` feature (and `#[tokio::test]` needs `rt` + `macros`).
- Temporal order is preserved: an interval of 300 ms inside a 1 s `timeout` ticks exactly
  4 times even with paused time.
- Use this for anything time-shaped: backoff, retries, heartbeats, `interval` loops.

## Testing: mocking I/O
- Design handlers around the traits, not `TcpStream`:
```rust
async fn handle_connection<Reader, Writer>(reader: Reader, mut writer: Writer) -> io::Result<()>
where Reader: AsyncRead + Unpin, Writer: AsyncWrite + Unpin { ... }
```
- Feed them with `tokio_test::io::Builder`:
```rust
#[tokio::test]
async fn client_handler_replies_politely() {
    let reader = tokio_test::io::Builder::new()
        .read(b"Hi there\r\n").read(b"How are you doing?\r\n").build();
    let writer = tokio_test::io::Builder::new()
        .write(b"Thanks for your message.\r\n").write(b"Thanks for your message.\r\n").build();
    let _ = handle_connection(reader, writer).await;
}
```
- This works because the server's split `TcpStream` halves and the mock both implement the
  same `AsyncRead`/`AsyncWrite` traits. Dev-dependency: `tokio-test`.

## Why `tracing` instead of `println!`
- Tasks are multiplexed on one thread, so plain log lines from different tasks interleave
  and lose causality. `tracing` adds **Spans** (start + end, nestable, entered/exited with
  the flow) and **Events** (a point in time), both structured with typed fields.
- Uses: OpenTelemetry distributed traces, Tokio Console, stdout/file/journald logging,
  profiling where time goes.

## Tracing setup
```toml
[dependencies]
tracing = "0.1"
tracing-subscriber = "0.3"
```
```rust
let subscriber = tracing_subscriber::FmtSubscriber::new();
tracing::subscriber::set_global_default(subscriber)?;   // earliest line of main
// config example:
let subscriber = tracing_subscriber::fmt()
    .compact().with_file(true).with_line_number(true)
    .with_thread_ids(true).with_target(false).finish();
```
- Libraries emit; only executables register a subscriber. `Layer`s compose multiple
  behaviors (fmt + filter + OTel) into one `Subscriber`.

### Emitting
```rust
#[tracing::instrument]   // default: level info, name = fn, fields = args
fn trace_me(a: u32, b: u32) -> u32 { a + b }

#[instrument(name = "Handler::run", skip(self),
             fields(peer_addr = %self.connection.peer_addr().unwrap()))]
async fn run(&mut self) -> Result<()> { ... }

tracing::warn! { %cause, "failed to parse command from frame" };  // structured key=value
```
- Levels: `error!`, `warn!`, `info!`, `debug!`, `trace!` (+ matching `*_span!` macros).
- `%field` = `Display` formatting; `skip(self)` excludes a field from the span.

## Tokio Console (real-time runtime view)
- `tokio-console` shows live tasks and runtime resources (semaphores, mutexes) - handy for
  spotting deadlocks and stalled tasks.
- Requires the `tracing` feature (NOT included in `full`) plus `console-subscriber`:
```toml
tokio = { version = "1", features = ["full", "tracing"] }
console-subscriber = "0.1.5"
```
- Swap `tracing_subscriber::fmt::try_init()?` for `console_subscriber::init();` in main.
- Build with the unstable cfg: `RUSTFLAGS="--cfg tokio_unstable" cargo run --bin mini-redis-server`.
  `tokio_unstable` exposes APIs without a stability guarantee.
- Install/run: `cargo install --locked tokio-console` then `tokio-console`
  (`r` switches Tasks -> Resources view).

## OpenTelemetry export (guide's worked example: Jaeger)
```toml
opentelemetry = "0.17.0"
tracing-opentelemetry = "0.17.2"
opentelemetry-jaeger = "0.16.0"
```
```rust
use opentelemetry::global;
use tracing_subscriber::{fmt, layer::SubscriberExt, util::SubscriberInitExt};

global::set_text_map_propagator(opentelemetry_jaeger::Propagator::new());
let tracer = opentelemetry_jaeger::new_pipeline()
    .with_service_name("mini-redis").install_simple()?;
tracing_subscriber::registry()
    .with(tracing_opentelemetry::layer().with_tracer(tracer))
    .with(fmt::Layer::default())
    .try_init()?;
```
- Local Jaeger UI: `docker run -d -p6831:6831/udp -p6832:6832/udp -p16686:16686 -p14268:14268 jaegertracing/all-in-one:latest`
  -> UI at http://localhost:16686.
- Vendor exporters are separate crates (`opentelemetry-otlp` for the OTel Collector); see
  the `open-telemetry/opentelemetry-rust` examples. mini-redis ships an AWS X-Ray example.

## Pitfalls
- `#[tokio::test(start_paused = true)]` without the `test-util` feature -> compile error.
- Testing handlers that take `TcpStream` concretely: you cannot inject a mock; abstract over
  `AsyncRead + AsyncWrite` from the start.
- Registering the subscriber after work has already started: early spans are lost.
- Expecting `full` to enable `tracing`: it does not.
