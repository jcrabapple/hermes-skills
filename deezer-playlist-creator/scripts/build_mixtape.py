#!/usr/bin/env python3
"""Build a single-file share page for a Deezer playlist.

Usage: build_mixtape.py <tracks.json> <out_dir> <config.json>

tracks.json: {"id", "title", "description", "tracks": [{title, artist, track_link, cover, album, duration}]}
config.json: {"kicker", "blurb", "accent", "accent_ink", "page_bg", "page_bg_glow", "text", "muted", "line",
              "surface", "font_display", "display_weight", "mosaic_seed", "og_artist_index"}
"""
import json, html, random, re, os, sys

E = html.escape
MOSAIC_TILES = 24  # 6x4 desktop, 4x6 phone: always complete rows


def sz(url, n):
    return re.sub(r"\d+x\d+", f"{n}x{n}", url, count=1)


def dur(s):
    return f"{s // 60}:{s % 60:02d}"


def slug(name):
    s = name.lower().replace("&", "and")
    return "band-" + re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def build(tracks_path, out_dir, cfg_path):
    data = json.load(open(tracks_path))
    cfg = json.load(open(cfg_path))
    tracks = data["tracks"]
    pid = data["id"]
    playlist_url = f"https://www.deezer.com/playlist/{pid}"
    title = data["title"]

    total = sum(t["duration"] for t in tracks)
    hours, mins = total // 3600, (total % 3600) // 60
    bands, seen = [], {}
    for t in tracks:
        if t["artist"] not in seen:
            seen[t["artist"]] = {"artist": t["artist"], "cover": t["cover"], "tracks": []}
            bands.append(seen[t["artist"]])
        seen[t["artist"]]["tracks"].append(t)

    # mosaic: one cover per artist first, then extra album covers, exactly MOSAIC_TILES
    covers = []
    for b in bands:
        if b["cover"] not in covers:
            covers.append(b["cover"])
    for t in tracks:
        if len(covers) >= MOSAIC_TILES:
            break
        if t["cover"] not in covers:
            covers.append(t["cover"])
    random.seed(cfg.get("mosaic_seed", 1))
    mosaic = covers[:MOSAIC_TILES]
    random.shuffle(mosaic)
    if len(mosaic) != MOSAIC_TILES:
        raise SystemExit(f"need {MOSAIC_TILES} distinct covers, have {len(mosaic)}")

    tiles = "\n".join(
        f'<img src="{E(sz(u, 350))}" alt="" width="350" height="350" decoding="async"{"" if i < 6 else " loading=\"lazy\""}>'
        for i, u in enumerate(mosaic))

    sections = []
    for bi, b in enumerate(bands):
        rows = "\n".join(
            f'<li class="trk"><a href="{E(t["track_link"])}" title="Open on Deezer">{E(t["title"])}</a>'
            f'<span class="dur">{dur(t["duration"])}</span></li>'
            for t in b["tracks"])
        lazy = ' loading="lazy"' if bi >= 4 else ""
        sections.append(f'''<section class="band" id="{slug(b["artist"])}">
  <div class="bandart"><img src="{E(sz(b["cover"], 350))}" alt="Album art for {E(b["tracks"][0]["title"])} by {E(b["artist"])}" width="120" height="120" decoding="async"{lazy}></div>
  <div class="bandtracks">
    <h2>{E(b["artist"])}</h2>
    <ol>
{rows}
    </ol>
  </div>
</section>''')
    toc = " · ".join(f'<a href="#{slug(b["artist"])}">{E(b["artist"])}</a>' for b in bands)
    og_cover = sz(bands[cfg.get("og_artist_index", 0) % len(bands)]["cover"], 500)
    artists_n = len(bands)
    names = ", ".join(b["artist"] for b in bands)

    page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="description" content="{E(len(tracks).__str__())} tracks, {artists_n} artists. {E(cfg["blurb_short"])} Full tracklist with artwork, plus the Deezer playlist.">
<meta property="og:title" content="{E(title)} · {len(tracks)}-track mixtape">
<meta property="og:description" content="{E(cfg["blurb_short"])}">
<meta property="og:image" content="{E(og_cover)}">
<meta property="og:type" content="website">
<title>{E(title)}, {len(tracks)}-track mixtape</title>
<style>
  :root {{ color-scheme: dark; --accent: {cfg["accent"]}; --accent-ink: {cfg["accent_ink"]};
    --bg: {cfg["page_bg"]}; --text: {cfg["text"]}; --muted: {cfg["muted"]}; --line: {cfg["line"]}; --surface: {cfg["surface"]}; }}
  * {{ box-sizing: border-box; margin: 0; }}
  html {{ background: var(--bg); }}
  body {{ font-family: {cfg["font_display"]}; background: var(--bg); color: var(--text); line-height: 1.55;
    background-image: radial-gradient(900px 420px at 10% -8%, {cfg["page_bg_glow"]}, transparent 62%); background-repeat: no-repeat; min-height: 100vh; }}
  .wrap {{ max-width: 720px; margin: 0 auto; padding: 0 1.25rem; }}
  header {{ padding: 3.5rem 0 2rem; }}
  .kicker {{ font-family: system-ui, -apple-system, sans-serif; font-size: .8rem; font-weight: 700; letter-spacing: .18em; text-transform: uppercase; color: var(--accent); }}
  h1 {{ font-size: clamp(2.6rem, 1.2rem + 6.5vw, 5rem); font-weight: {cfg["display_weight"]}; line-height: .98; letter-spacing: -.02em; margin: .4rem 0 1rem; color: var(--text); text-wrap: balance; }}
  .blurb {{ max-width: 34em; color: var(--muted); font-size: 1.02rem; }}
  .meta {{ display: flex; flex-wrap: wrap; gap: .75rem 1.5rem; margin: 1.4rem 0 1.8rem; font-family: system-ui, -apple-system, sans-serif; font-weight: 700; font-size: .85rem; letter-spacing: .05em; color: var(--muted); text-transform: uppercase; }}
  .cta {{ display: inline-block; background: var(--accent); color: var(--accent-ink); font-family: system-ui, -apple-system, sans-serif; font-weight: 800; font-size: 1rem; text-decoration: none; padding: .85rem 1.6rem; border-radius: 999px; }}
  .cta:hover {{ filter: brightness(1.08); }}
  .no-stream {{ margin-top: .9rem; font-family: system-ui, -apple-system, sans-serif; font-size: .92rem; color: var(--muted); }}
  .no-stream a {{ color: var(--text); }}
  .toc {{ margin: 2.6rem 0 0; padding: 1.4rem 0 0; border-top: 1px solid var(--line); font-family: system-ui, -apple-system, sans-serif; font-size: .84rem; color: var(--muted); columns: 2; column-gap: 2rem; }}
  .toc a {{ color: var(--text); text-decoration: none; }}
  .toc a:hover {{ color: var(--accent); }}
  .mosaic {{ display: grid; grid-template-columns: repeat(6, 1fr); width: 100%; }}
  .mosaic img {{ width: 100%; height: auto; aspect-ratio: 1/1; display: block; }}
  @media (max-width: 640px) {{ .mosaic {{ grid-template-columns: repeat(4, 1fr); }} }}
  main {{ padding-bottom: 4rem; }}
  .band {{ display: grid; grid-template-columns: 120px 1fr; gap: 1.25rem; padding: 1.6rem 0; border-top: 1px solid var(--line); scroll-margin-top: 1rem; }}
  .bandart img {{ width: 120px; height: 120px; border-radius: 10px; display: block; box-shadow: 0 4px 18px rgba(0,0,0,.45); }}
  .band h2 {{ font-family: system-ui, -apple-system, sans-serif; font-size: 1.35rem; font-weight: 800; letter-spacing: -.01em; margin-bottom: .35rem; }}
  .band ol {{ list-style: none; padding: 0; }}
  .trk {{ display: flex; justify-content: space-between; gap: 1rem; padding: .32rem 0; }}
  .trk a {{ color: var(--text); text-decoration: none; font-weight: 500; }}
  .trk a:hover {{ color: var(--accent); text-decoration: underline; }}
  .dur {{ font-family: system-ui, -apple-system, sans-serif; color: var(--muted); font-variant-numeric: tabular-nums; font-size: .9rem; flex-shrink: 0; }}
  footer {{ border-top: 1px solid var(--line); padding: 2rem 0 3.5rem; color: var(--muted); font-family: system-ui, -apple-system, sans-serif; font-size: .85rem; }}
  footer a {{ color: var(--text); }}
  @media (max-width: 560px) {{ .band {{ grid-template-columns: 84px 1fr; gap: 1rem; }} .bandart img {{ width: 84px; height: 84px; }} .toc {{ columns: 1; }} }}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <p class="kicker">{E(cfg["kicker"])}</p>
    <h1>{cfg["h1_html"]}</h1>
    <p class="blurb">{E(cfg["blurb"])}</p>
    <div class="meta"><span>{len(tracks)} tracks</span><span>{artists_n} artists</span><span>{hours} hr {mins} min</span></div>
    <a class="cta" href="{E(playlist_url)}">Open the playlist on Deezer</a>
    <p class="no-stream">No streaming service at all? Every track link below opens as a free 30-second preview in a browser, no account needed, and every artist name works as a search term on <a href="https://bandcamp.com/search">Bandcamp</a>.</p>
    <nav class="toc" aria-label="Artists">{toc}</nav>
  </div>
</header>
<div class="mosaic" aria-hidden="true">
{tiles}
</div>
<main class="wrap">
{chr(10).join(sections)}
</main>
<footer>
  <div class="wrap">
    <p><a href="{E(playlist_url)}">{E(title)} on Deezer</a> · {artists_n} artists: {E(names)}</p>
  </div>
</footer>
</body>
</html>
'''
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, "index.html"), "w").write(page)
    return page, len(tracks), artists_n


if __name__ == "__main__":
    page, n, a = build(*sys.argv[1:4])
    print("built", n, "tracks", a, "artists")
