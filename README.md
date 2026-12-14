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

## Deploy proof sheet (tier 1)

The site is static, so a deploy can be "successful" while `brinwold.com` serves a
404 or forgets its redirects. The proof sheet is the thing that answers *can a
user still do the thing*: four HTTP checks against the deployed host, rendered
as **one comment** on the PR that caused the deploy. Format and wording are
owned by [`designs/proof-sheet-report.md`](designs/proof-sheet-report.md) and
[`designs/proof-sheet-report-copy.md`](designs/proof-sheet-report-copy.md).

- Runs on **push to `main`** (the live deploy) and on **manual dispatch** with
  any `scheme://host`. PR heads have no preview URL until issue #4 lands, which
  is why it does not run on `pull_request`.
- One comment per PR, edited in place — it finds its `<!-- proof-sheet -->`
  marker and rewrites that comment instead of adding a second one.
- **A check that could not run is never a pass.** No response, wrong status and
  "didn't run" all make the comment `✗` and the job red; the report is posted
  before the job fails, because a red job with no evidence is just a red job.
- No secrets, no service, no account: it uses the workflow's own `GITHUB_TOKEN`
  with `pull-requests: write` — comment on a PR conversation needs that, not
  `issues: write` (which the first merge run's 403 proved the hard way).

**Adding a check is a config edit, not a workflow edit.** The checks are in
[`proof-sheet.json`](proof-sheet.json):

```json
{ "name": "apex 200", "url": "{target}/", "expect_status": 200, "budget_s": 4 }
```

- `{target}` is the injected base (`https://brinwold.com`), `{host}` its bare
  host — that is how one config checks the live site and a preview.
- `expect_status` is required; `expect_location` makes it a redirect check;
  `budget_s` defaults to 4.
- Structural caps: **12 checks**, **28-character names** (longer wraps the
  column on a phone), no backticks or pipes in a name. Unknown JSON keys are a
  config error, not a typo that silently stops checking.
- Names stay in the order written — the report never moves failures to the top,
  because a row that changes position is a row you stop noticing.

Run it locally against anything:

```bash
python3 scripts/proof-sheet.py --config proof-sheet.json \
  --target https://brinwold.com --commit "$(git rev-parse --short HEAD)"
```

Exit `0` all passed, `1` anything failed, `2` the config is broken (nothing was
checked). `--out report.md --json results.json` write the comment body and the
machine-readable result. `python3 -m unittest tests.test_proof_sheet -v` covers
the renderer against the copy file plus the client against a real local socket.

Not wired yet, deliberately: PR-head targets (waiting on #4), the tier-2 browser
journey and screenshot frame (#46's out-of-scope list), and a cancelled-run
cleanup that can only be verified by actually cancelling a run.
