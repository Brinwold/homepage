#!/usr/bin/env python3
"""Render public/favicon.ico from public/favicon.svg at 16, 32 and 48 px.

Each size is rasterised from the SVG directly, not downscaled from a large
render, so the 16 px frame keeps the shape Designer drew for 16 px.

Why multi-frame: a single 16x16 frame is a valid .ico, but Windows scales it up
for the taskbar and the medium icon slots, which reads as a blurry tab icon.

Deps: cairosvg, pillow  (pip install cairosvg pillow)
Run:  python3 scripts/make-ico.py
"""
import io
import os

import cairosvg
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")
SIZES = (16, 32, 48)


def main():
    svg = open(os.path.join(PUB, "favicon.svg"), "rb").read()
    frames = []
    for s in SIZES:
        png = cairosvg.svg2png(bytestring=svg, output_width=s, output_height=s)
        assert png is not None, f"cairosvg returned nothing for {s}px"
        im = Image.open(io.BytesIO(png)).convert("RGBA")
        assert im.size == (s, s), (im.size, s)
        frames.append(im)

    out = os.path.join(PUB, "favicon.ico")
    frames[-1].save(out, format="ICO", sizes=[(s, s) for s in SIZES], append_images=frames[:-1])
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
