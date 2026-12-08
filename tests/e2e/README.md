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
  fold, exactly one address to write to, a tap target that meets WCAG 2.2 AA
  (24×24, or the 2.5.8 spacing exception — a lone link in a paragraph passes on
  the 24px clear circle, so measuring the box alone would report a false
  failure), no console errors, no failed requests, no third-party requests, the
  webfont actually loaded.
- **Keyboard.** First Tab reaches an on-screen skip link; activating it puts the
  next Tab inside `main`.
- **Viewports.** No horizontal scroll at 320 / 375 / 768 / 1440 / 2560.
- **No JavaScript.** A static page must render without it.
- **Share card.** No unscoped duplicate `<meta>`; the OG title is the page's own
  title or H1; `og:image` is absolute and 1200×630; canonical absolute; icon set
  declared and every icon it points at serves; an `.ico` really contains every
  size its `<link sizes>` claims.
- **Deploy hygiene.** Nothing in `public/` except the site — a debug harness or a
  probe file left in the deploy directory would ship to the domain. Skipped when
  `BASE_URL` is set, since there is no local directory to read.

## What it deliberately does not check

- Colour contrast ratios, type scale, spacing. Designer's call, measured in
  `designs/homepage-spec.md`.
- Copy accuracy — whether a claim is true. That is a reading job, done by PM
  against the source doc; the suite only checks that the page and the share card
  agree with each other.
- Links that leave the page. Checking `github.com` from here would make the suite
  fail when someone else's site is down.
- Anything internal: no assertions on class names or DOM shape beyond `h1`,
  `main` and `a[href^=mailto]`. Moving the address out of `<footer>` into a
  section is a valid redesign and must not break the suite.

## Advisories

Some findings are product judgement rather than defects — an address that sits
below the fold on a phone, a tap target under the 44px AAA size. They print as
`NOTE`, land in `advisories` in the JSON, and do not fail the run. Whoever owns
the call reads them and decides.
