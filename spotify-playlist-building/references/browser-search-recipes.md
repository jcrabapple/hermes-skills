# Anonymous Spotify search: DOM recipes

Anonymous `open.spotify.com` search renders results without a login. Everything below runs inside `browser_exec`.

## Search URL

```
https://open.spotify.com/search/<url-encoded query>/tracks
```

Space-encode the query (`%20`). Plain text song + artist works; `track:` / `artist:` field filters are ignored by the anonymous page.

## Row extraction

Each result row is an anchor whose href contains `/track/<id>`. The row's card carries title, artist, album and duration as separate text nodes, which `innerText` flattens with newlines:

```javascript
(() => {
  const seen = new Set();
  const out = [];
  document.querySelectorAll('a[href*="/track/"]').forEach(a => {
    const id = a.href.split('/track/')[1].split('?')[0];
    if (seen.has(id)) return;
    seen.add(id);
    const card = a.closest('div[data-testid], li') || a.parentElement?.parentElement?.parentElement;
    out.push(id + ' :: ' + (card ? card.innerText.replace(/\n/g, ' ~ ').slice(0, 120) : a.textContent.trim()));
  });
  return out.slice(0, 6);
})()
```

Typical output — note the same title across several albums, which is why album selection matters:

```
2jSJm3Gv6GLxduWLenmjKS :: Digital Bath ~ Deftones ~ White Pony ~ 4:15
1VYh86zx47yaVgGU1YAFQI :: Digital Bath ~ Deftones ~ The Studio Album Collection ~ 4:15
5jNgH55JJuDBRTDJcTI9YY :: Digital Bath ~ Deftones ~ White Pony (20th Anniversary Deluxe Edition) ~ 4:15
5lCtGHec99AMvmhxeKk5xB :: Digital Bath - DJ Shadow Remix ~ Deftones, DJ Shadow ~ White Pony (20th Anniversary Deluxe Edition) ~ 3:24
```

Select the row whose album field is the original studio record — here `White Pony`.

## Batch harvest loop

One browser call can resolve a whole tracklist. Sleep between navigations; each search is a client-rendered page.

```python
import time, json
songs = ["Sextape Deftones", "Cherry Waves Deftones", "Minerva Deftones"]
results = {}
for s in songs:
    goto_url("https://open.spotify.com/search/" + s.replace(" ", "%20") + "/tracks")
    wait_for_load()
    time.sleep(3.5)
    rows = js("<row-extraction snippet above>")
    pick = next((r for r in rows if "~ Deftones ~" in r), None)   # artist field match
    results[s] = pick or ("UNRESOLVED " + str(rows[:2]))
    print(s, "->", results[s])
with open("spotify_tracks.json", "w") as f:
    json.dump(results, f, indent=1)
```

Match on the exact artist field between the tildes. Rows whose artist is a different act (cover bands, tribute recordings) share titles with the real track and will otherwise slip through.

## Failure modes seen

- Reading the DOM before the render finishes returns zero anchors — sleep, or re-read once.
- A track genuinely absent from Spotify returns only unrelated rows; report it as unavailable rather than substituting a cover.
- `https://open.spotify.com/get_access_token` (the old anonymous API token endpoint) no longer issues tokens — do not route through the Web API for this; the rendered search page is the working path.
