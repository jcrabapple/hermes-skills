# I/O and framing
Source: guide chapters `tokio.rs/tokio/tutorial/io` ("I/O") and `.../framing` ("Framing").

## Traits and extension methods
- `AsyncRead` / `AsyncWrite` are the byte-stream traits (`tokio::io`). They are implemented
  by `TcpStream`, `File`, `Stdout`, and also by byte arrays (`Vec<u8>`, `&[u8]`), so slices
  can stand in for readers/writers.
- You almost never call `poll_*` directly; use the `AsyncReadExt` / `AsyncWriteExt` helpers,
  all `async fn`:
  - `read(&mut buf) -> usize` - reads up to N bytes; **`Ok(0)` == stream closed**. Further
    reads return `Ok(0)` immediately.
  - `read_to_end(&mut Vec) -> usize` - until EOF.
  - `write(&[u8]) -> usize` - may write a PREFIX; do not assume all bytes went out.
  - `write_all(&[u8])` - writes the entire slice.
  - `write_u8(u8)`, `write_decimal(u64)` (from `AsyncWriteExt`) - single-purpose encoders.
- `tokio::io` utilities: `io::copy(&mut reader, &mut writer)` (async full copy),
  `io::split(reader_writer)`, `stdin()` / `stdout()` / `stderr()`.

## Echo server, copy strategy
```rust
let listener = TcpListener::bind("127.0.0.1:6142").await?;
loop {
    let (mut socket, _) = listener.accept().await?;
    tokio::spawn(async move {
        let (mut rd, mut wr) = socket.split();
        if io::copy(&mut rd, &mut wr).await.is_err() { eprintln!("failed to copy"); }
    });
}
```
- `io::copy(&mut socket, &mut socket)` does NOT compile: both args need `&mut` of the same
  value. You must split first.

## Splitting - three options, different costs
| Helper | Cost | Handle constraint |
|---|---|---|
| `io::split(T)` | `Arc` + `Mutex` internally | works for ANY `AsyncRead + AsyncWrite`, handles independent |
| `TcpStream::split(&stream)` | zero-cost (borrowed handles) | both handles must stay on the SAME task |
| `TcpStream::into_split()` | one `Arc` | handles can move across tasks |
- `io::split` supports concurrent read/write from separate tasks; the generic version pays
  lock overhead, which the `TcpStream`-specific splits avoid.
- IMPORTANT: `io::split` does not close the connection on drop. Call `wr.shutdown().await`
  explicitly to signal EOF to the peer.

## Echo server, manual strategy
```rust
tokio::spawn(async move {
    let mut buf = vec![0; 1024];
    loop {
        match socket.read(&mut buf).await {
            Ok(0) => return,                 // remote closed
            Ok(n) => { if socket.write_all(&buf[..n]).await.is_err() { return; } }
            Err(_) => return,
        }
    }
});
```
- **EOF handling is the classic bug**: forgetting `Ok(0) => return` spins at 100% CPU because
  the closed socket keeps returning `Ok(0)` instantly.
- Buffer sizing: all data held across `.await` lives in the task's single allocation (an
  enum-like state machine). A stack array `[u8; 4096]` gets stored INLINE in the task
  structure, making it page-sized + a few bytes. Use a heap buffer (`vec![0; n]`) instead.

## Framing: bytes -> messages
- A `Frame` is a pure data enum (Redis: `Simple/Error/Integer/Bulk/Null/Array`); command
  semantics live at a higher layer. HTTP equivalent: request heads + body chunks.
- The standard `Connection` shape:
```rust
pub struct Connection { stream: BufWriter<TcpStream>, buffer: BytesMut }
// new(): BufWriter::new(stream), BytesMut::with_capacity(4096)
// async fn read_frame(&mut self) -> Result<Option<Frame>>   // None == EOF
// async fn write_frame(&mut self, frame: &Frame) -> io::Result<()>
```
### Buffered reads
- One `read()` can return a whole frame, a partial frame, or several frames, so loop:
  parse-if-possible, else `stream.read_buf(&mut buffer).await`.
- `read_buf` returning `0` = peer closed. Empty buffer => clean EOF (`Ok(None)`); non-empty
  => partial frame at disconnect => `Err("connection reset by peer")`.
### Why `bytes`
- `Bytes` = ref-counted, shallow clone (roughly `Arc<Vec<u8>>`) - cheap payload handoffs.
- `BytesMut` = mutable buffer with an internal cursor; `BufMut` types update the cursor in
  `read_buf`, so no manual cursor bookkeeping.
- Capacity is UNINITIALIZED: no zero-fill cost (unlike `vec![0; 4096]`), and the type prevents
  reading uninitialized memory.
- `Buf` = read-side cursor: `get_u8()` fetches + advances. `Buf::advance(n)` consumes parsed
  bytes. Common parser shape:
```rust
let mut buf = Cursor::new(&self.buffer[..]);
match Frame::check(&mut buf) {
    Ok(_) => { let len = buf.position() as usize; buf.set_position(0);
               let frame = Frame::parse(&mut buf)?; self.buffer.advance(len); ... }
    Err(Incomplete) => Ok(None),   // need more bytes
    Err(e) => Err(e.into()),
}
```
### Buffered writes
- `BufWriter<TcpStream>` implements `AsyncWrite` but stages bytes; flushes when full, with
  bypass optimizations for large writes.
- Encode small fields with `write_u8(b'$')`, `write_all(header)`, then `self.stream.flush().await`
  before returning, otherwise frames sit in the buffer.
- Do NOT issue single-byte writes directly to a `TcpStream`; always go through a buffer.
- Tradeoff: flushing inside `write_frame()` (simple) vs a separate `Connection::flush()` that
  batches many small frames into one syscall (more efficient, more API surface).
- Don't copy a large `Bytes` payload into an intermediate buffer - pass it to `write_all`.

## Pitfalls
- Assuming `write()` wrote everything - it returns a prefix length.
- Forgetting `flush()` after `BufWriter` writes: silent data stall.
- Reading EOF but staying in the loop: 100% CPU spin.
- Parsing before checking `Incomplete`: partial frames must be buffered, not errors.
- Using `Vec<u8>` + manual cursor when `BytesMut`/`BufMut` already track position.
