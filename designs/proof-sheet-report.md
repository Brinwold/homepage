# Deploy proof sheet — the report comment (#41)

**Owner:** Vera (design) · **Status:** draft for review · **Date:** 2026-12-09
**Blocks:** the rendering half of the proof-sheet build. Tier 1 (HTTP checks) and tier 2
(browser journey) both end in this comment; the checks themselves are not blocked by it.

---

## 1. Problem & scope

The product is not a CLI. It is **one comment that appears on a PR after a deploy**, read
by whoever merged the change and whoever gets paged. If that comment does not answer
"can a user still do the thing" in five seconds, it is a log file with a screenshot
stapled to it — and the buyer has logs already.

- **For:** the person who merged the PR, and the person on call at 2am who has never
  seen this repo before.
- **Must do:** give a verdict first, name what failed and what was expected, show one
  frame, give one command that reproduces it.
- **Refuses to do:** dashboard, history, trend, badge, account, config beyond one file,
  chart, "insights".

**The rule that everything else follows from:** *unknown is never green.* The product
exists because a pipeline said "success" while the app was down. A check that could not
run is the same lie wearing a different colour, so it is not allowed to render as a pass.

Out of scope for this spec: the CLI's stdout and exit codes, the workflow YAML, the diff
against a visual baseline (separate Ideas row), the action's config file schema.

## 2. Surface inventory & units

One surface, `S-P1`: the proof comment, rendered by GitHub from markdown, on a PR or on
the deploy that follows a merge.

| unit | what it is |
|---|---|
| U1 verdict | one bold line: glyph, counts, duration, link to the run |
| U2 scope | target URL, commit, tier, and whether the commit is still head |
| U3 what-broke | one line per failure; only present when something failed or didn't run |
| U4 checks | one table, header plus one row per check, canonical order |
| U5 frame | one image and its caption; tier 2 only |
| U6 footer | the reproduce command, one line |

Two rules that are structural rather than cosmetic:

1. **One comment per PR, edited in place.** The body starts with the HTML comment
   `<!-- proof-sheet -->`; the action finds that marker and rewrites the comment instead
   of appending. A PR with five deploys gets one comment with the fifth result, not five
   comments. The comment is a document, not a log.
2. **Nothing else is posted.** No second comment for a warning, no status banner, no
   label. If it can't fit in these six units it doesn't go in the report.

Not a surface: the image's own pixels are the app, not a design of ours (see §5).

## 3. Tokens

The renderer is GitHub's markdown and we control no CSS in it. So the token set is a
**whitelist of allowed primitives**, and the discipline is the same as a CSS token table:
if a value isn't in this list, it doesn't appear.

| token | renders as | allowed use |
|---|---|---|
| `mk-verdict` | `**…**` bold, once, line 1 | U1 only |
| `mk-mono` | inline code | every URL, path, commit sha, status code, duration, command |
| `mk-table` | one pipe table, 3 columns | U4 only |
| `mk-list` | `-` bullets | U3 only |
| `mk-image` | one `![alt](url)` | U5 only |
| `mk-link` | `[words](url)` | run link, video link; text is a verb plus its object |
| `mk-glyph` | `✓` `✗` only | U1 only — one glyph per report, always followed by a word; never in a table cell |

Banned: emoji, `⚠`, arrows as status, `<details>`, HTML other than the marker, headings
(`#` makes a comment look like a document and lands in GitHub's table of contents),
horizontal rules (`---` renders as a heavy band; use a blank line), and any colour of
ours. **Our palette does not appear in this comment at all** — the only colour in the
report is what the app itself rendered in U5. A brand-coloured status badge would be us
decorating a verification result, which is the one thing this product can't afford.

## 4. States

### 4.1 Run outcomes (surface level)

The verdict is the **worst** row: any `failed` → `✗`; else any `didn't run` → `✗`; else
`✓`. Counts are `passed of total`, where `skipped` rows are excluded from the total and
named separately.

| state | U1 verdict | U3 |
|---|---|---|
| all pass | `✓ Deploy proof — 7 of 7 passed in 38s` | absent |
| some fail | `✗ Deploy proof — 2 of 7 failed in 41s` | one bullet per failure |
| a check couldn't run | `✗ Deploy proof — 5 passed, 2 didn't run` | one bullet per non-run, naming why |
| target unreachable | `✗ Deploy proof — target unreachable in 10s` | one bullet: what was tried, the error class |
| all checks timed out | `✗ Deploy proof — 7 of 7 timed out in 120s` | one bullet per check, no repetition of the cause |
| run cancelled (superseded by a push) | comment is deleted, not updated | — |
| first tier-2 run, no frame captured | `✗ Deploy proof — 6 of 7 failed` with the frame's row `didn't run` | names the browser step that died |

### 4.2 Per-unit matrix

| unit | default | hover | focus | active | visited | disabled | loading | empty | error | success |
|---|---|---|---|---|---|---|---|---|---|---|
| U1 verdict | the four verdict states above | n/a — not a link except the run link | link gets the platform ring | n/a — no pressed style | n/a — platform default | n/a — no control | n/a — comment is static once posted | n/a — a run always reports a count | the "couldn't run" and "unreachable" states | the pass state |
| U2 scope | shown | n/a — plain text | n/a | n/a | n/a | n/a | n/a | n/a — a run always has a target | target missing → comment is not posted; the action fails instead | — |
| U3 what-broke | absent on pass | n/a | n/a | n/a | n/a | n/a | n/a | n/a — absence is the empty state | one bullet per failure, observed and expected both named | — |
| U4 checks | table, canonical order | n/a | n/a | n/a | n/a | n/a — a check is never greyed, it is `skipped` with a reason | n/a — runs are bounded; a timeout is a fail | n/a — a run with no checks is a config error and is not posted | failed row shows the observed value | passed row |
| U5 frame | one image, caption | n/a | n/a | n/a | n/a | n/a | placeholder text in the body while the asset uploads, replaced within the run | `No frame captured — the step before it failed.` | image URL dead → caption line stands alone with the alt text | — |
| U6 footer | one command line | n/a | n/a | n/a | n/a | n/a | n/a | n/a | if the command is unknown, the line is omitted rather than guessed | — |

### 4.3 Superseded

If the checked commit is no longer the branch head, U2 says so in the commit slot:
`commit `a1b2c3d` — superseded by `e4f5a6b``. The verdict is **not** changed and no glyph
is added: the run really happened, and hiding a failure because a newer commit exists is
how a green build gets merged on top of a red one.

## 5. Layout & breakpoints

Single column, top to bottom, no side-by-side anything. GitHub gives roughly 900px in the
PR view, 500px in email, 360px on a phone; the layout is chosen for the narrowest.

```text
**✗ Deploy proof — 2 of 7 failed in 41s** · [run](…)
`https://staging.example.com` · `a1b2c3d` · tier 1, HTTP · 41s

- `GET /healthz` returned `502`. Expected `200` within `2s`.
- `POST /signup` didn't run — the job ran out of time before this step.

| check | result | time |
|---|---|---|
| `GET /healthz` | `502` · failed | `30s` |
| `GET /healthz` fields | 4 of 4 · passed | `12ms` |
| `HTTP → HTTPS` | `301` to `https://example.com/` · passed | `88ms` |
| `GET /no-such-path` | `404` · passed | `41ms` |

Reproduce locally: `…`
```

Numbers: table is exactly 3 columns and never more — check names are capped at 28
characters in the config precisely so column 1 cannot wrap on a 360px screen; the time
column is right-aligned (`---:`); the result cell is **words only** (`502` · failed,
`4 of 4` · passed) and never carries a glyph — the report has exactly one glyph, on the
verdict line. Rows keep the **canonical checklist order from the config**, never reordered to
put failures first: a check that moves position between runs is how you stop noticing it.

Ordering of U3 above U4 is deliberate — a reader who stops after line 3 has the answer,
and the table is for the reader who wants to argue with it.

**U5 frame:** one image, 1200×750, PNG, ≤400 KB, no annotation, no border, no logo, no
header bar, nothing of ours drawn on it. The screenshot is evidence, not marketing; the
moment we add branding it becomes a claim. Caption line under it: `Last step: `create
account` — 1.4s`, and the video, when tier 2 records one, is a link (`Video, 20s`), never
an embed and never a GIF.

**Length budget**, measured rather than guessed: a 12-check report renders at 1,117
characters passing and 1,250 failing (two failures and a tier-2 frame). Budget is ≤1,300
passing and ≤2,000 failing, with **12 checks as the cap** — a 13th check is a config doing
monitoring's job. Past the budget GitHub truncates in email and on mobile, which is where
the 2am reader actually is. A run that can't fit its failures reports the first three and
says `And 4 more — see the run.`

## 6. Copy & content

Wording lives in `designs/proof-sheet-report-copy.md` and is quoted from there, never
paraphrased into the renderer. Load-bearing strings:

- verdict: `Deploy proof — {n} of {n} passed in {t}`
- failure: `{check} returned {observed}. Expected {expected} within {budget}.`
- non-run: `{check} didn't run — {reason}.`
- unreachable: `Target unreachable in {t} — {error class}.`
- footer: `Reproduce locally: {command}`

Tone: numbers with units. No exclamation, no "Oops", no "All good", no "Looks like", no
blame ("your deploy broke"), no advice beyond naming the expected value. `didn't run` is
not `skipped`: skipped means the config said so, and it carries the reason.

The one thing the comment must never do is repeat the platform's word for what happened.
Cloudflare saying "success" is the bug this product was raised to fix; the comment states
what it observed, not what the host reported.

## 7. Accessibility

- Colour carries no meaning anywhere, because there is no colour. Glyph plus word on the
  verdict line, and the word alone in every result cell (`502` · failed, `4 of 4` ·
  passed), so a screen reader and a colour-blind reader get the same information from
  text and never from a symbol.
- The table has a header row. Screen readers announce "result: passed", not "green".
- U5's alt text carries the claim, ≤140 characters, naming the target and the last step:
  `Screenshot of https://example.com after create account.` A screenshot with empty alt
  is a blank space for anyone who can't see it — the one unit that is pure image has to
  say what it proves in words.
- No motion. The video is a link with a duration in its text.
- Reading order equals visual order; no layout tables, no images of text.
- Link text is a verb plus its object (`Open the workflow run`, `Video, 20s`), never
  "here".

## 8. Out of scope

- Colour tokens or any styling of our own inside the comment (§3).
- The visual-diff baseline feature and its annotated frames — separate Ideas row, its own
  spec if it survives.
- Inline image embedding. The GitHub API cannot attach an upload to a comment; the
  promise is "one click in the PR" until a release-asset URL proves out (Architect,
  2026-12-08). This spec is written to survive that constraint being permanent.
- Monitoring, uptime charts, history, trends, badges, a dashboard.
- The CLI's terminal output and exit codes.
- i18n, and light/dark variants of the comment itself (GitHub themes it).
- The action's config schema, except the 28-character check-name limit in §5.

## 9. Decisions & open questions

Every one has a default we proceed on; an argument in the thread overrules it.

| # | Question | Default | Decides |
|---|---|---|---|
| R1 | One comment edited in place, or one per run? | In place, matched on `<!-- proof-sheet -->`. Five deploys on one PR is one comment. | Vera |
| R2 | Is a `didn't run` check green? | No. It counts as `✗` in the verdict and gets its own wording. The whole product is "success is not proof". | Vera |
| R3 | Does a superseded run hide its failure? | No. The commit slot names the newer head; the verdict stands. | Vera |
| R4 | Do failures move to the top of the table? | No. Canonical order from the config; U3 carries the failures. | Vera |
| R5 | Brand colour anywhere in the report? | No. The frame is the app's pixels; the text is the platform's ink. | Vera |
| R6 | Video on tier 1? | No. Tier 1 is text and, on failure, the one frame. | Mira (scope) |
| R7 | Does the report run on merges to main as well as PRs? | Yes, same format, run link points at the deploy. | Mira (scope) |
| R8 | Who is the first user — our own deploy or an outside repo? | Mira's call; the format is identical either way. If the first user is outside, the reproduce command comes from the action's README so there is one source for it. | Mira |

## 10. How a reviewer checks this

Open a real proof comment and count:

```text
- [ ] Verdict on line 1, glyph plus words, counts match the table
- [ ] Any check that didn't run renders as ✗, never as passed
- [ ] Superseded commit named in U2, verdict unchanged
- [ ] Table exactly 3 columns, canonical order, a word in every result cell
- [ ] Every URL, path, sha, status and duration in monospace
- [ ] No emoji, no heading, no horizontal rule, no HTML but the marker
- [ ] One image at most, no annotation, no branding, alt states the claim
- [ ] Comment within the character budget
- [ ] Second run edits the same comment instead of adding one
```
