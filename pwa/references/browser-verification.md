# Browser verification of PWA install + offline

Playwright (Python) against a locally running server.

## Script shape

```python
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:<port>"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context()
    p = ctx.new_page()
    p.on("console", lambda m: print("console:", m.text))
    p.on("pageerror", lambda e: print("pageerror:", e))
    p.goto(B + "/")
    p.evaluate("navigator.serviceWorker.ready.then(()=>1)")
    p.reload(); p.wait_for_timeout(1500)  # second load is worker-controlled

    # Cache contents: assert expected precache keys present
    print(p.evaluate("""async () => {
      const reg = await navigator.serviceWorker.getRegistration();
      const out = {scope: reg.scope, controlled: !!navigator.serviceWorker.controller};
      for (const k of await caches.keys())
        out[k] = (await (await caches.open(k)).keys()).map(r => new URL(r.url).pathname + new URL(r.url).search);
      return JSON.stringify(out, null, 1);
    }"""))

    # Installability
    cdp = ctx.new_cdp_session(p)
    print(cdp.send("Page.getInstallabilityErrors"))   # 'in-incognito' is benign
    print(cdp.send("Page.getAppManifest").get("errors"))  # must be []

    # Visit a real page so it enters the runtime cache, then go offline
    ctx.set_offline(True)
    p.goto(B + "/"); p.wait_for_timeout(1500)
    assert p.title()  # shell served from cache
    p.goto(B + "/some/uncached/route")  # should render the /offline fallback
    b.close()
```

## Environment notes

- If `pw.chromium.launch()` reports a missing executable, point `executable_path=` at an already-downloaded browser under `~/.cache/ms-playwright/` (glob for `chrome-linux*/chrome`) instead of downloading a new one.
- Verify the server under test is the app you think it is (`curl` a known route and check the response body) — unrelated local services on the same port produce plausible-looking wrong answers.
- Assert the worker is `controlled` on the SECOND navigation; the first load registers but doesn't control.
