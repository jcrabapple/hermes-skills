#!/usr/bin/env python3
"""Render a candidate sheet for brand-mark review (logo / favicon / app icon).

Takes every .svg in a directory and renders each one at the sizes a mark actually ships
at (16/32/64/128 px) plus a hero, on both a dark and a light background, so a human or a
vision model can judge the candidates side by side at real size instead of a hero render.

Usage:
    python3 candidate_sheet.py <dir-of-svgs> [--dark #1d2822] [--light #ffffff] > dist/sheet.html

Write the output into the project's served/static directory (dist/, public/) and open it on
the running site: the dev/static server serves it with no extra setup.

Each candidate is embedded as a base64 data URI on purpose. Inlining SVG markup would put
all candidates in ONE document, where identical internal ids collide -- a `#frame` clipPath
is inevitable across candidates, and the second one silently adopts the first one's clip.
"""
from __future__ import annotations

import argparse
import base64
import html
import pathlib
import sys

SIZES = (16, 32, 64, 128)
HERO = 256

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Mark candidates</title>
<style>
  body {{ margin: 0; padding: 24px; font: 14px/1.4 system-ui, sans-serif; }}
  h2 {{ margin: 0 0 12px; font-size: 15px; text-transform: uppercase; letter-spacing: .08em; opacity: .7; }}
  .panel {{ padding: 20px; border-radius: 12px; margin-bottom: 20px; }}
  .dark {{ background: {dark}; color: #e8f0ea; }}
  .light {{ background: {light}; color: #1a1a1a; }}
  table {{ border-collapse: collapse; }}
  td, th {{ padding: 8px 14px; text-align: left; vertical-align: middle; }}
  th {{ font-size: 12px; opacity: .7; }}
  .hero img {{ width: {hero}px; height: {hero}px; }}
</style></head><body>
{panels}
</body></html>
"""


def data_uri(path: pathlib.Path) -> str:
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{payload}"


def panel(kind: str, title: str, svgs: list[pathlib.Path]) -> str:
    rows = [
        "<tr><th>candidate</th>"
        + "".join(f"<th>{size}px</th>" for size in SIZES)
        + f"<th>{HERO}px</th></tr>"
    ]
    for path in svgs:
        uri = data_uri(path)
        name = html.escape(path.stem)
        cells = "".join(
            f'<td><img src="{uri}" width="{size}" height="{size}" '
            f'alt="{name} at {size}px"></td>'
            for size in SIZES
        )
        rows.append(
            f"<tr><td><code>{html.escape(path.name)}</code></td>{cells}"
            f'<td class="hero"><img src="{uri}" alt="{name} hero render"></td></tr>'
        )
    return f'<div class="panel {kind}">\n<h2>{title}</h2>\n<table>\n' + "\n".join(rows) + "\n</table>\n</div>"


def main() -> int:
    ap = argparse.ArgumentParser(description="Render a brand-mark candidate sheet.")
    ap.add_argument("dir", type=pathlib.Path, help="directory containing candidate .svg files")
    ap.add_argument("--dark", default="#1d2822", help="dark background to test against")
    ap.add_argument("--light", default="#ffffff", help="light background to test against")
    args = ap.parse_args()

    svgs = sorted(args.dir.glob("*.svg"))
    if not svgs:
        print(f"no .svg files in {args.dir}", file=sys.stderr)
        return 1

    panels = "\n".join(
        [
            panel("dark", "on dark background", svgs),
            panel("light", "on light background", svgs),
        ]
    )
    sys.stdout.write(PAGE.format(dark=args.dark, light=args.light, hero=HERO, panels=panels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
