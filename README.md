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
- Never push to main. Branch + PR. **This is enforced by GitHub, not just policy:**
  `main` is protected — PRs required, force-pushes and deletion blocked, admins included
  (`enforce_admins: true`, 0 required approvals). Copy these settings to every new repo
  at creation time, before the first commit lands on `main`.
- Content/design changes: PR reviewed by Designer (look) or Architect (code).
