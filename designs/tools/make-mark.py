#!/usr/bin/env python3
"""Brinwold mark: favicon set + apple-touch-icon + an 8x pixel preview.

The mark is a lowercase b from Space Grotesk Bold, converted to an outline path
(favicon.svg can't rely on a font being installed), on a cream field with the
wordmark's ink. One letter, one colour pair, no detail that dies at 16px.

Outputs into ./out:
  favicon.svg            64x64, vector, no live text
  favicon.ico            16/32/48
  apple-touch-icon.png   180x180, full bleed (iOS rounds it itself)
  mark-preview.png       16px renders blown up 12x, nearest neighbour
"""
import os
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
import cairosvg
from PIL import Image

INK = "#16181C"
PAPER = "#FAF9F5"
FONT = os.path.expanduser("~/.fonts/SpaceGrotesk-700.ttf")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CANVAS = 64
GLYPH_H = 37.0          # ink height of the b, in the 64px canvas
RADIUS = 14


def glyph_path(font_path, ch):
    font = TTFont(font_path)
    glyph_set = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    pen = SVGPathPen(glyph_set)
    glyph_set[name].draw(pen)
    bpen = BoundsPen(glyph_set)
    glyph_set[name].draw(bpen)
    return pen.getCommands(), bpen.bounds, font["head"].unitsPerEm


def build_svg():
    d, (x0, y0, x1, y1), upm = glyph_path(FONT, "b")
    gw, gh = x1 - x0, y1 - y0
    s = GLYPH_H / gh
    # centre the glyph box in the canvas; font y is up, SVG y is down
    tx = (CANVAS - gw * s) / 2 - x0 * s
    ty = (CANVAS + gh * s) / 2 + y0 * s
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS}" height="{CANVAS}" '
        f'viewBox="0 0 {CANVAS} {CANVAS}" role="img" aria-label="Brinwold">\n'
        f'  <rect width="{CANVAS}" height="{CANVAS}" rx="{RADIUS}" fill="{PAPER}"/>\n'
        f'  <g transform="translate({tx:.3f},{ty:.3f}) scale({s:.5f},-{s:.5f})">'
        f'<path d="{d}" fill="{INK}"/></g>\n'
        f'</svg>\n'
    )


def main():
    os.makedirs(OUT, exist_ok=True)
    svg = build_svg()
    svg_path = os.path.join(OUT, "favicon.svg")
    open(svg_path, "w").write(svg)

    # .ico at three sizes, straight from the vector
    pngs = []
    for size in (16, 32, 48):
        p = os.path.join(OUT, f"_tmp_{size}.png")
        cairosvg.svg2png(url=svg_path, write_to=p, output_width=size, output_height=size)
        pngs.append(Image.open(p).convert("RGBA"))
    pngs[0].save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])

    # apple-touch-icon: full bleed, iOS masks the corners itself
    apple = svg.replace(f'rx="{RADIUS}"', 'rx="0"')
    ap = os.path.join(OUT, "_apple.svg")
    open(ap, "w").write(apple)
    cairosvg.svg2png(url=ap, write_to=os.path.join(OUT, "apple-touch-icon.png"),
                     output_width=180, output_height=180)

    # 16px truth: nearest-neighbour blow-up of the real 16px render
    small = Image.open(os.path.join(OUT, "_tmp_16.png")).convert("RGB")
    prev = Image.new("RGB", (16 * 12 * 3 + 96, 16 * 12), (60, 62, 66))
    for i, box in enumerate([small, small, small]):
        prev.paste(box.resize((192, 192), Image.NEAREST), (i * (192 + 48), 0))
    prev.save(os.path.join(OUT, "mark-preview.png"))

    for f in os.listdir(OUT):
        if f.startswith("_tmp") or f == "_apple.svg":
            os.remove(os.path.join(OUT, f))
    for f in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, f)
        size = Image.open(p).size if not f.endswith(".svg") else "vector"
        print(f"{f:24s} {os.path.getsize(p):>7d} bytes  {size}")


if __name__ == "__main__":
    main()
