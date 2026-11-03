# Recreating a Mark from a Reference Image

Construction recipes for translating a supplied image (photo, embroidered patch, other
app's icon) into a vector mark you control. Companion to the workflow in SKILL.md.

## Decomposition checklist (answer this before opening a text editor)

One `vision_analyze` asking for elements, not opinions:

- outer frame and its corner radius (squircle, circle, shield)
- badge ring / border weight and color, if any
- field color(s)
- palette with approximate hex values, 4-6 max
- body pose: how many turns, which direction, where the coil opens
- head: size relative to body, tilt in degrees, position on the frame
- each facial feature with size relative to the head (eye, catch-light, nostril, mouth,
  tongue, blush)
- what specifically makes it read as the species (the cue you must not lose)
- any text, stitching, or texture detail

The list is then reused verbatim as the verification checklist, so a review can be answered
line by line instead of subjectively.

## Body as a continuous outlined tube

One `d`, drawn twice: thick dark stroke underneath (the outline), fill-colored stroke on top.
Round caps and joins are what make it read as a tube rather than a ribbon.

```svg
<path d="M78 45 C58 58 50 82 54 106 C58 130 76 146 98 148 C120 150 136 136 141 116 C145 100 142 86 131 79 C124 75 116 76 112 82"
      fill="none" stroke="#141414" stroke-width="38" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M78 45 C58 58 50 82 54 106 C58 130 76 146 98 148 C120 150 136 136 141 116 C145 100 142 86 131 79 C124 75 116 76 112 82"
      fill="none" stroke="#F7F4EC" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>
```

Rules that survived review:

- Outline stroke is roughly 25% thicker than the fill stroke (38 vs 30).
- Leave a visible gap between turns — a coil whose turns touch loses the spiral and reads as
  an egg or a cinnamon roll. Widen the turn pitch before thinning any stroke.
- Attach the tail flick to the tube's INNER end (the open end of the coil), never floating
  beside it, and taper it — a fat rounded tip reads as a club or a hole.
- Clip the whole group to the frame rect when anything must reach the edge.

## Two-tone seam (the failure that eats the most rounds)

Draw two tubes that OVERLAP, never two that meet:

```svg
<!-- tube A: cream, ending before the coil's end -->
<path d="M78 45 C58 58 50 82 54 106 C58 130 76 146 100 148" stroke-width="38" outline, then 30 cream/>
<!-- tube B: tan, STARTING INSIDE tube A so its round outline cap forms the curved seam -->
<path d="M96 146 C118 148 136 136 141 116 C145 100 142 86 131 79" stroke-width="38" outline, then 30 tan/>
```

- Tube B's start point sits about half a stroke-width inside tube A. Its round cap edge is
  the seam, and because it is a cap it reads as curved where the two colors meet.
- A straight `<line>` seam, a clipped rect, or a straight mask edge all read as a CUT
  across the tube — the classic "two glued tubes" failure.
- The seam must run along the coil (lengthwise), not across it.
- If two rounds of tuning still show a seam, drop the two-tone body and put the accent
  color on the head/feature instead. Single-color body, no seam, still reads as the animal.

## Head, face, and species cue

- Head: two overlapping ellipses inside one `<g transform="rotate(-15 cx cy)">` — the
  accent dome as a closed path with a wavy lower edge, the jaw/highlight ellipse under it,
  then the head's outline ellipse redrawn ON TOP so the dome/jaw seam is hidden by the
  head's own ring.
- One dominant eye beats two for a mascot: black pupil plus an offset white catch-light.
  Two eyes need their catch-lights offset in the SAME direction.
- Species cue is mandatory and belongs in the decomposition list: a forked tongue for a
  snake, a stinger, a fin. It is what stops a round face reading as a generic blob.
- Tongue: pink stroke path of three segments (stem + two prongs) anchored under a mouth arc.
  Keep the prongs inside the head outline or they read as clutter at small sizes.
- Delete any highlight that competes with the eye — a second white oval on the head reads
  as a second eye and makes the face ambiguous.

## Rendered-detail math (do this before drawing any small feature)

`rendered px = feature px x (slot px / viewBox size)`

For a 200 viewBox: 64px slot x0.32, 32px x0.16, 16px x0.08.

| feature px | 64px | 32px | 16px |
|---|---|---|---|
| r3 catch-light | 1.0 | 0.5 | 0.2 |
| r4 | 1.3 | 0.6 | 0.3 |
| r8 (a pupil) | 2.6 | 1.3 | 0.6 |
| 5px head stroke | 1.6 | 0.8 | 0.4 |
| 30px body tube | 9.6 | 4.8 | 2.4 |

Under ~1.5px rendered, a feature is gone — do not spend a round trying to make it visible.
At 16px only the silhouette, the field color, and (barely) the eye survive: a detailed
mascot at favicon size is a colored dot, and that is the correct outcome, not a bug.

## Review loop with a reference-based mark

- Ask with the decomposition checklist attached and require a ship/no-ship plus the single
  remaining flaw.
- In a full-window screenshot the brand slot is 56-64px and detail is unjudgeable: re-ask
  with the region cropped to the mark.
- A crop verdict contradicting the full-frame verdict means the crop mis-aimed (the mark
  clipped by the viewport yields "no eye visible" for a mark that plainly has one). Verify
  the crop contains the mark centered before acting on it.
- Stop when critiques contradict each other or flag elements your construction does not
  contain; ship and let the user make the taste call, offering the rejected alternatives.
