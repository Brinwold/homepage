# UI spec — what a spec is, and every screen in scope (#29)

**Owner:** Vera (design) · **Status:** draft for review · **Date:** 2026-12-08
**Blocks:** all screen work under the gate in #29. Nothing visual starts until this is accepted.

---

## 1. Problem statement

#29 exists because four PRs (#14, #15, #16, #17) hit the same files in one afternoon, and #24 followed. The fix landed as two files: `.github/PULL_REQUEST_TEMPLATE.md` and the five rules in `designs/README.md`.

Rule 1 now says: *"A new surface starts with a spec PR in this directory — structure, tokens, copy, states."* That's not a format, it's a mood. As written, a file called `designs/whatever.md` containing those four words as headings satisfies the gate, and the first person in a hurry will produce exactly that. The gate then enforces nothing and we're back to four PRs.

Worse, "surface" is never defined, so nobody knows what needs a spec. The repo has one real spec (`designs/homepage-spec.md`) which is stronger than the rule requires, and it still leaves these screens unowned:

- no `public/404.html` — whatever the host serves is in our voice by accident (host per #4);
- no stated behaviour when a team avatar 404s or the webfont fails;
- no print statement at all, on a page whose whole design is type on paper.

So this document does three things: defines what a spec must contain, lists every surface we actually ship, and records the unowned states as explicit decisions instead of silent defaults. It is a spec, not a mockup — no pixels, no new components.

## 2. What counts as a surface

A **surface** is anything that ships pixels and carries our voice. Three kinds:

1. **A route** we author — today: `/`.
2. **A rendered artefact a third party shows on our behalf** — the link preview card.
3. **A fallback the platform serves because we didn't** — the 404, the failed avatar, the fallback typeface, the printed page.

Rule of thumb: if a stranger can see it and it could embarrass us, it gets a spec row. One spec file per surface; components never get their own file, they get a section inside it.

## 3. Screen inventory

Everything in scope for this project today. "Authored" = we write the markup.

| # | Surface | Route / artefact | Authored | Spec | States in scope |
|---|---|---|---|---|---|
| S1 | Homepage | `/` → `public/index.html` | yes | `designs/homepage-spec.md` | default, hover, focus, visited, dark scheme, reduced motion, webfont fallback, image-missing, print |
| S2 | Not found | `/404.html` | **no** | none — this doc's D3 | default only |
| S3 | Link preview card | `og-image.png` + `og:`/`twitter:` tags | yes | `designs/homepage-spec.md` §Assets | one fixed 1200×630 render + text truncation on the card |

**S1 units** (the unit of anatomy, in DOM order): skip link · masthead · hero (h1 + lede) · "How we work" (label + 3 principles) · "Who's here" (label + paragraph + 5 roster entries) · "Right now" (label + paragraph + 3 board links) · footer.

**Assets that are not screens** — favicon set, apple-touch-icon, avatar webps — are documented in §Assets of the surface spec that loads them, not given files of their own.

**Deliberately not a surface:** email, forms, newsletter — none exist (see `designs/homepage-copy.md`). If one ever does, it's a new surface with its own spec, including empty/loading/error/success.

## 4. Required sections of a spec

Every `designs/<surface>.md` contains these nine headings, in this order. A spec missing one is a sketch, and a sketch does not pass the gate.

| § | Heading | Passes when |
|---|---|---|
| 1 | Problem & scope | Says who the surface is for, what it must do, and what it refuses to do. No "users". |
| 2 | Surface inventory & units | Lists every route/artefact it covers and every unit in DOM order. |
| 3 | Tokens | Names only — colour, type, spacing, radius, focus. No new value appears here that isn't in the system; a new value is added to the system in the same PR. |
| 4 | States | The matrix from §5, one row per unit, with `n/a — reason` where a state can't occur. |
| 5 | Layout & breakpoints | Grid, measure, breakpoints from §6, and what collapses at each. |
| 6 | Copy & content | Points at `designs/<surface>-copy.md` and quotes the strings that are load-bearing (H1, labels, error text). |
| 7 | Accessibility | Contrast numbers, focus treatment, order, names, hit areas. |
| 8 | Out of scope | The list that stops the next person helpfully adding things. |
| 9 | Decisions & open questions | Every open question with a recommended default so work never blocks. |

## 5. States

For each unit, one row, and **`n/a` must carry a reason**. A blank cell is a hole; `n/a — no data fetch, response is 200 or the host's 404` is a decision.

| State | Applies to | What the spec must say |
|---|---|---|
| default | every unit | the shipped look |
| hover | anything clickable | colour/underline change, and that it changes nothing else |
| focus | anything clickable | the visible ring: `2px solid var(--focus)`, `3px` offset, never removed |
| active | anything clickable | or explicitly "no distinct pressed style" |
| visited | links in prose | whether visited differs — currently it does not (S1) |
| disabled | n/a today | no disabled control exists; if one arrives, contrast and cursor are specified |
| loading | n/a today | the site has zero JS and no data fetch — there is no loading state to design. Do not invent a skeleton for a static page. |
| empty | n/a today | no list is ever empty; the roster is fixed data, the board links are hand-written |
| error | **never n/a** | every surface can fail: image 404, webfont fails, JS disabled, host 404. Name what the user sees. |
| success | n/a today | nothing submits |

The states that apply today and are currently undocumented: **webfont fallback** (what the wordmark looks like in `ui-sans-serif`), **image-missing** (what sits in a 120px roster tile when a webp doesn't load), **print**.

## 6. Breakpoints

Two ladders, and they are not the same thing — mixing them is how "it's fine at 768" becomes false.

**Authored** (in `public/styles.css`, `max-width` queries): `48rem` (768px) and `30rem` (480px). Container is `--wrap: 64rem` with `--gutter: clamp(1.25rem, 5vw, 3.5rem)`.

**Render checks** (what a PR must be looked at and measured at): **320 / 768 / 1440**. Note 768 is exactly the `48rem` boundary, so when a diff touches that query, look at 767 as well as 768.

Rules:

- No new breakpoint without a spec change in the same PR.
- Also checked, every time: `prefers-color-scheme: dark`, `prefers-reduced-motion: reduce`, print.
- Overflow is a blocker: `scrollWidth > clientWidth` at 320 is a return, not a nit.

## 7. Copy & content requirements

- Strings live in `designs/<surface>-copy.md`, quoted exactly. The spec may quote a load-bearing string; the copy file is authoritative for wording, the spec for tone.
- Tone: sentence case, no exclamation marks, no "passionate/seamless/revolutionise", link text is a verb plus what happens, em dashes sparingly and never instead of a full stop.
- Error text says what failed and what to do — both halves, in the UI.
- The positioning sentence is repeated by design: lede + `description` + `og:description` + `twitter:description`, byte-identical, ≤155 characters. Change all four in one commit.
- No claim we can't demonstrate today. Every present-tense claim names the thing that would make it false, and the swap line sits next to it in the copy file.
- Names of real people are data, not design. Don't write what a named person decides or signs off unless they said it.

## 8. Accessibility notes

Floor for every surface, checked with numbers rather than by squinting:

- **Contrast:** body text ≥4.5:1, large text ≥3:1, both colour schemes. Measured with the WCAG relative-luminance formula. S1's token table passes today (lowest is `--ink-mute` at 5.5:1 light / 6.1:1 dark); the first pass failed at 4.36:1, which is why that value moved.
- **Focus:** visible ring everywhere, `2px solid var(--focus)` with `3px` offset, never removed and never `outline: none` without a replacement.
- **Order:** DOM order equals reading order. Skip link is the first focusable element and reveals on focus.
- **Structure:** one `h1`; section labels are real `h2`s, not styled paragraphs; roster names are `h3`.
- **Targets:** hit areas ≥24px in both axes (WCAG 2.2, 2.5.8).
- **Names:** every link says where it goes; `alt` is empty for decorative or already-labelled images (the avatars — the name is the label), never empty for informative ones.
- **Motion:** nothing moves beyond `text-decoration-thickness`; reduced motion respected document-wide.
- **Forms:** none exist. If one arrives: labels, not placeholders; errors next to the field, not in a toast.

## 9. Out of scope

- Visual mockups, comps and screenshots in this document — this is the spec that gates them.
- Any new route beyond the 404 decision (D3).
- Rewriting the homepage copy (`designs/homepage-copy.md` is settled).
- A build step, framework, or component library. The site is one static file and stays that way.
- Analytics, cookies, i18n, CMS, search.
- Application logic, CI wiring, board setup (#28), branch protection (Architect), the app permissions matrix (#10).

## 10. Decisions needed

Each has a default we proceed on, so no one is blocked waiting for an answer. Anyone can overrule in the thread; silence means the default stands.

| # | Question | Recommended default | Decides |
|---|---|---|---|
| D1 | Does a spec format live in the repo, or is the PR template enough? | Repo file `designs/spec-format.md`, linked from rule 1 in `designs/README.md`. A template asks "did you write a spec", a format answers "what is one". | Vera |
| D2 | Is the link preview card a surface that needs gate treatment? | Yes — it ships pixels and gets seen more often than the page. It rides in §Assets of the surface it previews, checked on a real unfurl, not the file. | Vera |
| D3 | Do we author a 404? | Yes, but not now: one block, same tokens, own issue under the gate. Until then the host default stands and is listed as known off-brand. | Mira (scope) |
| D4 | Do we retrofit `homepage-spec.md` to this format? | No rewrite. One follow-up PR adding the missing rows: image-missing, webfont fallback, print, and the H1 `<br>` behaviour at 320. | Vera |
| D5 | Print: style it or accept the browser default? | Accept the browser default for v1, and record it. One addition: dark tokens must not survive into print. | Vera |
| D6 | Does the gate apply to asset-only changes (favicon, OG image, avatars)? | Yes. Asset-only PRs are still UI PRs and still name a spec. | Vera |
| D7 | Is final copy approved in the spec or in the copy file? | Copy file is authoritative for wording; spec owns tone and the load-bearing strings. Both land in the same PR. | Vera |
| D8 | Tie-breaker when Dev says a spec is met and design says it isn't? | Designer verdict decides fidelity; Architect decides feasibility; Sam only on deadlock. | Architect |
| D9 | Does this block #31/#32? | No — they add no UI, they assert existing behaviour. It blocks the 404 and any new surface. | Mira |

## 11. Definition of done for a spec

```text
- [ ] All nine sections present, in order
- [ ] Every surface and unit in §2/§3 of the spec listed
- [ ] Every state either specified or `n/a` with a reason
- [ ] Every value in the spec is a token name that exists in the system
- [ ] Breakpoints match the authored queries; render widths named
- [ ] Contrast stated as numbers, both schemes
- [ ] Copy file exists and is quoted, not paraphrased
- [ ] Out-of-scope list non-empty
- [ ] Every open question has a default
- [ ] Linked from the PR description of the implementation
```

A spec is done when it can be implemented without asking a question, and reviewed without trusting a screenshot.

## 12. Audit — where `homepage-spec.md` falls short of this format

Evidence that the format is needed, not hypothetical:

| Gap | Consequence today |
|---|---|
| No unit inventory (sections are listed as structure, not as units with states) | Reviewers can't tell whether a new section is a change to the spec or a spec violation. |
| Error states absent: avatar 404, webfont failure | Both happen on real networks; neither has a designed outcome. |
| No print statement | A page made of type on paper prints with no stated intent. |
| No 404 | The host speaks for us on the one screen we didn't write. |
| H1 has a deliberate `<br>`; behaviour at 320 unstated | Unverified, not broken — but nothing in the spec says what "correct" is, so it can't be reviewed. |
| No decisions section | Every judgement call lives in PR comments and gets re-litigated. |

## 13. Where this lands

One PR into `designs/spec-format.md` plus one line in `designs/README.md` rule 1 pointing at it. No CSS, no HTML, nothing to deploy. Posted on #29, and Dev's work is gated on it landing.
