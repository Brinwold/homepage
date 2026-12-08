"""Validate the social/meta head of the rendered homepage (issue #7).

Checks: required tags present exactly once, in <head>, URLs absolute https,
og/twitter pairs agree, referenced og-image file exists at the served path and
is 1200x630 under 300 kB.
"""
import sys
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INDEX = REPO / "public" / "index.html"

REQUIRED_OG = [
    "og:type", "og:title", "og:description", "og:url", "og:image",
    "og:image:width", "og:image:height", "og:image:alt",
]
REQUIRED_TW = ["twitter:card", "twitter:title", "twitter:description", "twitter:image"]


class Head(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.metas = []       # (key, content, in_head, media)
        self.dupes = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "head":
            self.in_head = True
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key:
                self.metas.append(
                    (key, a.get("content", ""), self.in_head, a.get("media", ""))
                )

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


h = Head()
h.feed(INDEX.read_text(encoding="utf-8"))

problems = []
values = {}
first_media = {}
for key, content, in_head, media in h.metas:
    if key in values:
        # theme-color ships twice on purpose: one per prefers-color-scheme.
        # A repeat is only legitimate when every instance carries a distinct
        # media query; anything else is a real duplicate.
        if not (media and first_media.get(key) and media != first_media[key]):
            problems.append(f"duplicate tag: {key}")
    else:
        first_media[key] = media
    values[key] = content
    if not in_head:
        problems.append(f"{key} is outside <head>")

for key in REQUIRED_OG + REQUIRED_TW:
    if key not in values:
        problems.append(f"missing tag: {key}")

for key in ("og:url", "og:image", "twitter:image"):
    if key in values and not values[key].startswith("https://"):
        problems.append(f"{key} is not an absolute https URL: {values[key]}")

if values.get("og:title") != values.get("twitter:title"):
    problems.append("og:title and twitter:title disagree")
if values.get("og:description") != values.get("twitter:description"):
    problems.append("og:description and twitter:description disagree")
if values.get("og:image") != values.get("twitter:image"):
    problems.append("og:image and twitter:image disagree")
if values.get("twitter:card") != "summary_large_image":
    problems.append("twitter:card should be summary_large_image")

img = REPO / "public" / "og-image.png"
if not img.exists():
    problems.append("public/og-image.png missing")
else:
    size = img.stat().st_size
    magic = img.read_bytes()[:24]
    w = int.from_bytes(magic[16:20], "big")
    hgt = int.from_bytes(magic[20:24], "big")
    if (w, hgt) != (1200, 630):
        problems.append(f"og-image is {w}x{hgt}, want 1200x630")
    if size > 300 * 1024:
        problems.append(f"og-image is {size} bytes, over 300 kB")
    if not values.get("og:image", "").endswith("/og-image.png"):
        problems.append("og:image does not point at /og-image.png")
    print(f"og-image.png: {w}x{hgt}, {size} bytes")

print(f"meta tags in head: {len(h.metas)}")
for key, content, _, _ in h.metas:
    print(f"  {key} = {content[:90]}")

if problems:
    print("\nFAIL")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("\nOK: all required social tags present exactly once, absolute, agreeing")
