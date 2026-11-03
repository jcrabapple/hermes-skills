# Themes for generated static feed sites

Canonical implementation: the `index.html` template in `~/projects/feed-gazette/build.py`
(paper + dark + e-ink), live at `https://waxen-thistle-ckbr.here.now/`.

## Variable contract

Declare the whole set in `:root`, override the whole set per theme, and use nothing but these
in component rules. A literal hex below the theme blocks is the bug that shows up as "dark mode
has one light stripe in it".

| var | role |
|---|---|
| `--ink` | body text and rules |
| `--paper` | page and dialog background |
| `--rule` | masthead / section rules |
| `--faint` | bylines, dateline, counts, footer |
| `--accent` | kicker, link hover, section colour |
| `--colrule` | multi-column divider |
| `--imgborder` | figure border |
| `--img-filter` | per-theme image treatment |
| `--backdrop` | `dialog::backdrop` |
| `--shadow` | dialog elevation |

## Palettes

```css
:root {                     /* paper: aged broadsheet */
  --ink:#1a1714; --paper:#f6f1e5; --rule:#1a1714; --faint:#6b6257; --accent:#7a1f1f;
  --colrule:#cfc4ae; --imgborder:#cfc4ae; --img-filter:sepia(0.15) contrast(0.95);
  --backdrop:rgba(20,16,10,0.6); --shadow:0 12px 60px rgba(0,0,0,0.45);
}
html[data-theme="dark"] {   /* warm near-black, not neutral grey */
  --ink:#e8e0d0; --paper:#191612; --rule:#b8ad99; --faint:#9a9084; --accent:#d98b6a;
  --colrule:#3a342c; --imgborder:#3a342c; --img-filter:contrast(0.92) brightness(0.92);
  --backdrop:rgba(0,0,0,0.7); --shadow:0 12px 60px rgba(0,0,0,0.8);
}
html[data-theme="eink"] {   /* pure black on white, no colour, no shadow */
  --ink:#000; --paper:#fff; --rule:#000; --faint:#444; --accent:#000;
  --colrule:#999; --imgborder:#000; --img-filter:grayscale(1) contrast(1.05);
  --backdrop:rgba(255,255,255,0.75); --shadow:none;
}
html[data-theme="eink"] dialog.reader { border: 2px solid var(--ink); }
```

Notes on the values: the accent darkens rather than lightens (coral `#d98b6a` on dark is the
same family as `#7a1f1f` on cream, and stays readable); `--faint` has to clear contrast on its
own because it carries bylines and counts; the e-ink backdrop is *light*, so the popup reads as
a sheet on a page instead of a hole punched through it.

## Pre-paint script (no flash)

```html
<script>
try {
  var t = localStorage.getItem('gazette-theme');
  if (t === 'dark' || t === 'eink') document.documentElement.setAttribute('data-theme', t);
} catch (e) {}
</script>
```

Goes in `<head>` after the viewport meta and before the font/stylesheet links. The try/catch is
load-bearing: `localStorage` throws in sandboxed or storage-disabled contexts, and an uncaught
throw there takes the rest of the head with it.

## Toggle button

```html
<button class="theme-toggle" id="theme-toggle" type="button" aria-label="Switch theme">Theme: Paper</button>
```

Last child of the dateline bar, so it wraps under the other dateline spans on a phone rather
than pushing them out. If the build has no dateline bar, give it its own centred row directly
under the build stamp (`.theme-row`) — do not append it to the stamp line itself, which is
centred uppercase micro-type and reads as part of the stamp.

```css
.theme-toggle {
  background: none; border: 1px solid var(--rule); color: var(--faint);
  font: inherit; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.12em;
  padding: 0.2rem 0.7rem; cursor: pointer;
}
.theme-toggle:hover { color: var(--accent); border-color: var(--accent); }
```

```js
var THEMES = ['paper', 'dark', 'eink'];
var LABELS = { paper: 'Paper', dark: 'Dark', eink: 'E-ink' };
function currentTheme() {
  var t = document.documentElement.getAttribute('data-theme');
  return THEMES.indexOf(t) >= 0 ? t : 'paper';
}
function updateLabel() { toggleBtn.textContent = 'Theme: ' + LABELS[currentTheme()]; }
toggleBtn.addEventListener('click', function () {
  var next = THEMES[(THEMES.indexOf(currentTheme()) + 1) % THEMES.length];
  if (next === 'paper') document.documentElement.removeAttribute('data-theme');
  else document.documentElement.setAttribute('data-theme', next);
  try { localStorage.setItem('gazette-theme', next); } catch (e) {}
  updateLabel();
});
updateLabel();
```

`toggleBtn` is the element from the markup above. Wrap the whole theme block in `if (toggleBtn)`:
this script also owns the reader popup, so one null lookup throws and takes the popup down with
it. `currentTheme()` falls back to `'paper'` for a missing or renamed attribute, which is what
keeps a page with stale storage in `localStorage` from rendering unstyled.

One cycling button labelled with the current theme beats a three-way control on a phone; and
remove the attribute (do not write `data-theme="paper"`) so the default has a single code path.

## Fonts (the second display toggle)

A font switcher is the same mechanism as the theme switcher — attribute on `<html>`, custom
properties, `localStorage`, one cycling button — and it belongs beside the theme button, not in a
second control cluster. Keep the two attributes independent so all theme × font pairs work.

Four faces covers "a few, serif and sans": the default pairing (Playfair + Source Serif), one
alternative serif, two sans (Inter, IBM Plex Sans). Each step must look visibly different from the
one before it or the button reads as broken; a second serif at the same weight does not qualify.

```css
:root { --font-head: "Playfair Display", Georgia, serif; --font-body: "Source Serif 4", Georgia, serif; }
html[data-font="serif"] { --font-head: "Source Serif 4", Georgia, serif; --font-body: "Source Serif 4", Georgia, serif; }
html[data-font="sans"]  { --font-head: "Inter", system-ui, sans-serif;        --font-body: "Inter", system-ui, sans-serif; }
html[data-font="plex"]  { --font-head: "IBM Plex Sans", system-ui, sans-serif; --font-body: "IBM Plex Sans", system-ui, sans-serif; }
```

`html[data-font="…"]` (type + attribute) out-specifies `:root` (pseudo-class), so the overrides win
with no `!important`. Default = no attribute at all, exactly like the theme: `'classic'` removes
`data-font` rather than writing a value, so the default keeps one code path.

- **One Google Fonts request.** Append the new families with only the weights the page uses
  (`&family=Inter:wght@400;600;700&family=IBM+Plex+Sans:wght@400;600;700&`) to the existing `<link>`.
  A second `<link>` is a second round of requests and is the thing that gets forgotten when the
  families change.
- **Sweep every `font-family`** — `grep -n 'font-family' build.py` should return the two variable
  declarations and `var(--font-head)` / `var(--font-body)` uses and nothing else. The leftovers are
  always the small ones: the reader's close button (`Georgia, serif`), dateline micro-type, drop caps,
  `<figcaption>`. A font that styles headlines but not body text looks like a bug, not a choice.
- **Extend the existing pre-paint script**, adding the font key inside the same `try` block. A second
  head script costs another parse and drifts out of sync with the first; both attributes must be set
  before first paint.
- Cycle JS is the theme block verbatim with its own key and label: `FONTS = ['classic','serif','sans','plex']`,
  `FLABELS`, `localStorage.setItem('gazette-font', next)`, and an `if (fontBtn)` guard so a page without
  the button cannot take the reader popup down with it.

## Checks after adding or editing a theme or font

- Open the page in all three themes and confirm the dialog, backdrop, images, column rules and
  footer all moved — the dialog is where a forgotten variable shows up first.
- E-ink pass: scan for any surviving colour or shadow. A warm accent or the paper theme's soft
  dialog shadow is the usual leftover. E-ink × the sans faces is the pair that makes the page read
  as a dedicated e-reader, so check it explicitly.
- Font pass: click each face and read back the computed `font-family` of both the masthead `<h1>`
  and `body`; then reload with a non-default stored value and confirm it applies pre-paint.
- `grep -c 'data-theme'` and `grep -c 'data-font'` on the live bytes along with the other post-publish
  markers.
