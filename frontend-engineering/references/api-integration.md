# API Integration

## API Client Design

| Layer | Responsibility |
|-------|---------------|
| Client instance | Base URL, default headers, timeout, interceptors |
| Request interceptor | Auth token injection, request logging, request ID |
| Response interceptor | Token refresh on 401, error normalization, response logging |
| Service module | Typed API methods per domain, request/response transformation |
| Hook layer | Data fetching hooks with loading/error/empty states |

## Auth Token Flow

```
Login → Store token → Attach to requests → Detect expiry → Refresh → Retry
                                               ↓
                                         Re-login on refresh failure
```

| Storage location | Pros | Cons |
|-----------------|------|------|
| HTTP-only cookie | Secure against XSS | CSRF vulnerability, harder for SPA to read |
| Memory (variable) | Most secure, not persisted | Lost on page refresh |
| localStorage | Survives refresh, simple | Accessible by any JS on the page |
| Session storage | Survives refresh in same tab | Cleared on tab close |

## Real-Time Updates

| Protocol | When to use | Connection management |
|----------|-------------|---------------------|
| WebSocket | Bidirectional, low-latency | Reconnect with backoff, heartbeat, fallback to polling |
| SSE (Server-Sent Events) | Server-to-client only, simpler than WebSocket | Automatic reconnection, event ID for resume |
| Short polling | Simple, no server push support | Fixed interval, wasteful when idle |
| Long polling | When WebSocket/SSE unavailable | Persistent connection, complex timeout handling |

### Production SSE pattern (forum/chat-style live feeds)

- One shared `EventSource` at the app layout level, not one per widget. Re-broadcast as a
  framework event (a `window` CustomEvent with a detail payload) so pages subscribe without
  opening their own connection.
- Authorize the stream PER CONNECTION at connect time: compute the readable category/board set
  for the requesting user, then filter every event against that snapshot. Never relay a global
  feed to all subscribers — the relay path is how private-board content leaks.
- Heartbeat every ~25s (SSE `: beat` comment frames) so proxies don't idle-kill. Emit shared
  aggregates (online count) on a timer only while connections exist; stop the timer at zero.
- Cap concurrent connections and return 503 past the cap, so the endpoint can't exhaust the
  server via fan-out.
- Client: exponential reconnect backoff (1s → 30s cap) on `onerror`; pause the connection when
  `document.hidden` and reopen on visibility change so background tabs don't hold sockets.
- Broadcast IDs and counts, not full rendered content, unless the subscriber is known-readable —
  every extra field in a broadcast event is a potential leak vector.
