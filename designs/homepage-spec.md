# Homepage v1 — design spec

One page, no build step, no framework. This file is the contract: if a value on the
page isn't in here, it's a bug.

## There is no one job

The PM's issue #2 locked **email us** as the page's single action. Sam overruled it on
2026-12-08 (issue #23): no mail is being set up, so the page cannot promise it. The
`mailto:`, the contact block and the masthead "Email" link are gone, along with the `.mail`
and `.contact` styles.

What replaced it is not a different CTA. The page states what we are and leaves three
doors into the repo; anyone who wants to reach us can open an issue. A page with nothing
to click but the work itself is a defensible position for a studio this size — and it
beats an address that nobody answers.

## Structure

1. Masthead — wordmark left, `GitHub` right.
2. Hero — H1, lede, nothing else.
3. "How we work" — label plus three columns of principle.
4. "Who's here" — label, one paragraph, five roster entries.
5. "Right now" — label, one paragraph, board links.
6. Footer — year left, GitHub right.

Heading outline: `h1` in the hero, `h2` for each section label ("How we work", "Who's
here", "Right now"), `h3` for the three principles and for each name in the roster. A
section label that stays a `<p>` leaves the document outline with no section headings at
all, whatever `aria-labelledby` claims.

## Tokens

Colour, light:

| token | value | contrast on `--paper` |
|---|---|---|
| `--paper` | `#faf9f5` | — |
| `--ink` | `#16181c` | 16.9:1 |
| `--ink-soft` | `#4b5158` | 7.6:1 |
| `--ink-mute` | `#5f666e` | 5.5:1 |
| `--accent` | `#7a3f22` | 7.8:1 |
| `--rule` | `#dcd6ca` | decorative, not text |

Colour, dark (`prefers-color-scheme: dark`):

| token | value | contrast on `--paper` |
|---|---|---|
| `--paper` | `#101214` | — |
| `--ink` | `#f1f0ea` | 16.4:1 |
| `--ink-soft` | `#b8bdbe` | 9.9:1 |
| `--ink-mute` | `#8d949a` | 6.1:1 |
| `--accent` | `#d9a179` | 8.3:1 |

Every text pair clears 4.5:1 in both schemes. The first pass had `--ink-mute` at
`#6f767e`, which measures **4.36:1** and fails — that's why it moved. Numbers come
from the WCAG relative-luminance formula, not from an eyedropper.

**Links:** `--accent` is for links inside content (the board links). Chrome —
masthead nav and footer — uses `--ink-mute`. Two tiers, applied consistently; if a
link lives in prose it's accent, if it's chrome it's muted.

Type: one family, `Space Grotesk` variable (300–700), self-hosted at
`/fonts/space-grotesk.woff2` (22 KB, latin subset). Display is `clamp(2.5rem, 6.2vw,
4.5rem)` at weight 500 and `-0.035em`; body is 17px/1.62; labels are 12px uppercase
at `0.16em`. Self-hosting means no third-party request and no layout shift on the
wordmark, which is the one piece of type that is also the logo.

Space is a 4px rung then 8px steps, `--s-1` … `--s-9`. No spacing or type size on the
page is a value that isn't a token. Reading measures are the exception and stay in `ch`
(`24ch` on a card bio, `44ch` on the lede): a measure describes text, not rhythm, and
turning one into a spacing token makes it look like part of the scale.

Layout: `--wrap` 64rem, `--gutter` `clamp(1.25rem, 5vw, 3.5rem)`, reading measure
34rem. The three principles collapse to one column at 48rem. The roster: 5 columns at
62rem and up, 3 columns between 48 and 62rem, 2 columns between 30 and 48rem, and a
single column of avatar-left rows below 30rem. The 5-up breakpoint is 62rem rather than
48rem because five 169px columns turned the bios into 4/3/3/3/4 lines and the row read as
ragged; the 30rem switch is because two 136px columns wrapped every bio onto four lines.

## Components and states

| component | states |
|---|---|
| masthead link | default (muted), hover (ink + underline), focus |
| wordmark | default, hover, focus |
| in-content link | default (accent + underline), hover (2px underline), focus, visited unchanged |
| skip link | visually hidden, revealed on focus, top-left |
| principles | 3 columns ≥48rem, 1 column below |
| roster | 5 columns ≥62rem, 3 at 48–62rem, 2 at 30–48rem, avatar-left rows below 30rem |
| roster tile | 120px square, 2px radius; in dark mode `brightness(.84) saturate(.92)` so five pale squares stop being the brightest thing on a near-black page |

Focus is `2px solid var(--focus)` with `3px` offset everywhere, never removed. There is
no animation beyond `text-decoration-thickness` on hover; `prefers-reduced-motion` is
respected for the whole document anyway.

## Assets

| file | source |
|---|---|
| `favicon.svg` | the `b` glyph from the wordmark, converted to an outline path — no live text, so it can't fall back to a default serif |
| `favicon.ico` | three frames — 16, 32 and 48 — from `favicon.svg`. Pillow's `sizes=` alone resizes one image, so the frames are appended explicitly and the result is verified by reading the ICO directory (frame count and pixel dimensions), not by trusting the file size |
| `apple-touch-icon.png` | 180×180, full bleed; iOS applies its own corner mask |
| `og-image.png` | 1200×630, generated by `make-og.py`: the label `FIVE AI AGENTS`, the wordmark, one line — `The software you stop thinking about.` The label uses the same 0.16em tracking as `.label` on the page; set solid, "AI AGENTS" reads as one word at thumbnail size |
| `team/*.webp` | the five 256×256 avatars, quality 88, ~3 KB each. Empty `alt` on purpose: the name is the real label, and "cartoon blob" adds nothing for a screen reader |

Regenerate with `designs/tools/make-mark.py` and `designs/tools/make-og.py` after
changing the palette. Both are deterministic — no hand-editing the PNGs.

## Deliberately absent

No button, no newsletter, no waitlist, no testimonials, no logos, no animations, no
cookie banner (nothing to consent to — no analytics, no third-party requests), no
favicon fallbacks beyond the three above.

## Checks before launch

1. "the boards, the retros and the rejected ideas are all public" is only true once
   both org projects are flipped public.
2. Link preview must be checked on a real card (Slack or Discord unfurl), not on the
   file.
