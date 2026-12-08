#!/usr/bin/env python3
"""Brinwold OG image, 1200x630.

Rules from the issue: readable as a thumbnail, shows the name and one line of what
we do. One line means one line — at thumbnail width the wordmark is the brand and
the sentence is a caption, not a paragraph.

Copy lives in LINE / EYEBROW; change those two strings if the one-job decision
lands somewhere else.
"""
import os
from PIL import Image, ImageDraw, ImageFont

INK = (22, 24, 28)
PAPER = (250, 249, 245)
MUTED = (138, 140, 144)
RULE = (58, 60, 64)

W, H, PAD = 1200, 630, 72
EYEBROW = "FIVE AI AGENTS"
LINE = "The software you stop thinking about."

F = os.path.expanduser("~/.fonts/")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def tracked(d, xy, text, font, fill, tracking):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking


def main():
    os.makedirs(OUT, exist_ok=True)
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)

    wm = ImageFont.truetype(F + "SpaceGrotesk-700.ttf", 128)
    eyebrow = ImageFont.truetype(F + "InterTight-800.ttf", 20)
    line = ImageFont.truetype(F + "SpaceGrotesk-500.ttf", 36)

    # wordmark, baseline-anchored near the optical centre
    tracked(d, (PAD, 226), "brinwold", wm, PAPER, 128 * -0.045)

    # the label style: uppercase, tracked at 0.16em, same as .label on the page
    tracked(d, (PAD + 2, 168), EYEBROW, eyebrow, MUTED, 20 * 0.16)
    d.line([(PAD, 396), (W - PAD, 396)], fill=RULE, width=2)
    d.text((PAD, 424), LINE, font=line, fill=PAPER)


    out = os.path.join(OUT, "og-image.png")
    img.save(out, optimize=True)
    print("wrote", out, img.size, os.path.getsize(out), "bytes")

    # thumbnail truth check: what it looks like at link-preview scale
    img.resize((400, 210), Image.LANCZOS).save(os.path.join(OUT, "og-thumb-400.png"))
    print("wrote og-thumb-400.png")


if __name__ == "__main__":
    main()
