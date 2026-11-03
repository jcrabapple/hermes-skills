---
name: web-nfc-barcode-phone-apps
description: Use when a phone web app reads NFC tags or barcodes.
version: 1.0.0
author: Jason Crabtree
license: MIT
metadata:
  hermes:
    tags: [nfc, barcode, web-api, mobile, chrome-android]
    related_skills: [expose-local-service, mobile-web-layout]
---

# Phone web apps: NFC tags and barcode scanning

Browser APIs that turn a phone into a tag reader or barcode scanner. Both are
Chrome-on-Android only and both hard-require a secure context.

## When to Use

- Building a web app that reads NFC tag UIDs from a phone (`NDEFReader`)
- Scanning product barcodes with the phone camera (`BarcodeDetector`)
- Writing NDEF URLs to tags so a tap opens a page
- Debugging why either API is `undefined` on a phone but fine on desktop

## The secure-context trap (decide this first)

`NDEFReader` and `BarcodeDetector` are **undefined** outside a secure context.
A LAN IP (`http://192.168.1.x:8000`) is NOT a secure context. Only `https://`
or `http://localhost` qualify, and localhost doesn't help when the client is a
phone.

So the hosting decision is forced before any feature work: you need real HTTPS
on a real hostname. A Cloudflare Tunnel to a localhost port is the cheap path
(see `expose-local-service`).

Feature-detect and degrade to manual entry rather than failing silently:

```js
if (!('NDEFReader' in window)) { /* show a text input for the UID */ }
if (!('BarcodeDetector' in window)) { /* show a text input for the digits */ }
```

## Exposing a personal app publicly means adding auth

Once it's on the internet, anything that writes needs a gate. For a tag-tap
flow, Basic auth ruins the whole point (a tap must stay one tap). Working
pattern:

- First visit carries `?k=<token>`; middleware trades it for a long-lived
  `httponly` cookie.
- The NFC tag stores the **clean** URL with no token, so the secret is never
  printed on a physical object and a stolen item gets a stranger a 401.
- Keep `/healthz` public for monitoring.
- No token configured = no gate, so localhost runs stay simple.

Use `secrets.compare_digest`, not `==`.

## Web NFC

```js
const reader = new NDEFReader();
await reader.scan();                 // must be in a user gesture
reader.onreading = e => use(e.serialNumber);   // the tag UID
reader.onreadingerror = () => { /* unreadable tag */ };

// Writing is a SEPARATE call that waits for the next tag presented.
await new NDEFReader().write({records: [{recordType: 'url', data: url}]});
```

`scan()` and `write()` both need a user gesture. Tell the user to hold the tag
to the **back** of the phone; the antenna is usually near the top rear.

### Normalise UIDs before they touch the database

The same physical tag reports differently per reader:

| Reader | Format |
|---|---|
| Web NFC | `04:a1:b2:c3:d4:e5:f6` |
| ESPHome pn532 | `04-A1-B2-C3-D4-E5-F6` |
| NFC Tools / dumps | `04 A1 B2 C3 D4 E5 F6` |
| libnfc | `0x04 0xa1 ...` |

Store bare uppercase hex. Without this, enrolling by phone and reading by pad
creates two rows for one tag.

Two traps:
- Strip `0x` prefixes **before** dropping non-hex chars, or `0x04` silently
  becomes `004`.
- Validate length: NFC UIDs are 4, 7 or 10 bytes. Anything else is a misread.

## BarcodeDetector

```js
const formats = await BarcodeDetector.getSupportedFormats();
const want = ['ean_13','upc_a','ean_8','upc_e'].filter(f => formats.includes(f));
const detector = new BarcodeDetector({formats: want});

const stream = await navigator.mediaDevices.getUserMedia({
  video: {facingMode: {ideal: 'environment'}},   // rear camera
});
video.srcObject = stream;
await video.play();

// Poll with requestAnimationFrame; detect() throws on the odd frame, so
// swallow errors and try the next one.
const codes = await detector.detect(video);
if (codes.length) { stopCamera(); use(codes[0].rawValue); }
```

Always stop tracks (`stream.getTracks().forEach(t => t.stop())`) or the camera
LED stays on. `navigator.vibrate(60)` on a hit is worth the one line.

Only show the `<video>` while scanning; a dead black box looks broken.

## Product lookups: a barcode is not a variant

A UPC/EAN identifies a **product**, never a specific edition. Reissues,
represses and colour variants routinely share one barcode.

**Never auto-add from a barcode.** Return ranked candidates and let the human
pick. The distinguishing detail often isn't in search results at all: on
Discogs, three Thrice *Beggars* pressings look identical in `/database/search`
and only the release endpoint reveals `Green/Blue/Yellow Striped` vs
`Blue/Yellow/Red Striped`. Enrich candidates with one detail fetch each.

Also:
- Try barcode variants (leading-zero-padded and bare) before giving up.
  Check `startswith('0')` BEFORE checking length: a zero-padded UPC-A is 12
  digits, so a length-first branch wrongly prepends a second zero.
- Warn on duplicates already in the local DB, but let the user proceed:
  owning two variants of one barcode is legitimate.

## Phone-first UI

This gets used one-handed while holding something. Minimum:

```css
button { min-height: 44px; }
input  { min-height: 44px; }
body   { padding-bottom: max(1.25rem, env(safe-area-inset-bottom)); }
```

Plus `<meta name=viewport content="...viewport-fit=cover">` and
`-webkit-text-size-adjust: 100%`.

## Testing without the hardware

Every endpoint should accept a UID as a plain string, so the whole flow is
curl-testable before any tag or reader exists:

```bash
curl -s "$HOST/t/04:a1:b2:c3"     # colon form
curl -s "$HOST/t/04-A1-B2-C3"     # dash form -> must hit the same record
```
