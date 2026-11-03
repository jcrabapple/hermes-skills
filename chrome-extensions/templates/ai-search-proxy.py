#!/usr/bin/env python3
"""
AI Search Proxy — Multi-provider API search server for Chrome default search engine.

Run:  python3 ai-search-proxy.py
Set Chrome default search URL:  http://localhost:3100/search?q=%s
Config:  ~/.ai-search/config.json
"""

import http.server
import json
import urllib.parse
from pathlib import Path

CONFIG_PATH = Path.home() / ".ai-search" / "config.json"
DEFAULT_CONFIG = {
    "provider": "tavily",
    "port": 3100,
    "api_keys": {
        "tavily": {"api_key": "", "endpoint": "https://api.tavily.com"},
        "exa":     {"api_key": "", "endpoint": "https://api.exa.ai"},
        "linkup":  {"api_key": "", "endpoint": "https://api.linkup.so"},
        "valyu":   {"api_key": "", "endpoint": "https://api.valyu.ai"},
    },
}


def load_config():
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text())
        for k, v in DEFAULT_CONFIG.items():
            cfg.setdefault(k, v)
        return cfg
    return json.loads(json.dumps(DEFAULT_CONFIG))


class ConfigError(Exception):
    pass


# --- API Handlers (one per provider) ---

def search_tavily(query, cfg):
    key = cfg["api_keys"]["tavily"]["api_key"]
    if not key:
        raise ConfigError("Tavily API key not configured")
    req = urllib.request.Request(
        "https://api.tavily.com/search",
        data=json.dumps({"query": query, "max_results": 10, "search_depth": "advanced"}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read())
    return [{"title": r.get("title",""), "url": r.get("url",""), "content": r.get("content",""), "score": r.get("score")} for r in body.get("results",[])]


def search_exa(query, cfg):
    key = cfg["api_keys"]["exa"]["api_key"]
    if not key:
        raise ConfigError("Exa API key not configured")
    req = urllib.request.Request(
        "https://api.exa.ai/search",
        data=json.dumps({"query": query, "numResults": 10, "useAutoprompt": True}).encode(),
        headers={"Content-Type": "application/json", "x-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read())
    return [{"title": r.get("title",""), "url": r.get("url",""), "content": r.get("text",""), "score": r.get("score")} for r in body.get("results",[])]


def search_linkup(query, cfg):
    key = cfg["api_keys"]["linkup"]["api_key"]
    if not key:
        raise ConfigError("Linkup API key not configured")
    req = urllib.request.Request(
        "https://api.linkup.so/v1/search",
        data=json.dumps({"query": query, "depth": "standard", "outputType": "searchResults"}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read())
    return [{"title": r.get("name",""), "url": r.get("url",""), "content": r.get("content","")} for r in body.get("results",[])]


PROVIDERS = {"tavily": search_tavily, "exa": search_exa, "linkup": search_linkup}


# --- Search Results Page Template ---
# Uses .format() with {{ }} for CSS blocks to avoid f-string conflicts.

SEARCH_PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Search: {query}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',system-ui,sans-serif;background:#0d1117;color:#e6edf3;min-height:100vh}}
.bar{{background:#161b22;border-bottom:1px solid #30363d;padding:14px 20px;display:flex;align-items:center;gap:10px}}
.bar input{{flex:1;background:#0d1117;border:1px solid #30363d;border-radius:8px;padding:10px 16px;color:#e6edf3;font-size:15px;outline:none}}
.bar input:focus{{border-color:#58a6ff}}
.bar button{{background:#238636;border:none;border-radius:8px;padding:10px 20px;color:#fff;font-size:14px;cursor:pointer;font-weight:600}}
.badge{{background:#1f6feb;color:#fff;padding:4px 10px;border-radius:12px;font-size:11px;font-weight:600;text-transform:uppercase}}
.wrap{{max-width:800px;margin:0 auto;padding:24px 16px}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:16px;margin-bottom:14px}}
.card a{{color:#58a6ff;font-size:16px;text-decoration:none;display:block;margin-bottom:4px}}
.card a:hover{{text-decoration:underline}}
.card .url{{color:#8b949e;font-size:12px;margin-bottom:6px}}
.card .snippet{{color:#c9d1d9;font-size:14px;line-height:1.5}}
</style></head><body>
<div class="bar"><span class="badge">{provider}</span>
<form action="/search" method="get" style="flex:1;display:flex;gap:10px">
<input name="q" value="{query}" placeholder="Search..." /><button type="submit">Search</button></form></div>
<div class="wrap"><div id="results"></div></div>
<script>
const DATA={results_json};
const esc=s=>{const d=document.createElement('div');d.textContent=s;return d.innerHTML};
document.getElementById('results').innerHTML=DATA.results.map(r=>
`<div class="card"><a href="${esc(r.url)}" target="_blank">${esc(r.title)}</a><div class="url">${esc(r.url)}</div><div class="snippet">${esc(r.content||r.snippet||'')}</div></div>`
).join('')||'<p>No results.</p>';
</script></body></html>"""


ERROR_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Search Error</title>
<style>body{{font-family:system-ui;background:#0d1117;color:#e6edf3;display:flex;align-items:center;justify-content:center;min-height:100vh}}
.box{{background:#161b22;border:1px solid #f85149;border-radius:12px;padding:24px;max-width:500px;text-align:center}}
h2{{color:#f85149;margin-bottom:12px}}</style></head>
<body><div class="box"><h2>Search Error</h2><p>{error}</p></div></body></html>"""


# --- HTTP Server ---

class AIServer(http.server.HTTPServer):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.cfg = load_config()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path == "/search":
            q = qs.get("q", [""])[0]
            if not q: self._err("No query"); return
            self._search(q)
        elif parsed.path == "/favicon.ico":
            self.send_response(204); self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html"); self.end_headers()
            port = self.server.cfg.get("port", 3100)
            prov = json.dumps(self.server.cfg.get("provider", "tavily"))
            self.wfile.write(f"<h1>AI Search Proxy</h1><p>Set default search to: <code>http://localhost:{port}/search?q=%s</code></p><p>Provider: {prov}</p>".encode())

    def _search(self, query):
        provider = self.server.cfg.get("provider", "tavily")
        fn = PROVIDERS.get(provider)
        if not fn:
            self._err(f"Unknown provider: {provider}"); return
        try:
            results = fn(query, self.server.cfg)
        except ConfigError as e:
            self._err(str(e)); return
        except Exception as e:
            self._err(f"{provider} API error: {e}"); return

        html = SEARCH_PAGE.format(
            query=urllib.parse.quote(query),
            provider=provider,
            results_json=json.dumps({"results": results}),
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _err(self, msg):
        html = ERROR_PAGE.format(error=urllib.parse.quote(msg, safe=" "))
        self.send_response(500)
        self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(html.encode())

    def log_message(self, fmt, *args):
        print(f"[search] {args[0]}")


if __name__ == "__main__":
    cfg = load_config()
    port = cfg.get("port", 3100)
    srv = AIServer(("", port), Handler)
    print(f"AI Search Proxy on :{port} | URL: http://localhost:{port}/search?q=%s")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down.")
