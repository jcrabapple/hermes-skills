"""Minimal CDP driver for a real (headed) Chrome with remote debugging enabled.

Use when the agent's own browser is headless/automation-flagged and captcha-gated
opt-out forms never clear. Stdlib + `websocket-client`.

Usage: python3 realchrome.py <cmd> [args]
  open URL [WAIT]   navigate the selected tab, print title | url
  js EXPR           evaluate in the page, print the JSON result
  click X Y         real mouse click at viewport coords (brings the tab to front)
  type TEXT         insert text into the focused element (works with masked inputs)
  shot PATH         save a PNG screenshot

Env:
  CDP_URL   DevTools HTTP endpoint (default http://127.0.0.1:9222)
  TAB       substring of the target tab's URL; if no tab matches, a new tab is opened.
            Without TAB the first page tab is used. Give each in-progress form its own TAB
            so later navigation doesn't clobber it.
"""
import base64
import json
import os
import random
import sys
import time
import urllib.request

import websocket

BASE = os.environ.get("CDP_URL", "http://127.0.0.1:9222").rstrip("/")


def _new_tab():
    req = urllib.request.Request(BASE + "/json/new?about:blank", method="PUT")
    return json.load(urllib.request.urlopen(req))


def tab():
    pages = [t for t in json.load(urllib.request.urlopen(BASE + "/json/list")) if t["type"] == "page"]
    want = os.environ.get("TAB")
    if want:
        match = [t for t in pages if want in t["url"]]
        return match[0] if match else _new_tab()
    return pages[0] if pages else _new_tab()


class Page:
    def __init__(self):
        self.ws = websocket.create_connection(tab()["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
        self.i = 0

    def send(self, method, **params):
        self.i += 1
        my = self.i
        self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == my:
                if "error" in m:
                    raise RuntimeError(m["error"])
                return m.get("result", {})

    def js(self, expr):
        r = self.send("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            return {"__exception__": str(r["exceptionDetails"])[:400]}
        return r.get("result", {}).get("value")

    def click(self, x, y):
        x, y = float(x), float(y)
        self.send("Page.bringToFront")
        time.sleep(0.5)
        for k in range(7):
            f = k / 6
            self.send("Input.dispatchMouseEvent", type="mouseMoved", x=x - 40 + 40 * f, y=y - 20 + 20 * f)
            time.sleep(0.03 + random.random() * 0.04)
        self.send("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", clickCount=1)
        time.sleep(0.08)
        self.send("Input.dispatchMouseEvent", type="mouseReleased", x=x, y=y, button="left", clickCount=1)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pg, cmd = Page(), sys.argv[1]
    if cmd == "open":
        pg.send("Page.enable")
        pg.send("Page.navigate", url=sys.argv[2])
        time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 5)
        print(pg.js("document.title + ' | ' + location.href"))
    elif cmd == "js":
        print(json.dumps(pg.js(sys.argv[2]), indent=1))
    elif cmd == "click":
        pg.click(sys.argv[2], sys.argv[3])
        print("clicked")
    elif cmd == "type":
        pg.send("Input.insertText", text=sys.argv[2])
        print("typed")
    elif cmd == "shot":
        data = pg.send("Page.captureScreenshot", format="png")["data"]
        pathlib_path = sys.argv[2]
        with open(pathlib_path, "wb") as f:
            f.write(base64.b64decode(data))
        print(pathlib_path)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
