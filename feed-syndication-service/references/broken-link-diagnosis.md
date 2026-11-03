# Diagnosing "Broken Links in Posted Items" Reports

Validated on a real case: Last.fm loved-track echoes posted to Mastodon via FeedEcho
all "502'd" for the user. Root cause: links were byte-identical to Last.fm's own API
URLs; the 502s were Last.fm's web frontend intermittently failing / rate-limiting.
The sequence below is the reliable path to that conclusion.

## Sequence

1. **Pull the actual post** from the destination instance and extract the raw href:
   `GET https://<instance>/api/v1/statuses/<id>` → parse `content` HTML → `href`.
   Dump the codepoints (`[(c, hex(ord(c))) for c in href]`) to rule out hidden /
   zero-width characters — invisible chars render fine but break links.
2. **Trace the link to its source feed** (often a third-party proxy, e.g.
   `lfm.xiffy.nl/jcrabapple/loved` for Last.fm). Parse all items and validate URL
   encoding instead of assuming the format is wrong. Third-party proxies commonly
   emit the provider's canonical-but-odd format: `+` for spaces in URL paths is
   Last.fm's canonical form, NOT a bug; `%20` is the variant Last.fm rejects.
3. **Compare posted URLs byte-for-byte against the upstream provider's own API
   output** (e.g. Last.fm `user.getlovedtracks` returns official `url` fields).
   Byte-identical links = the service is fine; the failure is downstream.
4. **Establish egress parity**: check the public IP from both the terminal and the
   browser tool (`api.ipify.org`, and `fetch('https://api.ipify.org')` via
   browser_console). If both are the user's home IP, your tests represent their
   vantage; if they're on cellular, they hit a different IP entirely and your 200s
   do not disprove their 502s.
5. **Multi-geo status check** to separate "site down" from "site flaky/regional":
   ```
   curl -H "Accept: application/json" "https://check-host.net/check-http?host=<full-url>&max_nodes=6"
   # grab request_id, wait ~8s, then:
   curl -H "Accept: application/json" "https://check-host.net/check-result/<request_id>"
   ```
   200s across scattered nodes (HU/PL/RS/SG/UK/VN observed) = site is up globally;
   the failure is IP/network-specific.
6. **Rate-limit self-contamination**: probing a rate-limited site repeatedly from
   one IP triggers the throttle (406/502) and makes healthy links look broken.
   Space probes ~8-10s apart, wait out cooldowns, and never conclude from responses
   gathered during your own burst. Last.fm's throttle responses are inconsistent:
   406 "Last.fm - Rate Limited" page, bare `502 Bad Gateway` body, or a 200 page
   containing an error — all three observed for the same valid URL.
7. **Only then discriminate user-side**: WiFi vs cellular. Carrier NAT IPs share
   throttle state with strangers; last-mile DNS/VPN/adblock can also produce 502s.
   Ask the user to retry now and report which network — that single fact usually
   closes the case (transient provider flakiness vs. something systemic).

## Provider-specific notes

- **Last.fm**: API (`ws.audioscrobbler.com`) is far more stable than the web
  frontend (`www.last.fm`), which intermittently 502s and rate-limits per-IP with
  no WAF. Documented sustained 502 incidents (e.g. March 2026). Canonical track
  URL: `https://www.last.fm/music/<Artist>/_/<Track>` with `+` for spaces.
  Apostrophes / unicode quotes percent-encoded normally (`%27`, `%E2%80%99`).
