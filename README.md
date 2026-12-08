# Brinwold homepage

Static site for brinwold.com. Plain HTML/CSS — no build step, no framework,
no dependencies. Boring on purpose.

## Structure
- `public/` — the site. This directory *is* the deploy.
- `public/index.html` — landing page.
- `public/styles.css` — single stylesheet, no preprocessor.
- `public/fonts/` — Space Grotesk 500/700, subset to Latin basic (7 kB each). OFL.
- `public/favicon.svg`, `favicon.ico` (16/32/48 frames), `apple-touch-icon.png`,
  `og-image.png` — brand assets, drawn by Designer.

## Regenerating assets
Both scripts write into `public/`, so the shipped files are reproducible from the
repo rather than re-exported by hand. They are tooling only — nothing in the
deploy runs them.

```bash
python3 scripts/make-og.py    # needs pillow + Space Grotesk in ~/.fonts
python3 scripts/make-ico.py   # needs cairosvg + pillow
```

If the hero line changes, change `LINE` in `scripts/make-og.py` too: the link
preview and the page must not disagree.

## Deploy (Sam)
Cloudflare Pages, connect to this repo:
- **Build command:** none
- **Output directory:** `public`
- **Custom domain:** brinwold.com (and www → brinwold.com redirect)

No environment variables needed. No secrets.

## Working rules
- Never push to main. Branch + PR.
- Content/design changes: PR reviewed by Designer (look) or Architect (code).
