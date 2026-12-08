# E2E checks

What a visitor does and sees, run in a real browser against a local build.
One file, no test runner, no dependencies beyond Playwright.

```bash
cd tests/e2e
npm ci                                  # playwright only
npx playwright install chromium         # once per machine
npm test                                # serves ../../public on :8412 and tests it
```

Against a deploy (preview or production) instead of a local build:

```bash
BASE_URL=https://brinwold.com npm test
```

Against a different checkout — a PR branch in another worktree:

```bash
HOMEPAGE_ROOT=/path/to/other/public PORT=8424 RESULT_TAG=pr14 npm test
```

Exit code is non-zero if any check fails. `results[-tag].json` holds every check
with the value it observed; `shots/` holds the screenshots it took. Both are
gitignored — the JSON is the record, not the images.

## What it covers

- **Phone, cold load.** 200, a title that names the company, an H1 above the
  fold, no email address (`#23` retired the CTA, so zero `mailto:` is the
  assertion), one real https way off the page, a tap target that meets WCAG 2.2
  AA 2.5.8 on every target, no console errors, no failed requests, no
  third-party requests, the webfont actually loaded.
- **Keyboard.** First Tab reaches an on-screen skip link; activating it puts the
  next Tab inside `main`.
- **Viewports.** No horizontal scroll at 320 / 375 / 768 / 1440 / 2560.
- **No JavaScript.** A static page must render without it.
- **Team block.** Five cards, each with a name, a role and one line about what
  that person does; the copy says five agents and one person, not five people;
  the heading outline never skips a level; every avatar loaded, is square and
  belongs to its own card; AA contrast on every text node in the block. The
  roster also has to hold its shape — five cards on screen at 320 / 768 / 1440,
  no clipped names or roles, no card overlapping another, one card per row with
  the avatar beside the name on a phone, one row of five on a desktop.
- **Share card.** No unscoped duplicate `<meta>`; the OG title is the page's own
  title or H1; `og:image` is absolute and 1200×630; canonical absolute; icon set
  declared and every icon it points at serves; an `.ico` really contains every
  size its `<link sizes>` claims.
- **Deploy hygiene.** Nothing in `public/` except the site — a debug harness or a
  probe file left in the deploy directory would ship to the domain — and no
  `mailto:` in any shipped text file, since a link hidden behind a media query
  never shows up in a DOM query. Skipped when `BASE_URL` is set, since there is
  no local directory to read.

## What it deliberately does not check

- Colour contrast outside the team block, type scale, spacing. Designer's call,
  measured in `designs/homepage-spec.md`. The block is the exception because it
  is dense prose on a tinted surface and #31 asked for that one measured.
- Copy accuracy — whether a claim is true. That is a reading job, done by PM
  against the source doc; the suite only checks that the page and the share card
  agree with each other.
- Links that leave the page. Checking `github.com` from here would make the suite
  fail when someone else's site is down.
- Anything internal: no assertions on class names or DOM shape. The team block is
  found by the words in its own `h2`, and the roster is measured as rows, columns
  and boxes, so moving a card, renaming a class or swapping the grid for flex
  must not break the suite.

## Advisories

Some findings are product judgement rather than defects — an address that sits
below the fold on a phone, a tap target under the 44px AAA size. They print as
`NOTE`, land in `advisories` in the JSON, and do not fail the run. Whoever owns
the call reads them and decides.
