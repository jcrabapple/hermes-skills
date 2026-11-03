---
name: brand-mark-design
description: Use when designing or revising a logo, favicon, or icon.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [logo, favicon, app-icon, svg, brand, visual-verification, design]
    related_skills: [mobile-web-layout, html-visual-artifacts, fediverse-client-building, web-app-design-remediation]
---

# Brand Mark Design (logo, favicon, app icon)

For "make the logo X" / "improve the favicon" / "the app icon should look like …"
requests on a project. A mark is a visual artifact: it is only correct once it has been
LOOKED AT at the sizes and backgrounds it actually ships on. Authoring a tidy SVG and
declaring it done is the failure mode; every round ends with a rendered image that was
inspected.

## Workflow

1. **Pin the constraint set first:** one 64x64 `viewBox`, the app's existing palette
   tokens (reuse them, never invent new hues), and the exact slots the mark fills —
   favicon, manifest/PWA icon, auth or branding screen, nav rail. The slot sizes are
   what the mark is judged at.
2. **Author 2-4 candidates as separate files**, same palette, differing in literalness
   (abstract loop vs. full face). One is not a choice; more than four burns render rounds.
3. **Render a candidate sheet at real sizes**, not a hero render:
   `python3 scripts/candidate_sheet.py <dir-of-svgs> > dist/sheet.html`, then open the
   sheet on the running site. It shows every candidate at 16/32/64/128 px plus a hero, on
   both the dark and the light app background. Put the sheet (and any scratch page) in
   the served/static dir (`dist/`, `public/`) so the live server serves it for free, and
   keep it out of the commit — a gitignored build dir is ideal. A rebuild WIPES that dir, so
   a scratch page or candidate that suddenly renders as broken-image placeholders is a 404
   from the wipe, not a malformed SVG: check the asset's HTTP status and parse the file
   separately before debugging artwork that was never broken.
4. **Look at the sheet with `vision_analyze` and state the brief in the question** (see
   below). One call per candidate region when the sheet is dense.
5. **Choose on the row the mark actually ships in.** For an abstract or single-glyph mark
   that is the 16-32px row: an idea unreadable there is unreadable everywhere, so drop that
   candidate no matter how good its hero render is. For a mascot / badge / patch mark that
   ships at 48px and up (PWA app icon, auth screen, nav rail) judge on the 64-256px row and
   accept the collapse at 16px — a detailed reference can never survive there, and iterating
   to force it flattens the design that was asked for. Report the 16px behaviour honestly and
   offer a dedicated simplified favicon variant instead of degrading the main mark.
6. **Refine against what the look surfaced, then re-render.** Expect 1-2 rounds: a color
   that washed out, a feature colliding with an outline, a shape cutting the frame edge.
   Every change is rebuilt and re-inspected.
7. **Wire every slot to one file.** `public/favicon.svg` (or equivalent), the manifest
   icons, and every in-app brand slot reference the same asset so one revision lands
   everywhere at once.
8. **Verify the SHIPPED asset live and cache-busted** (see Pitfalls), then tell a
   phone user that an installed PWA may keep the previous icon until the next app visit
   revalidates.

## Recreating a mark from a supplied reference image

When the ask is "base the logo on THIS image", the reference is the spec — the job is
faithful translation into vector, not a new design.

1. **Decompose the reference in one `vision_analyze` BEFORE drawing anything.** Ask for a
   checklist, not an opinion: outer frame, field/badge colors, palette with approximate
   values, body pose and turn count, head size relative to body plus tilt, every facial
   feature with its size relative to the head, and what specifically makes it read as the
   species. The returned list becomes both the spec you author against and the checklist a
   later review is answered against.
2. **Author by geometric construction, never by traced or auto-generated outlines.** Build
   each element as a primitive you control: a body is one continuous stroke path (outline
   stroke underneath, fill stroke of the same `d` on top), a face is ellipses and paths
   placed from the checklist coordinates. Outlines ported from a raster or an image-to-SVG
   pass arrive as flat, unlayerable silhouettes — the layering the reference depends on
   (outline over fill, accent over body, jaw over dome) cannot be expressed, and the render
   reads as one flat blob no matter how the colors are set.
3. **Keep the reference's oddities at reference proportions, then exaggerate.** The
   oversized tilted head, the single big eye, the belly stripe ARE the identity. Vector
   features read smaller than the same features in a photo or an embroidery, so when a
   review says a feature is too small, enlarge it past comfort rather than nudging.
4. **Reconcile palette by hue, not by eyedropper:** sample 3-4 values from the reference,
   then snap them to the nearest existing tokens so the mark still belongs to the app.

Construction recipes (continuous tube body, lengthwise two-tone seam, head/face layering,
rendered-detail math): `references/mark-from-reference.md`.

## Using a supplied image directly as the mark (raster path)

"Use this image as the logo" is a different job from "redraw this image as a logo": the
supplied pixels ARE the mark, so the work is a precise crop, not authoring. Take the raster
path when the source is a photograph or 3D render (an enamel-pin mockup, a painted patch)
whose lighting and depth cannot be reproduced in flat vector. Use the vector workflow above
when the ask is explicitly to redraw, and offer a vector version as a follow-up only if a
print or monochrome variant is ever actually needed — say plainly that the brand look shifts
from flat vector to rendered object, since that is the user's call to make.

1. **Get the crop bounds as PERCENTAGES, not pixels, in the same `vision_analyze` call that
describes the subject.** Ask for the emblem's bounding box as percents of the frame, where
the ideal tight crop sits, and whether any watermark is present. Percentages are
resolution-independent, so bounds measured against an assumed frame size still land on the
real file (the analysis guesses the dimensions and gets them wrong); pixel guesses do not.
2. **Square the crop around the emblem, then mask to its silhouette.** Convert percent to
   pixels, square the box on the emblem's centre so the mark cannot be stretched, then — for a
   circular badge or disc — apply a circular alpha mask that hugs the EMBLEM's own edge. A
   square crop of a round mark otherwise shows studio backdrop, floor shadow, and any faint
   generator watermark in its corners on every surface the mark is placed on. Size the mask off
   the emblem, NOT off the crop box: with a margin-expanded box the mask circle is wider than
   the disc, so a ring of backdrop survives inside it — and a cast shadow on the bottom-right
   lives in exactly that ring. Crop tight to the emblem edge (`--margin 1.0`, mask a few px
   inside it), or keep the margin for padding and inset the mask by the ring it added
   (`--mask-inset auto` computes it). Removing a rendered mark's baked-in drop shadow is a
   GEOMETRY fix at this step, from the source file — never a paint-over of the shipped PNG.
3. **Resize once with LANCZOS to 512 and save as PNG.** A photographic mark is a PNG, never
an SVG: do not hand-trace it to fake vector, and do not inline it as a data URL. One step
for crop + mask + resize: `python3 scripts/crop_reference_mark.py <src>
--bounds l,t,r,b --out public/favicon.png`.
4. **Inspect the crop before wiring it** — emblem complete, rim not clipped, corners
transparent, no watermark — then update every slot to the PNG and set the icon entries'
`type`/`sizes` to `image/png` / `512x512`. Retire the old vector references instead of
leaving both in the page. Renaming the asset (`favicon.svg` -> `favicon.png`) is also the
cheapest way out of a stale CDN cache entry (see Pitfalls).
5. **Grade it at the slot size, not at 512.** A photographic mark survives small sizes
better than a detailed vector, but the nav/auth slot is where the user sees it, so check
that render, not the 512.

## Outsourcing a candidate to another model

Handing the mark brief to a different model is a cheap way to get a genuinely different
construction (Kimi K3 does this well), but the mark stays yours to verify.

- **Send the spec, not the picture.** These consults are text-only: paste the fixed frame
  markup, the palette values, and the geometry checklist — including the pitfalls that have
  already cost you a round (the coil must read as a coil, one eye only, no feature below the
  sub-pixel floor). "Make it look like the attached image" returns a generic animal.
- **Ask for one fenced SVG block and nothing else**, so the reply is extractable without
  parsing prose, and so a vendor-specific wrapper never rides along into the repo.
- **Expect a generation consult to answer with DELIBERATION, not the artifact.** A reasoning
  model asked for the SVG can spend the entire completion budget narrating its design
  decisions ("Let me design this carefully…") and return `finish_reason: length` with no code
  block at all — on some routes that narration arrives in `content`, so capping the
  provider's reasoning budget changes nothing. Do not re-roll the prompt or just raise the
  budget: send the partial reply back as an assistant turn and continue with an explicit stop
  ("STOP designing. Your deliberation is done. Output ONLY the complete final standalone SVG
  in a fenced block. No prose."). The thinking is already banked, so the continuation emits
  the artifact in one turn. Check the reply for a closing `</svg>`, a missing close tag means
  truncation, not a compact file.
  Route/model mechanics and the long-call harness for this live in the
  `kimi-k3-openrouter` skill: a call that eats a generation budget for minutes at a time
  belongs in a background process that writes its result to a file, never in a foreground
  code-execution call with a short kernel limit.
- **When the consult fails server-side, suspect the route, not the model.** The same model is
  often reachable on more than one gateway, and the model id can need a route suffix — a bare
  id returned 502/500 across repeated attempts while its suffixed form answered immediately.
  Enumerate the model list and try the suffixed ids before declaring the model down, and read
  the gateway's error body rather than guessing. A 502 part-way through a multi-minute
  reasoning request is the gateway dropping the call: retry with backoff.
- **Run the consult in a background process, never a code-execution call.** Anything that can
  run past ~5 minutes belongs in a background terminal process that writes its reply to a file
  (exit-notify): the code kernel's hard timeout kills the request mid-flight and loses a call
  the model had almost finished. Any API key must be set in the SAME command — a background
  shell inherits no prior exports.
- **Run the reply through the same candidate sheet and vision review** as your own
  candidates, and never ship an outside candidate straight into the app: it inherits none of
  the constraints you did not type, and the review is what catches the one it dropped.

## Prompting the visual check

Put the intended design inside the question. An unspec'd "is this cute?" on an abstract
mark comes back reading the shape as a letter or a blob and yields a verdict nothing can
be done with; the same image with the spec attached ("dark rounded square, mint head
peeking over a grass mound, two big eyes with catch-lights, blush, smile, forked tongue —
does it match? rate it, name the geometry problems") returns concrete fixable findings —
a feature overflowing the face, a washed-out color, a shape not reaching the frame edge —
plus a score to iterate against. Ask for a one-line verdict plus the single remaining
flaw when you want a decision rather than an essay.

## Geometry rules that make a mark read

- **Frame:** a rounded square is `<rect rx>`, ~22% of the side (rx 14 at 64). Anything
  that must reach the edges goes inside `<g clip-path="url(#frame)">`.
- **Two-tone head:** a filled circle plus a ~2px stroke ring keeps the silhouette legible
  as it shrinks; a single flat fill loses its edge by 16px.
- **Eyes carry the character:** oversized, symmetric, each with a catch-light offset the
  SAME direction on both — consistent light source is most of what reads as "alive".
- **A species cue is mandatory** for a mascot mark: the forked tongue is what makes a round
  green face a snake instead of a generic blob. Decide the equivalent cue before drawing.
- **Small palette:** one dark neutral, the brand hue at 2-3 values, one accent. Flat
  vector, no gradients or shadows — both turn to mud at 16px.
- **A two-tone body is split LENGTHWISE, never across.** Draw one continuous outlined
  tube, then draw the accent region as a second path that STARTS INSIDE the first tube so
  its round outline cap lands on the first tube's own outline — that cap edge is the seam.
  A color change that crosses the tube, or two arcs meeting end to end, reads as two glued
  tubes with a cut across them, not as one animal.
- **Compute a feature's rendered size before drawing it:** `rendered px = feature px in the
  viewBox x (slot px / viewBox size)`. A catch-light that is r3 in a 200 viewBox is ~1px at
  64 and invisible; a 2px stroke at 32px is half a pixel. Either enlarge the feature or drop
  it — do not ship detail that renders sub-pixel.
- **When a layering trick fails twice, delete it.** If a two-tone split will not stop
  reading as a seam, drop the second color from the body entirely and put the accent on the
  head or the feature instead: silhouette, face, and species cue carry the read, and a
  single-color body has no seam left to get wrong.
- Starting geometry that passed review: `templates/cute-mascot-mark.svg`.

## Android launcher icon from an existing web mark

- Reuse the web mark's SVG geometry verbatim in a VectorDrawable: viewport sized so the glyph's farthest point sits ~28dp from centre on the 108dp canvas (safe zone radius 33dp; 26 read timid, 30 cramped). `viewport = farthest_px * 108 / 28`, then a `<group translateX/Y>` of `(viewport - 512)/2`. Background = brand colour resource; add a `<monochrome>` layer (same paths, one colour) for themed icons; legacy mipmap PNGs (minSdk < 26) rendered from the web SVG.
- Preview with SVG clones under circle/squircle/rounded/teardrop masks plus the dashed 66dp safe-zone circle at 144 and 48 px before building.
- XML comments cannot contain `--` (e.g. a CSS var name): the resource merger fails the build.
- `aapt2 dump badging <apk>` must show `icon='res/mipmap-anydpi-v26/ic_launcher.xml'`. Judge the result in the app drawer / Settings app-info / the real device launcher; a home-screen shortcut pinned while the app had a legacy icon can keep a tinted legacy-wrap ring on the Pixel launcher even after an update and a launcher restart, which is launcher state, not an APK bug.

## Pitfalls

- **No browser needed for the sheet.** `magick -background none -density 800 mark.svg -resize 16x16 out.png` per size, then composite the sizes onto dark and light `xc:` canvases (plus a `-filter point -resize 400%` blow-up of the 16px) and `+append`/`-append` into one PNG for `vision_analyze`. The same renders produce the shipped `favicon.ico` (`magick f-16.png f-32.png f-64.png favicon.ico`) and the apple-touch/manifest PNGs.
- **Wings, ears, and antennae hit the tile edge first.** A mark that fills the frame at 64 loses its margin to anti-aliasing at 16. Wrap the artwork in `<g transform="translate(cx cy) scale(0.84) translate(-cx -cy)">` inside the frame rect rather than re-plotting every coordinate.
- **Behind-auth apps need public icon routes.** When a site sits behind basic auth, whitelist `/favicon.ico`, the SVG, apple-touch-icon, and the manifest, or the tab and home-screen icons 401 (and the auth prompt shows no icon).

- **Verify a shipped asset with a cache-busting query, and blame a CDN edge hit when the
  OLD artwork keeps reappearing.** Re-navigating to the asset URL can serve the previous
  file from the HTTP cache, the app's service worker, or a CDN edge, so the render shows
  artwork that is already replaced on disk and a successful change looks like it never
  deployed. Fetch `<asset>?v=N`, bumping `N` per revision; a plain navigation is not proof.
  Read the response headers before re-editing geometry that may already be correct:
  `cf-cache-status: HIT` with a multi-hour `max-age` means the edge is holding a stale copy
  (image types including `.svg` are treated as cacheable; JSON, JS, and HTML usually are
  not, which is why the app updates while the mark does not). Purging needs a zone token
  with cache scope, not the DNS-scoped token used to create the record — so the reliable
  escape is a NEW URL: rename the asset or version the reference in the page and the
  manifest, which bypasses the stale entry without any purge. Set an explicit short `Cache-Control` on
 the static asset route at the origin as well, so the next swap propagates in minutes rather
 than hours.
 - **A masked raster mark needs a PERIMETER review, not another subject review.** A general
 "does this look good" answers yes while a backdrop halo or a surviving shadow sliver sits
 along the bottom-right edge, sub-pixel enough to ignore at a glance. Ask the edge question
 explicitly: is the cast shadow gone, is the rim complete on all four sides, any backdrop
 fringe? When fringe comes back, step the mask inset in 2px and re-crop from the source —
 retouching the pixels by hand is how a rim gets nicked.
 - **Re-derive a raster mark from the source file; never retouch the shipped asset.** Record
 the source path and the crop bounds somewhere durable so a follow-up tweak ("now remove the
 drop shadow") is the same crop -> mask -> inspect -> wire -> cache-bust chain re-run with one
 parameter changed. A hand-edited shipped PNG has no source to re-derive from, and the next
 revision request strands it.
 - **Never grade a mark from a hero render alone.** At 512px an abstract loop reads as a
  letter and a face reads as "fine"; the deciding evidence is the 16/32px row, which is
  where a favicon actually lives.
- **A parameter doubt gets a variant grid, not a guess.** When the failure is a NUMBER —
  stroke width, turn pitch, gap between turns, eye size — render one grid varying that
  parameter across 4-6 values at 16/32/64 and choose from the image. Serially editing the
  single candidate burns a render round per guess; the sweep answers it in one.
- **A truncated or verdict-less visual review is not a pass.** When the returned analysis
  trails off mid-sentence with no ship/no-ship call, the question was too broad for the
  image — re-ask scoped to ONE candidate with a specific yes/no question. Reading a verdict
  into an incomplete review ships artwork nothing approved, and the flaw the review never
  reached (a muddy marking, a stray stroke) is what the next look then flags.
- **Frame the row you are judging.** A candidate sheet grows taller than the viewport, so
  a screenshot of its top shows candidates already rejected. Scroll the target row into
  view before capturing, and name that row in the `vision_analyze` question so the verdict
  is attached to a known candidate.
- **Do not clip by eye.** Content drawn as a plain path to reach the frame edge stops short
  of the rounded corners and leaves dark slivers where the corner curves; wrap it in a
  clipPath of the frame rect instead.
- **Use opaque colors for soft features.** A blush drawn with `opacity` over a near-black
  frame resolves to gray-tan and the intended hue disappears. Same trap for any mark
  layered over a dark gap: a translucent stripe lets the underlay bleed through and turns
  into a muddy worm lying across the body. Solid color, seated on the shape it belongs to.
- **Keep small features clear of strokes and neighbors.** Prongs crossing the head's
  outline ring, or a tip meeting a neighboring shape, read as clutter at 16px. Shorten
  until the tips sit inside.
- **Inline several candidate SVGs in one document and their `id`s collide** — a shared
  `#frame` clipPath makes one candidate silently adopt another's clip. Isolate each
  candidate as its own document (`<img src="data:image/svg+xml;base64,…">`); the bundled
  `scripts/candidate_sheet.py` already does this.
- **A visual review that contradicts an earlier pass has almost certainly mis-aimed.**
  Two reviews of the same render giving opposite readings of one feature means the evidence
  is broken, not the artwork: a region crop that clips the mark (element partly outside the
  viewport) returns confident nonsense like "the eye is absent" for a mark whose eye the
  full-frame pass just confirmed. Confirm the crop contains the target centered before
  acting on it, and never edit geometry to satisfy a verdict you cannot reconcile.
- **Bound the review loop; it does not converge past the structural round.** Iterate while
  findings are real and new, then stop when a round flags something your construction does
  not contain, contradicts a prior round, or names a different flaw every time. Ship and
  hand the taste call to the user with the alternatives you rejected — an unbounded visual
  loop on a subjective mark burns rounds and drifts away from the brief.
- **A "cuter" / "friendlier" / "more like X" ask is a geometry mandate, not a color
  tweak.** Those cues are a face: thick rounded strokes, oversized eyes with catch-lights,
  blush, a smile, a species cue. Smoothing or recoloring an abstract mark is not what was
  asked — restart from the face.

## Verification before reporting done

- Candidate sheet rendered and inspected at 16/32/64/128 px on both backgrounds; the winner
  chosen on its small-size row.
- Deployed asset fetched with a cache-busting query and visually confirmed to be the new
  artwork.
- Every slot points at the one file (favicon, manifest icons, in-app brand slots) and the
  app still builds.
- For a raster mark: the crop was inspected before wiring (emblem complete, rim not clipped,
  corners transparent, no watermark), the perimeter was reviewed for backdrop fringe and for
  any cast shadow the brief rules out, the bounds came from percentage measurement rather than
  pixel guesses, and the mark was graded at the slot size the user actually sees.
