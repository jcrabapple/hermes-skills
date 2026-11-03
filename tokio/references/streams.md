# Streams
Source: guide chapter `tokio.rs/tokio/tutorial/streams` ("Streams").

## Where streams live
- A `Stream` is an asynchronous series of values: the async equivalent of `std::iter::Iterator`.
- Tokio's stream utilities are in the separate `tokio-stream` crate (`tokio-stream = "0.1"`),
  NOT in `tokio`. The guide says they move back into `tokio` once `Stream` is stable in `std`.
- The `tokio::stream` module is mostly deprecated/moved: mpsc receive halves, adapter
  helpers etc. are reached through `tokio_stream`.

## Iteration
- Rust has no async `for` yet: use `while let` + `StreamExt::next()`:
```rust
use tokio_stream::StreamExt;
let mut stream = tokio_stream::iter(&[1, 2, 3]);
while let Some(v) = stream.next().await {
    println!("GOT = {:?}", v);
}
```
- `next()` returns `Option<T>`; `None` = end of stream.

## Pinning requirement
- `next()` requires the stream to be pinned. Owned streams from adapters need `tokio::pin!`:
```rust
let messages = subscriber.into_stream();
 tokio::pin!(messages);
while let Some(msg) = messages.next().await { ... }
```
- Miss it and you get a long `E0277 ... the trait 'Unpin' is not implemented` chain. The
  guide's advice: when you see that, pin the value.
- Pinning in one line: a pinned value can no longer be moved in memory, so pointers into it
  stay valid - the mechanism that lets async borrow across `.await`.

## Adapters (`tokio_stream::StreamExt`)
- `map`, `take(n)`, `filter(pred)`, `filter_map` (and the rest on `StreamExt`).
- `take(3)` stops the program after 3 messages - the fix for a subscriber that otherwise
  runs forever (a subscription lives as long as the server does).
- Adapter ORDER MATTERS: `filter().take(3)` != `take(3).filter()`.
- Example chain from the guide:
```rust
let messages = subscriber.into_stream()
    .filter(|msg| matches!(msg, Ok(m) if m.content.len() == 1))
    .map(|msg| msg.unwrap().content)
    .take(3);
```
- Race note: messages published before the subscription is active are lost.

## Implementing `Stream`
```rust
pub trait Stream {
    type Item;
    fn poll_next(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<Self::Item>>;
    fn size_hint(&self) -> (usize, Option<usize>) { (0, None) }
}
```
- Same contract as `Future::poll` but callable repeatedly: `Poll::Pending` registers the
  waker, wake when the next item is ready, `Ready(None)` ends the stream.
- Typically implemented by composing futures/streams (the guide wraps its `Delay` future
  into an `Interval` stream that yields `()` three times at 10 ms steps).

## Building streams without boilerplate
- No async-generator syntax in Rust yet; the guide points at the `async-stream` crate's
  `stream!` macro:
```rust
let s = stream! {
    let mut when = Instant::now();
    for _ in 0..3 { Delay { when }.await; yield (); when += Duration::from_millis(10); }
};
```

## Pitfalls
- Forgetting `tokio::pin!` before `.next()` -> `Unpin` error.
- Iterating a subscription forever: bound it (`take`) or select a shutdown signal.
- Assuming `tokio::stream` has the adapters: they're in `tokio-stream`.
- Expecting `Stream` items to arrive in order across tasks: ordering is only guaranteed
  within one stream.
