#!/usr/bin/env python3
"""Feed -> static page generator with reader-mode popups.

Copy to ~/projects/<site>/build.py, edit FEEDS, run it, publish the site/ dir:
    python3 build.py
    /var~.hermes/skills/here-now/scripts/publish.sh site --slug <slug> --client hermes

Verified structure: fetch feeds -> extract full article text per item in parallel ->
render ONE self-contained index.html (inline JSON + <dialog> reader) -> publish.

Themes: paper (default) / dark / e-ink, cycled from a button in the masthead area, persisted in
localStorage and applied by the inline head script before first paint. See
references/themes.md for the palette contract and the checks to run after editing a theme.
"""
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

FEEDS = [
    ("World & Canada", "https://bbc-feeds.danq.dev/us_and_canada-no-sports.xml"),
    ("Technology", "https://bbc-feeds.danq.dev/technology-no-sports.xml"),
]
OUT = Path(__file__).parent / "site"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
MAX_PARAS = 40


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def strip_html(s):
    if not s:
        return ""
    out, depth = [], 0
    for ch in s:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(ch)
    return " ".join("".join(out).split())


def parse_feed(url):
    root = ET.fromstring(fetch(url))
    ns = {"media": "http://search.yahoo.com/mrss/"}
    items = []
    for item in root.iter("item"):
        thumb = None
        media = item.find("media:thumbnail", ns)
        if media is not None:
            thumb = media.get("url")
        items.append({
            "title": strip_html(item.findtext("title") or ""),
            "link": (item.findtext("link") or "").strip(),
            "desc": strip_html(item.findtext("description") or ""),
            "pub": item.findtext("pubDate") or "",
            "thumb": thumb,
        })
    return items


class ParaExtractor(HTMLParser):
    """Text of every <p> whose class contains 'Paragraph' (BBC-style body markup)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paras, self._in_p, self._buf = [], False, []

    def handle_starttag(self, tag, attrs):
        if tag == "p" and "Paragraph" in dict(attrs).get("class", ""):
            self._in_p, self._buf = True, []

    def handle_endtag(self, tag):
        if tag == "p" and self._in_p:
            text = " ".join("".join(self._buf).split())
            if text:
                self.paras.append(text)
            self._in_p = False

    def handle_data(self, data):
        if self._in_p:
            self._buf.append(data)


def fetch_fulltext(link):
    """Full article paragraphs, or [] on any failure (caller falls back to summary)."""
    try:
        raw = fetch(link).decode("utf-8", "replace")
    except Exception:
        return []
    m = re.search(r"<main\b.*?</main>", raw, re.S)  # skip nav/promos/footer
    p = ParaExtractor()
    try:
        p.feed(m.group(0) if m else raw)
    except Exception:
        return []
    return p.paras[:MAX_PARAS]


def fmt_date(pub):
    for fmt in ("%a, %d %b %Y %H:%M:%S %Z", "%a, %d %b %Y %H:%M:%S %z"):
        try:
            dt = datetime.strptime(pub, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).strftime("%b %d, %Y %H:%M UTC")
        except ValueError:
            continue
    return ""


def esc(s):
    return html.escape(s or "", quote=True)


HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Feed Page</title>
<script>
/* apply the stored theme BEFORE the stylesheet paints, or the light theme flashes */
try {
  var t = localStorage.getItem('gazette-theme');
  if (t === 'dark' || t === 'eink') document.documentElement.setAttribute('data-theme', t);
} catch (e) {}
</script>
<style>
/* Colours live here and only here. A literal hex in a component rule below is the bug that
   shows up as "dark mode has one light stripe in it". Dark keeps the warm cast on purpose. */
:root {
  --ink: #1a1714; --paper: #f6f1e5; --rule: #1a1714; --faint: #6b6257; --accent: #7a1f1f;
  --colrule: #cfc4ae; --imgborder: #cfc4ae; --img-filter: sepia(0.15) contrast(0.95);
  --backdrop: rgba(20,16,10,.6); --shadow: 0 12px 60px rgba(0,0,0,.45);
}
html[data-theme="dark"] {
  --ink: #e8e0d0; --paper: #191612; --rule: #b8ad99; --faint: #9a9084; --accent: #d98b6a;
  --colrule: #3a342c; --imgborder: #3a342c; --img-filter: contrast(0.92) brightness(0.92);
  --backdrop: rgba(0,0,0,.7); --shadow: 0 12px 60px rgba(0,0,0,.8);
}
html[data-theme="eink"] {
  --ink: #000; --paper: #fff; --rule: #000; --faint: #444; --accent: #000;
  --colrule: #999; --imgborder: #000; --img-filter: grayscale(1) contrast(1.05);
  --backdrop: rgba(255,255,255,.75); --shadow: none;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body { background: var(--paper); color: var(--ink); font: 16px/1.45 Georgia, serif;
  padding: 2rem 1.5rem 4rem; }
.sheet { max-width: 1200px; margin: 0 auto; }
.masthead { text-align: center; border-bottom: 4px double var(--rule); padding-bottom: 1rem; }
.masthead h1 { font-size: clamp(2rem, 7vw, 4rem); }
.stamp { text-align: center; font-size: .75rem; color: var(--faint); margin: .5rem 0 .7rem;
  text-transform: uppercase; letter-spacing: .12em; }
.theme-row { text-align: center; margin: 0 0 1.5rem; }
.theme-toggle { background: none; border: 1px solid var(--rule); color: var(--faint);
  font: inherit; font-size: .7rem; text-transform: uppercase; letter-spacing: .12em;
  padding: .2rem .7rem; cursor: pointer; }
.theme-toggle:hover { color: var(--accent); border-color: var(--accent); }
.columns { columns: 3 280px; column-gap: 2rem; column-rule: 1px solid var(--colrule); }
.article { break-inside: avoid; margin-bottom: 1.75rem; }
.article h2 { font-size: 1.25rem; line-height: 1.2; margin-bottom: .3rem; }
.article.lead h2 { font-size: 1.7rem; }
.article h2 a { color: inherit; text-decoration: none; cursor: pointer; }
.article h2 a:hover { color: var(--accent); }
.dateline { font-size: .72rem; text-transform: uppercase; letter-spacing: .1em;
  color: var(--faint); margin-bottom: .4rem; }
.excerpt { font-size: .92rem; cursor: pointer; }
.art-fig { margin: 0 0 .5rem; }
.art-fig img { width: 100%; height: auto; display: block; border: 1px solid var(--imgborder);
  filter: var(--img-filter); }
dialog.reader { border: none; padding: 0; max-width: 720px; width: calc(100% - 2rem);
  max-height: min(85vh, 900px); background: var(--paper); color: var(--ink);
  box-shadow: var(--shadow); position: relative; }
html[data-theme="eink"] dialog.reader { border: 2px solid var(--ink); }
dialog.reader::backdrop { background: var(--backdrop); }
.reader-inner { display: flex; flex-direction: column; max-height: inherit; }
.reader-head { border-bottom: 4px double var(--rule); padding: 1.1rem 1.4rem .8rem; flex: 0 0 auto; }
.reader-head .kicker { font-size: .7rem; text-transform: uppercase; letter-spacing: .14em;
  color: var(--accent); margin-bottom: .3rem; }
.reader-head h2 { font-size: 1.5rem; line-height: 1.2; }
.reader-close { position: absolute; top: .6rem; right: .8rem; background: none; border: none;
  font-size: 1.6rem; line-height: 1; color: var(--faint); cursor: pointer; }
.reader-body { overflow-y: auto; padding: 1.2rem 1.4rem 1.4rem; }
.reader-body p { margin-bottom: .9rem; font-size: 1.02rem; }
.reader-foot { flex: 0 0 auto; border-top: 1px solid var(--rule); padding: .6rem 1.4rem;
  display: flex; justify-content: space-between; align-items: center; gap: 1rem;
  font-size: .78rem; color: var(--faint); }
.reader-foot a { color: var(--accent); text-decoration: none; text-transform: uppercase;
  letter-spacing: .08em; white-space: nowrap; }
@media (max-width: 640px) {
  body { padding: 1.25rem 1rem 3rem; }
  .columns { columns: 1; }
  dialog.reader { width: 100%; max-width: none; height: 100dvh; max-height: none; }
}
</style>
</head>
<body>
<div class="sheet">
"""

READER = """</div>
<dialog class="reader" id="reader" aria-modal="true">
  <div class="reader-inner">
    <div class="reader-head">
      <button class="reader-close" id="reader-close" aria-label="Close">&times;</button>
      <p class="kicker" id="r-kicker"></p>
      <h2 id="r-title"></h2>
      <p class="dateline" id="r-date"></p>
    </div>
    <div class="reader-body" id="r-body"></div>
    <div class="reader-foot">
      <span id="r-stamp"></span>
      <a id="r-src" href="#" target="_blank" rel="noopener">Read at source &rarr;</a>
    </div>
  </div>
</dialog>
<script>
(function () {
  var DATA = JSON.parse(document.getElementById('articles-json').textContent);
  var dlg = document.getElementById('reader');

  /* theme cycling: paper -> dark -> eink. Paper is the ABSENCE of the attribute (the :root
     defaults), so the default has one code path and stale storage still renders right. */
  var THEMES = ['paper', 'dark', 'eink'];
  var LABELS = { paper: 'Paper', dark: 'Dark', eink: 'E-ink' };
  var toggleBtn = document.getElementById('theme-toggle');
  if (toggleBtn) {
    var currentTheme = function () {
      var t = document.documentElement.getAttribute('data-theme');
      return THEMES.indexOf(t) >= 0 ? t : 'paper';
    };
    var updateThemeLabel = function () {
      toggleBtn.textContent = 'Theme: ' + LABELS[currentTheme()];
    };
    toggleBtn.addEventListener('click', function () {
      var next = THEMES[(THEMES.indexOf(currentTheme()) + 1) % THEMES.length];
      if (next === 'paper') document.documentElement.removeAttribute('data-theme');
      else document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('gazette-theme', next); } catch (e) {}
      updateThemeLabel();
    });
    updateThemeLabel();
  }
  var els = {
    kicker: document.getElementById('r-kicker'),
    title: document.getElementById('r-title'),
    date: document.getElementById('r-date'),
    body: document.getElementById('r-body'),
    src: document.getElementById('r-src'),
    stamp: document.getElementById('r-stamp')
  };
  els.stamp.textContent = 'Archived snapshot';

  function open(idx) {
    var a = DATA[idx];
    if (!a) return;
    els.kicker.textContent = a.p.length ? 'Full story' : 'Summary';
    els.title.textContent = a.t;
    els.date.textContent = a.d;
    els.src.href = a.u;
    els.body.innerHTML = '';
    (a.p.length ? a.p : [a.s]).forEach(function (p) {
      var el = document.createElement('p');
      el.textContent = p;          // scraped text: never innerHTML
      els.body.appendChild(el);
    });
    if (typeof dlg.showModal === 'function') dlg.showModal();
    else dlg.setAttribute('open', '');
    els.body.scrollTop = 0;
  }

  function close() {
    if (typeof dlg.close === 'function' && dlg.open) dlg.close();
    else dlg.removeAttribute('open');
  }

  document.addEventListener('click', function (e) {
    var link = e.target.closest('.art-link');
    if (link) { e.preventDefault(); open(link.getAttribute('data-idx')); return; }
    var exc = e.target.closest('.excerpt');
    if (exc && !e.target.closest('a')) { e.preventDefault(); open(exc.getAttribute('data-idx')); }
  });

  document.getElementById('reader-close').addEventListener('click', close);
  dlg.addEventListener('click', function (e) {
    if (e.target === dlg) close();   // backdrop tap only (inner clicks bubble to dlg)
  });
  // Esc is handled natively by <dialog>
})();
</script>
</body>
</html>
"""


def card(a, lead=False):
    d = fmt_date(a["pub"])
    img = (f'<figure class="art-fig"><img src="{esc(a["thumb"])}" alt="" loading="lazy" '
           f'onerror="this.parentElement.remove()"></figure>') if a.get("thumb") else ""
    cls = "article lead" if lead else "article"
    return f'''<article class="{cls}">
{img}
<h2><a href="{esc(a["link"])}" data-idx="{a["idx"]}" class="art-link">{esc(a["title"])}</a></h2>
<p class="dateline">{esc(d)}</p>
<p class="excerpt" data-idx="{a["idx"]}">{esc(a["desc"])}</p>
</article>'''


def build(sections, generated):
    parts = [HEAD, '<header class="masthead"><h1>Feed Page</h1></header>',
             f'<p class="stamp">Rendered {esc(generated)} UTC</p>',
             '<p class="theme-row"><button class="theme-toggle" id="theme-toggle" '
             'type="button" aria-label="Switch theme">Theme: Paper</button></p>']
    for name, items in sections:
        parts.append(f'<h2>{esc(name)}</h2><div class="columns">')
        parts.extend(card(a, lead=(i == 0)) for i, a in enumerate(items))
        parts.append("</div>")
    data = {str(a["idx"]): {"t": a["title"], "d": fmt_date(a["pub"]),
                            "u": a["link"], "p": a.get("paras") or [], "s": a["desc"]}
            for _, items in sections for a in items}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")  # never raw </script>
    parts.append(f'<script id="articles-json" type="application/json">{blob}</script>')
    parts.append(READER)
    return "".join(parts)


def main():
    sections, jobs, idx = [], [], 0
    for name, url in FEEDS:
        items = parse_feed(url)
        print(f"{name}: {len(items)} items")
        for a in items:
            a["idx"], idx = idx, idx + 1
            jobs.append(a)
        sections.append((name, items))

    with ThreadPoolExecutor(max_workers=8) as ex:
        paras = list(ex.map(lambda a: fetch_fulltext(a["link"]), jobs))
    for a, p in zip(jobs, paras):
        a["paras"] = p
    print(f"full text: {sum(1 for j in jobs if j['paras'])}/{len(jobs)} articles")

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(build(sections, generated), encoding="utf-8")
    print(f"wrote {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
