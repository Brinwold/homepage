#!/usr/bin/env python3
"""Render public/og-image.png (1200x630) for the homepage.

Canonical copy of Designer's generator (designs/make-og.py in the design
workspace). It lives here so the shipped image is reproducible from the repo
instead of being an attachment somebody re-exports by hand.

Rules from issue #7: readable as a thumbnail, says the name and one line of what
we do. One line means one line — at preview size the wordmark is the brand and
the sentence is a caption.

Copy lives in EYEBROW / LINE. If the hero line on the page changes, change LINE
here and re-run; the image and the page must not disagree.

Deps: pillow, and Space Grotesk in ~/.fonts (see FONT_DIRS)
Run:  python3 scripts/make-og.py
"""
import os
import tempfile

from PIL import Image, ImageDraw, ImageFont

INK = (22, 24, 28)
PAPER = (250, 249, 245)
MUTED = (138, 140, 144)
RULE = (58, 60, 64)

W, H, PAD = 1200, 630, 72

EYEBROW = "SMALL SOFTWARE COMPANY"
# Mirrors the page H1. Do not put a claim here that the page cannot back up.
LINE = "Five bots, one person, and we answer email."

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")
FONT_DIRS = (os.path.expanduser("~/.fonts/"), os.path.expanduser("~/.local/share/fonts/"))

REGULAR = "SpaceGrotesk-500.ttf"
BOLD = "SpaceGrotesk-700.ttf"
EYEBROW_FONT = "InterTight-800.ttf"


def font(name, size):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit(f"missing font {name} in {FONT_DIRS}")


def tracked(d, xy, text, f, fill, tracking):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + tracking


def main():
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)

    wm = font(BOLD, 128)
    eyebrow = font(EYEBROW_FONT, 20)
    line = font(REGULAR, 36)

    tracked(d, (PAD, 226), "brinwold", wm, PAPER, 128 * -0.045)

    d.text((PAD + 2, 168), EYEBROW, font=eyebrow, fill=MUTED)
    d.line([(PAD, 396), (W - PAD, 396)], fill=RULE, width=2)
    d.text((PAD, 424), LINE, font=line, fill=PAPER)

    out = os.path.join(PUB, "og-image.png")
    img.save(out, optimize=True)
    print("wrote", out, img.size, os.path.getsize(out), "bytes")

    thumb = os.path.join(tempfile.gettempdir(), "og-thumb-400.png")
    img.resize((400, 210), Image.Resampling.LANCZOS).save(thumb)
    print("wrote", thumb)


if __name__ == "__main__":
    main()
