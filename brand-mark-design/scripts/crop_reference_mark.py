#!/usr/bin/env python3
"""Crop a supplied reference image into an icon-sized brand mark.

Usage:
  python3 crop_reference_mark.py SRC --bounds 19.5,4.5,80,95 \
      --out public/favicon.png [--size 512] [--margin 1.0] \
      [--mask circle|none] [--mask-inset auto|N]

--bounds is left,top,right,bottom as PERCENTAGES of the source frame, which is what a
vision description returns. The box is squared on the emblem's centre before cropping so
the mark cannot be stretched, then optionally masked to a circle so the studio backdrop,
floor shadow, and any generator watermark in the corners become transparent.

Shadow/fringe note: the mask radius is derived from the EMBLEM edge, not the crop box. A
margin > 1 leaves a ring of backdrop inside a box-sized mask, and a rendered mark's cast
shadow sits in exactly that ring -- so --mask-inset defaults to 'auto', which insets by the
ring the margin added. Use --margin 1.0 to crop flush to the emblem instead. If a vision
edge check still reports a backdrop halo, raise the inset by 2 and re-run from the source
(never paint over the shipped PNG).

Inspect the written PNG with vision_analyze -- including an explicit perimeter question --
before wiring it into the app.
"""

import argparse

from PIL import Image, ImageDraw


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="source image (photo or render)")
    ap.add_argument("--bounds", required=True, help="left,top,right,bottom as %% of frame")
    ap.add_argument("--out", required=True, help="output PNG path")
    ap.add_argument("--size", type=int, default=512, help="output square size (default 512)")
    ap.add_argument("--margin", type=float, default=1.0,
                    help="box expansion factor; 1.0 = flush to the emblem (default)")
    ap.add_argument("--mask", choices=["circle", "none"], default="circle")
    ap.add_argument("--mask-inset", default="auto",
                    help="px inset of the alpha circle at --size, or 'auto' (default): "
                         "insets by the backdrop ring the margin added, plus 2px")
    a = ap.parse_args()

    left, top, right, bottom = (float(v) for v in a.bounds.split(","))
    im = Image.open(a.src).convert("RGBA")
    W, H = im.size

    cx = (left + right) / 2 / 100 * W
    cy = (top + bottom) / 2 / 100 * H
    side = int(max((right - left) / 100 * W, (bottom - top) / 100 * H) * a.margin)
    x0 = max(0, int(cx - side / 2))
    y0 = max(0, int(cy - side / 2))
    x1 = min(W, x0 + side)
    y1 = min(H, y0 + side)

    crop = im.crop((x0, y0, x1, y1))
    n = min(crop.size)
    crop = crop.crop((0, 0, n, n))

    mark = crop.resize((a.size, a.size), Image.LANCZOS)
    if a.mask == "circle":
        if str(a.mask_inset).lower() == "auto":
            # The margin ring: how far the crop box edge sits outside the emblem edge,
            # scaled to the output size. That ring is where backdrop and cast shadow live.
            ring = (a.size / 2) * (1 - 1 / a.margin) if a.margin > 0 else 0
            inset = max(2, int(round(ring)) + 2)
        else:
            inset = int(a.mask_inset)
        mask = Image.new("L", (a.size, a.size), 0)
        ImageDraw.Draw(mask).ellipse(
            (inset, inset, a.size - inset - 1, a.size - inset - 1), fill=255
        )
        mark.putalpha(mask)
        print(f"mask: circle, inset {inset}px (mask radius {a.size / 2 - inset:.1f}px)")

    mark.save(a.out, "PNG", optimize=True)
    print(f"source {W}x{H} -> crop ({x0},{y0},{x1},{y1}) side {n} -> {a.out} {a.size}x{a.size}")


if __name__ == "__main__":
    main()
