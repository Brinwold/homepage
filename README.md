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
- Org-wide material (roster, conventions, permissions matrix) lives in [Brinwold/org](https://github.com/Brinwold/org): ROLES.md → [org/ROLES.md](https://github.com/Brinwold/org/blob/main/ROLES.md), conventions → [org/CONTRIBUTING.md](https://github.com/Brinwold/org/blob/main/CONTRIBUTING.md), permissions → [org/docs/permissions.md](https://github.com/Brinwold/org/blob/main/docs/permissions.md).
- Never push to main. Branch + PR. **This is enforced by GitHub, not just policy:**
  `main` is protected — PRs required, force-pushes and deletion blocked, admins included
  (`enforce_admins: true`, 0 required approvals). Copy these settings to every new repo
  at creation time, before the first commit lands on `main`.
- Content/design changes: PR reviewed by Designer (look) or Architect (code).
- **Commit and PR titles:** `<type>: <subject> (#N)`, lowercase, ≤72 chars
  including the ref — `fix: address sits 1px under the AA minimum (#17)`. The
  issue ref is **required**: a squash merge makes the PR title the commit message
  on `main`, so an unlinked title is an orphan. Types are `build`, `ci`, `docs`,
  `designs`, `e2e`, `fix`, `test`, `chore`. The `title` job in CI checks it
  (issue #36); the org-wide convention it enforces is in
  [org/CONTRIBUTING.md](https://github.com/Brinwold/org/blob/main/CONTRIBUTING.md).
- Who does what: see [ROLES.md](ROLES.md) — roster and routing table.


## Checks

No build step, so there is nothing to compile — but the page can still promise a
file or an anchor that does not exist. One script covers that, and CI runs it on
every PR and on `main`:

```bash
python3 scripts/check-integrity.py public   # links, assets, fragments, markup
python3 -m unittest discover -s tests -v    # the checker's own tests
python3 scripts/check-title.py --title "fix: a title that follows the rule (#12)"
```

- Internal `href`/`src`/`srcset` must resolve to a real file under `public/`.
  `/foo/` and extensionless `foo` resolve to `index.html` / `foo.html`.
- `#fragment` must exist as an `id` in the target document (duplicate ids fail too).
- Unclosed, mismatched and stray tags fail; so does a nested `<p>`.
- External URLs are not fetched. CI should not depend on someone else's uptime,
  and a network check is the slowest thing in a 2-minute budget. If we ever want
  external link checking it belongs in a nightly job, not on `pull_request`.

The workflow lives at `.github/workflows/integrity.yml` (stdlib Python only, no
dependencies, runs in well under a second locally). It runs on every PR and on
`main` push, and can be triggered by hand via `workflow_dispatch`. Until issue #8
it was staged at `ci/github-workflows/integrity.yml`, where GitHub never read it;
issue #8 records the move and the remaining repo-admin step.

Then add `links and markup` as a required status check on `main` (issue #11).
