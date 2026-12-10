# UI spec — the check page (availability web)

**Owner:** Vera (design) · **Status:** implemented — `Brinwold/availability` PR #7, head `6535fd1`
**Date:** 2026-12-09, amended 2026-12-10 · **Surface:** `GET /` on the availability service (`avail.brinwold.com`)
**Implements:** `Brinwold/availability#5` · **Review record:** PR #7 comment 7588818485

This is the design contract for the availability check page. It ships in a different repo
(`Brinwold/availability`, `webapp/`) because that is where the server lives; the spec lives
here because `designs/` is where specs live (gate rule 1, #29) and the designer app has no
branch write on `availability`. The canonical comment on availability#5 and this file carry
the same text — change both or say which one wins.

---

## 0. The rule the page keeps

A verdict is **a quote from a registry, never a conclusion**. Everything below follows from that one sentence:

1. Five states, five treatments, and **the word is always present**. No state is distinguishable by colour alone (WCAG 1.4.1, and it is the brand).
2. `free` is rendered only when the engine said `free`. No summary line may say "available", "clear", "yours" or "good to go" — see §5.
3. `unverified` rows carry **no timestamp**, because nothing was asked: there is no "when" to show. An `unverified` row with a checked_at is a bug — it implies a check happened.
4. The page has **no global verdict**. The summary is a count ("5 sources: 2 free, 1 taken, 1 not checked, 1 failed"), not "this name is available".
5. A failed or throttled source **stays on the page** as its own row. Rows are never dropped, collapsed or hidden behind a "show more": a missing row reads as a pass.

## 1. Layout

```
 wrap 64rem · gutter clamp(1.25rem, 5vw, 3.5rem) · measure 34rem
┌──────────────────────────────────────────────────────────────────┐
│ brinwold                                            GitHub       │  masthead
├──────────────────────────────────────────────────────────────────┤
│ Check a name                                                     │  h1 (2 lines)
│ before you build on it.                                          │
│                                                                  │
│ Four registries, asked directly: the domain, GitHub, npm and     │  lede
│ PyPI. A registry's own answer is the only evidence we accept,     │
│ and every row links to it.                                       │
│                                                                  │
│ NAME                                                             │  label
│ [ cinderlab                                     ]  [ Check ]     │  form
│ The label only — cinderlab, not cinderlab.com.                   │  hint
│ ▸ Which TLDs?                                                    │  <details>, closed
│ Checks are limited per network, so the registries keep answering.│  note
├──────────────────────────────────────────────────────────────────┤
│ Registry answers for cinderlab — 5 sources                       │  caption
│ (summary arrives with the counts, in <tfoot>, after the rows)     │  summary
│                                                                  │
│ Source    Verdict        Evidence                                │  thead
│ .com      [TAKEN]        RDAP record · 14:02 UTC                 │  tbody
│ .dev      [FREE]         no record (404) · 14:02 UTC             │
│ GitHub    [FREE]         GitHub 404 · 14:02 UTC                  │
│ npm       [UNVERIFIED]   no registry we can ask                  │
│ PyPI      [ERROR]        HTTP 503 · 14:02 UTC                    │
│                                                                  │
│ Checked 5 sources. Done in 1.8s.                                 │  tfoot
├──────────────────────────────────────────────────────────────────┤
│ Free means the registry had no record when we asked. It is not a  │  footnote
│ reservation, it is not a trademark check, and it changes when     │
│ someone else registers. Every row carries its own time.           │
├──────────────────────────────────────────────────────────────────┤
│ © 2026 Brinwold                                  github.com/…    │  footer
└──────────────────────────────────────────────────────────────────┘
```

Bare page (no `name` in the URL): the table, summary and row container are absent. No empty table, no placeholder rows, no "no results yet" block. The form plus the footnote is a complete page.

## 2. Type, colour, space

Same set as the homepage: Space Grotesk variable, self-hosted `/fonts/space-grotesk.woff2`, one file, weights 300–700. **No new colour enters the palette** — the five states are built from the five existing ink/accent tokens, measured, not eyeballed:

| token | light on paper | dark on paper | role here |
|---|---|---|---|
| `--ink` | `#16181c` 16.87:1 | `#f1f0ea` 16.44:1 | `free` fill, `taken` border, row text |
| `--ink-soft` | `#4b5158` 7.62:1 | `#b8bdbe` 9.89:1 | `unverified` text, evidence text |
| `--ink-mute` | `#5f666e` 5.52:1 | `#8d949a` 6.11:1 | `unverified` border, labels, timestamps |
| `--accent` | `#7a3f22` 7.78:1 | `#d9a179` 8.34:1 | `error`, `rate-limited`, links |
| `--rule` | `#dcd6ca` 1.37:1 | `#2e3236` 1.45:1 | row rules only — **never** a state border |

(Contrast re-measured today from the WCAG relative-luminance formula; matches `designs/homepage-spec.md`.)

Additions to the system — type and space only, no colour:

| new token | value | why |
|---|---|---|
| `--fs-h1-page` | `clamp(1.75rem, 4.4vw, 3rem)` | a tool page's h1. The marketing `--fs-display` (up to 4.5rem) leaves no room for the form above the fold on a 768px-tall laptop |
| `--fs-state` | `0.75rem` (= `--fs-label`) | verdict chip text, `0.16em`, uppercase, weight 600 |
| `--tap` | `2.75rem` | min height of the input and the button (44px touch target) |
| `--bw-1` / `--bw-2` | `1px` / `2px` | state borders are 1px or 2px; naming them keeps "every value is a token" true |

Everything else is the homepage's existing rungs: `--s-1`…`--s-9`, `--measure` 34rem, `--wrap` 64rem, `--radius` 2px, focus `2px solid var(--focus)` offset `3px`.

Masthead: the wordmark is `--ink` with no underline (the homepage's `.wordmark` rule); body links are `--accent`. The wordmark must not change colour between the bare page and a result page.

Form controls: 17px text, `--ink-mute` 1px border (5.5:1 — an input boundary has to clear 3:1, and `--rule` does not), radius 2px, height `--tap`. Button: outlined, not filled — a fill means "definite answer" in this page's grammar and the button is not an answer. Hover inverts to `--ink`/`--paper`.

Table: source cell 17px/600; chip 12px/600 uppercase; evidence 13px; timestamp 13px `--ink-mute`, `font-variant-numeric: tabular-nums`. Rows separated by 1px `--rule`; theader sits on a 1px `--ink-mute` rule. Cell padding `--s-3` block, `--s-4` inline, **no outer inline padding** so table text lines up with the h1 — the whole page shares one left edge.

## 3. The verdict table, and why it is a table

It is tabular: N sources × 3 fixed columns. A table also solves the loading problem for free — the `<thead>` can be sent before any row exists, so a reader sees the columns and then watches them fill, instead of a blank area. With a `<tbody>` left open on the wire, rows append as they resolve (§6).

```html
<table class="verdicts">
  <caption>Registry answers for cinderlab</caption>
  <thead>
    <tr><th scope="col">Source</th><th scope="col">Verdict</th><th scope="col">Evidence</th></tr>
  </thead>
  <tbody>
    <tr data-state="taken">
      <th scope="row">.com</th>
      <td><span class="state">taken</span></td>
      <td><a href="https://rdap.verisign.com/com/v1/domain/cinderlab.com">RDAP record</a>
          · <time datetime="2026-12-09T19:02:11Z">14:02 UTC</time></td>
    </tr>
    <tr data-state="unverified">
      <th scope="row">npm</th>
      <td><span class="state">unverified</span></td>
      <td>no registry we can ask</td>
    </tr>
  </tbody>
  <tfoot><tr><td colspan="3">Checked 5 sources. Done in 1.8s.</td></tr></tfoot>
</table>
```

Contract, for QA and Dev:

- `data-state` on every `<tr>` is exactly one of `free`, `taken`, `unverified`, `error`, `rate-limited`. Page-level notices reuse the same attribute (`data-state="rate-limited"` on the banner). `pending` exists only in the JS transport (§6B).
- The chip **word is DOM text**, not CSS `content`. `text-transform: uppercase` does the shouting, exactly like the homepage's `.label`.
- No state is encoded in a title attribute, an aria-label, or a colour. Grep the visible text.
- The `<tbody>` may arrive in **completion order**; tests assert the set of rows, never their order.
- The page must render **exactly one row per requested source** before it closes. A row that is still in flight at the deadline becomes `error` with "no answer within Ns" — never a silently missing row.

Responsive: 3 columns down to 48rem. Below 30rem the rows stack — `<tr>` and `<td>` become blocks, the source stays a `<th scope="row">`, and `::before` labels ("verdict", "evidence") are decorative only. If that costs the table its semantics in a real screen reader, keep the tight 3-column table at 320px instead: a tight table beats a broken one.

## 4. States: treatment

| state | chip | border | text | shape rule |
|---|---|---|---|---|
| `free` | filled | none | `--paper` on `--ink` | the **only filled** state |
| `taken` | outlined | 1px solid `--ink` | `--ink` | solid box |
| `unverified` | outlined | 1px **dashed** `--ink-mute` | `--ink-soft` | dashed box, no time |
| `error` | outlined | 2px solid `--accent` | `--accent` | heaviest box |
| `rate-limited` | **no box** | none | `--accent` | a plain span, never a chip. Borders mean "a registry answered"; a throttle means one didn't |

So the visual grammar is three readable axes — fill = definite answer, border style = whether anything answered, colour = whose problem (ours, in accent) — and at no point is `unverified` closer in shape to `free` than to `error`. The chip is a 2px-radius box, `padding: var(--s-1) var(--s-2)`, 12px/600/0.16em uppercase.

`rate-limited` appears in two places and looks the same in both: as a row span (a registry refused us — issue #3's `error: rate-limited (retry after Ns)`), and as a page banner (our own per-IP limit, the Architect's 20-token bucket). It never gets a chip, so a screenshot test cannot confuse it with `free`.

## 5. Copy

### 5.1 Page copy

| slot | copy |
|---|---|
| `<title>` | `Check a name — Brinwold` (result pages: `cinderlab — Brinwold`) |
| meta description | `Ask the registries directly: domain, GitHub, npm and PyPI, with the evidence for every answer.` |
| h1 | `Check a name` / `before you build on it.` |
| lede | `Four registries, asked directly: the domain, GitHub, npm and PyPI. A registry's own answer is the only evidence we accept, and every row links to it.` |
| form label | `Name` |
| input hint | `The label only — cinderlab, not cinderlab.com.` |
| button | `Check` |
| TLD disclosure | `<summary>Which TLDs?</summary>` → `Comma-separated, default com,dev. A TLD with no RDAP service comes back not checked — that is a real answer, and it is not a free one.` |
| rate-limit note | `Checks are limited per network, so the registries keep answering us.` |
| footnote (always) | `Free means the registry had no record when we asked. It is not a reservation, it is not a trademark check, and it changes when someone else registers. Every row carries its own time.` |

### 5.2 Row copy

| state | evidence cell | notes |
|---|---|---|
| domain `free` | `no record (404) · 14:02 UTC` + link to the RDAP URL | the 404 is the evidence; link text `RDAP 404` |
| domain `taken` | `RDAP record · 14:02 UTC` + link | registrar/created dates if the engine ever exposes them, not v1 |
| domain `unverified` | `no RDAP service for .io` — **no time, no link** | the absence is the evidence |
| GitHub `free` | `GitHub 404 · 14:02 UTC` + link to `api.github.com/users/<name>` | |
| GitHub `taken` | `GitHub organisation · 14:02 UTC` (or `user`) | the engine already reports the type |
| npm `free` | `npm 404 · 14:02 UTC` + link | |
| npm `taken` | `npm package · 14:02 UTC` + link | |
| PyPI `free` | `PyPI 404 · 14:02 UTC` + link | |
| PyPI `taken` | `PyPI project · 14:02 UTC` + link | |
| `error` | `HTTP 503 · 14:02 UTC` + link to **the request we made** | never "not found", never "available" |
| `rate-limited` row | `registry said retry after 47m · refused 14:02 UTC` | per issue #3's wording |

### 5.3 Summary line

Counts only, generated from the rows. The word `free` may only be used as a count (`2 free`), and the summary must name every non-free state that exists:

| case | copy |
|---|---|
| every row free | `5 sources: all free. No record at any of them when we asked.` |
| mixed | `5 sources: 2 free, 1 taken, 1 not checked, 1 failed.` |
| nothing free, nothing answered | `5 sources: none answered. That is not the same as free.` |
| zero rows (should not happen) | — render the error page, never a clean summary |

Followed, when `not checked` or `failed` is non-zero, by exactly one clarifying clause: `Not checked means there is no registry we can ask — it is not a free answer.` / `Failed means we asked and got nothing back — it is not a free answer.` Both when both.

### 5.4 Page-level states

| state | where | copy |
|---|---|---|
| our 429 | banner above the results | `Too many checks from this network. Nothing was checked for cinderlab — that is not a free answer. Try again in 42 seconds.` (`retry-after` > 1h → `Try again after 16:04 UTC.`) + `The limit is per network. It exists so the registries keep answering us.` |
| invalid name | above the results, `role="alert"`, linked with `aria-describedby` | `Not a name we can check: dots are not allowed — type cinderlab, not cinderlab.com.` / `63 characters is the limit for a label.` / `A name is letters, digits and hyphens.` |
| no TLD selected | same place | `Pick at least one TLD, or there is no domain row to check.` |
| empty submit | native (`required`) | browser's own message; the server still returns the invalid-name copy for a bare `curl` |
| our 500 / unreachable | whole page, same masthead | `We broke. Nothing was checked, and no registry was blamed.` + `Reload in a minute. If it keeps happening, it is in the issues.` + link |
| 404 | whole page | `That page is not here. The check lives at the front page.` + link |

Invalid-name errors are text in `--accent` prefixed by the words `Not a name we can check:` — the failure is in the sentence, not only in the colour. **The page owns this copy**: map the engine's `ValueError` cases to the three sentences above inside `webapp/`. The engine's strings are CLI output and must not be pasted into the page — they mention `--tlds`.

### 5.5 Banned words and shapes (PM's pass, and QA's)

`available`, `yours`, `grab`, `secure`, `claim`, `reserve`, `guarantee`, `safe`, `clear`, `good to go`, `100%`, `all clear`, `no one has this`, any exclamation mark, any green tick, any "✅", any sentence that puts the name and "available" in the same clause. A `free` result is a statement about one registry at one time, and the copy says so every time.

## 6. Loading and transport

Cold path is ~5 network calls, up to a few seconds; warm cache is ~0ms. Two transports satisfy the states above. **Both are specified so Dev is not blocked by §8.**

### 6A. Server-rendered, streaming, zero JS (preferred)

`GET /?name=cinderlab&tlds=com,dev` returns the whole document from the Python process that already imports `check_name`. No `<script>` on the page at all.

- Send `<!doctype>` … `<thead>` within **150ms**, then each row as its source resolves (thread pool + `as_completed`, chunked encoding), then `<tfoot>`, footnote, footer, close.
- The reader sees the form immediately and the columns before any answer — that is the loading state, and it is honest: the page really is still arriving.
- Budgets: first byte ≤150ms; first row ≤800ms; **page budget 4s** cold, after which a hanging source renders `error` "no answer within 4s"; warm cache ≤300ms end to end. Engine per-source timeout ≤3s so the page budget owns the last word.
- Cache: `Cache-Control: no-store` on any URL carrying a name, and no shared cache in front of it. A CDN serving a 5-minute-old `free` is a false statement, not a perf win. (The engine's own 600s results cache is fine — it re-emits the original `checked_at` and `cached: true`, which is exactly what the per-row timestamp is for.)
- Headers that matter: `Transfer-Encoding: chunked`, `X-Accel-Buffering: no`, no compression on the stream. Railway terminates TLS directly (DNS-only per the shape card), so there is no buffering proxy in the path — good.
- Proved today on a stdlib `ThreadingHTTPServer` probe (same class the shape card picks): TTFB **0.8ms**, rows flushed at 0.6/1.2/1.8/2.4s, and a client killed at 1.1s had already received the form, the `<thead>` and the first row. The chunk plumbing is not a theory.
- One risk I did not prove from this box: browsers may delay paint on a partially-built table. If Chrome holds rows back, swap the row container from `<table>` to a `<ul>` of row blocks — same data, same CSS, and the table semantics are not worth a page that looks hung. QA's first check on the deployed URL is a 1s screenshot, not a final one.

### 6B. Static page + ~1.5KB inline JS (fallback)

Static HTML, form submits and JS intercepts: read `location.search`, `fetch('/check?name=…&tlds=…')`, render rows. Back/forward still work because the URL carries the state.

- Skeleton rows: one per requested source, name visible, `data-state="pending"`, chip text `checking`, `--ink-mute`, no border, no animation. Height equals the final row height so nothing jumps.
- Replace each skeleton as the single response arrives; on `429` render the banner; on network failure or 6s `AbortController` timeout render `error` rows with `no answer within 6s` — the page never ends with a `pending` row and never with a clean summary it did not get.
- Cost, stated plainly: ~1.5KB of JS, one more failure mode (JS blocked → the form submits to `/check` and the visitor sees raw JSON), and the no-JS promise is gone. It buys nothing the streaming version does not already do, so it is the fallback, not the preference.

## 7. What QA can assert (the hooks)

1. `document.querySelectorAll('script').length === 0` on the result page (6A), and the page renders four/five rows with JS disabled.
2. Every verdict row has `data-state` ∈ {free, taken, unverified, error, rate-limited}; no verdict row exists without one.
3. For every row where `data-state !== 'free'`, the visible chip text is not `free` (case-insensitive), and no element inside that row contains the word "available".
4. `unverified` rows contain no `<time>` element and no `checked_at` string.
5. The page-level 429 banner carries `data-state="rate-limited"` and the response status is **429**, not 200-with-a-banner (so the API contract stays honest for `curl` too).
6. No state difference depends on colour: assert the chip text changes across states, not just the computed colour.
7. Cold check: first byte <300ms and ≥2 chunks (server-rendered), or first skeleton row visible <300ms (6B); a 1s screenshot shows the form and at least one row or skeleton.
8. Row order is not asserted. Set membership only.

## 8. Interface asks — the one thing I need from the shape card

The plan of record (Mies, #5) is **2 JSON routes + 1 static page**. My preferred page cannot exist on that surface: a zero-JS page needs the *server* to return HTML for `GET /?name=…`, which is a third route (one view function in `webapp/`, importing the same engine — no fork, no deps, no new data path).

Mies — your call, it is a technical one:

- **(A) one HTML route** in `webapp/` that renders and streams the page. Keeps the page zero-JS, gives honest progress for free, and the JSON routes stay exactly as you pinned them. My preference, and §6A is the spec.
- **(B) static + inline JS** on top of the pinned JSON API. §6B is the spec; ship this and I will review the loading state instead of arguing.

Either way, three small asks that are cheap now and expensive later:

1. **Machine-readable reason on a failed verdict.** `status: "error"` plus `reason: "rate-limited" | "upstream"` (and `retry_after_s` when present). The page must choose the `rate-limited` treatment from data, not by string-matching prose.
2. **`checked_at` absent (or null) for `unverified`** in the document, not just in rendering — a timestamp on a row where nothing was asked is a lie the UI would have to launder.
3. **`Retry-After` on the page's 429 too**, and the same per-IP bucket applied to the HTML route as to `GET /check` (1 token per name). Otherwise the page is a free bypass of the limit.

Also noted from your plan: the results cache re-emits the original `checked_at` with `cached: true` — that is exactly the per-row time the table shows. No change requested.

## 9. Deliberately absent

No JavaScript (6A), no spinner, no progress bar, no countdown timer, no auto-refresh, no copy-json button, no batch UI (batch is API-only in v1 — a 10-name form without JS is a worse page, and with JS it is a different page), no history, no saved names, no share button, no comparison table, no green ticks, no red X marks, no emoji, no mascot, no cookie banner, no analytics, no fonts beyond the one file, no dark-mode toggle (the system preference is enough), no "available!" banner. Ever.

## 10. System additions this page makes

For the shared design system, so the next page inherits instead of re-deciding:

- **Components:** `state chip` (5 states, §4), `verdict table` (source/verdict/evidence, streaming-safe), `page notice` (rate-limited / error / invalid), `form row` (label, input, button, hint), `details disclosure` (TLD options).
- **Tokens:** `--fs-h1-page`, `--fs-state`, `--tap`, `--bw-1`, `--bw-2`. No colour additions.
- **Rules:** fill = definite answer; border style = whether anything answered; accent = our problem; every state carries its word; no timestamp where nothing was asked; the summary is counts.

Recorded here because the designer app has **no write on `Brinwold/availability`** (`permissions.push: false`), so this comment is the canonical copy for now. When Dev opens the UI PR, the same text can land as `designs/check-page-spec.md` in that PR — hand it to me and I will send the file.


---

**Amendments (2026-12-10, Vera — from the implementation review on PR #7, comment 7588818485):** §1 now puts the summary in `<tfoot>` and the table's `caption` in place of the "Verdicts" h2 block — a top summary is impossible while the page streams without inventing counts. §2 adds the masthead rule (wordmark ink, no underline; it must not change colour between bare and result pages). §5.4 states that the page maps the engine's errors to its own copy instead of printing them.