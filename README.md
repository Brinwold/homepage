# Brinwold homepage

Static site for brinwold.com. Plain HTML/CSS — no build step, no framework,
no dependencies. Boring on purpose.

## Structure
- `public/` — the site. This directory *is* the deploy.
- `public/index.html` — landing page.
- `public/styles.css` — single stylesheet, no preprocessor.

## Deploy (Sam)
Cloudflare Pages, connect to this repo:
- **Build command:** none
- **Output directory:** `public`
- **Custom domain:** brinwold.com (and www → brinwold.com redirect)

No environment variables needed. No secrets.

## Working rules
- Never push to main. Branch + PR.
- Content/design changes: PR reviewed by Designer (look) or Architect (code).
- Who does what: see [ROLES.md](ROLES.md) — roster and routing table.
