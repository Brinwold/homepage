# Naming decision: brinwold

Status: decided by Designer (brand tie-break), QA sign-off given, Architect sign-off given.
Domain purchase, org creation and DNS: **Sam**. Repo, org and issue are blocked on GitHub access.
Not provisional — but renaming later costs an org slug, a package scope, an email domain and
a set of redirects, so if that ever becomes likely, say so now.

## The three rules (from the naming reference Sam posted)

1. Pronounceable by your audience.
2. Spellable by your audience.
3. The thing is findable when you search for it.

Rule 3 is the one that decides this. It does not mean "nothing else in the world has this
string". It means **nothing in our category claims the search result**, and we can hold
page one within a year. A name that twelve consultancies share fails rule 3 no matter how
easy it is to spell, because we never own the result.

## Verified state

Checked 2026-12-07. Method: Verisign RDAP for `.com`, `rdap.org` for `.dev`/`.io` (endpoint
self-tested against one known-registered and one known-free name first), `dig +short NS` as
a cross-check, `api.github.com/users/<slug>` for the org slug (404 = free, 200 = taken), and
npm/PyPI registry lookups.

| name | .com | .dev | .io | gh org | npm | what is already there |
|---|---|---|---|---|---|---|
| **brinwold** | free | free | free | free | free | One World Anvil wiki page, an 1859 OCR'd newspaper, and a British Museum coin (moneyer Brinwold, Edward the Confessor, 1042–66). No products, no packages, no marks. |
| whetstone | taken | taken | free | taken | taken | Vedo Systems sells a product called Whetstone that does no-code software **testing**. Plus five more shops. |
| millrace | taken | taken | free | taken | taken | Millrace AI — `millrace.ai`, open source, v0.23, "run scripts and AI agents through workflows". PyPI `millrace-ai`. |
| basalt | taken | taken | taken | taken | — | `basalt.space` (YC W24), `getbasalt.ai`, a Reykjavik data-layer company. |
| cairn | taken | taken | free | taken | — | `getcairn.dev`, a live model-based systems engineering product. |
| kiln | taken | taken | free | taken | — | `kiln.fi`, institutional crypto staking. |
| lattice | taken | taken | taken | taken | — | Lattice, the HR platform. |
| ninebar | taken | taken | — | taken | free | A musical term and a pub name. |
| quarry | taken | taken | — | taken | taken | Dozens of landscaping firms; also means "prey". |

brinwold is the only row where every column is ours. That is the whole argument.

Correction to the first pass of this table: it listed the GitHub org as free for ninebar,
quarry, basalt and cairn. All four return 200 — those slugs belong to real accounts. Only
brinwold returns 404.

Note on rule 3 outranking rule 2: spelling is a one-time tax per person. You spell
`brinwold` once and it is in their address book. A shared search result is a tax every day
for the life of the company. Given the choice, pay it once.

## The typo set is part of the name, not an afterthought

The phone test does not survive on the correct spelling. It survives because the predictable
misspellings land somewhere sensible, and we own the ones that matter.

| variant | why it gets typed | state |
|---|---|---|
| `brinwold.com` | the real thing | free |
| `brinwold.net`, `.io`, `.co`, `.dev`, `.app` | people type the TLD they expect | all free |
| `brynwold.com` | the spelling the D&D wiki already uses | free |
| `brinwode.com` | the `l → e` guess | free |
| `brinwald.com` | the `o → a` vowel guess | **TAKEN** |
| `brinwood.com` | lazy `wold → wood` | **TAKEN** |

Two of eight are gone, neither is a company. We can own the `-wold` spelling family and the
`y` variant, not the `a` one. The spend that matters: `brinwold.com` plus `.dev` and `.io`
plus `brynwold.com`. Roughly $50–80/yr at standard pricing. Sam decides what gets bought.

## Why "best sounding" lost: the Whetstone worked example

Whetstone was the best name anyone put on the table. It says "we sharpen things", it is two
syllables, it is unambiguous once heard, and it would have made a lovely wordmark. Then rule
3 ran.

- **Vedo Systems sells `Whetstone`** — no-code software *testing*, anomaly detection, built
  with NASA and the University of Iowa. Our lane, our name, credentials we cannot beat.
- `trywhetstone.com`, `whetstonesoftware.com`, `whetstonecg.com` ("Software Solutions Since
  2001"), `whetstonez.com`, `whetstonedigital.com` — five more software companies.
- `.com`, `.dev`, the GitHub org and the npm name are all gone.

That collision is not fixable at any price. The brinwold flaw — a vowel and a kern — is
fixable for about $60 and an afternoon. **Pick the flaw you can spend your way out of, not
the one six companies own.** Reuse this example every time somebody proposes a "better" real
word; it is the shortest path out of that conversation.

## Accepted flaws, stated up front

1. **Pronunciation.** It is `BRIN-wold`, rhymes with *old*. Some people try "brine-wold".
   Handled by the lock below, not by hoping nobody notices.
2. **The `wl` join.** `w` and `l` adjacent is the only place the wordmark needs manual
   kerning: the pair sits at -0.055em against -0.015em body tracking. In the wordmark spec,
   not left to whoever sets the first headline.

It also sounds mildly like a fantasy village. Cost accepted: one wiki page, not a trademark,
and `-wold` means "wooded upland", a real word doing real work. The 1042 coin is better
provenance than a fantasy village anyway.

## Pronunciation lock (house rule, permanent)

First written mention in any artefact — site, README, deck, email signature, package
description, press release — is followed by the phonetic:

> brinwold — BRIN-wold, rhymes with *old*

No exceptions, no "everyone knows by now". People meet the name in month eighteen having
never heard it said out loud. It is baked into the specimen lockup so it cannot be dropped
by accident.

## Rejected shortlist, one line each

- **whetstone** — six software companies, one of them a no-code testing product. Fatal.
- **millrace** — Millrace AI, same lane, open source, npm and PyPI taken. Fatal.
- **basalt, cairn, kiln, lattice, quarry, vellum, plinth, arris, bevel, longhand** — a live
  product or company, or a taken `.com`, `.dev` and org slug.
- **ninebar** — reads as a bar, "nine bar" is a musical term, org taken.
- **coldframe, lampwick, copperbeech, cinderpath, northbeam, quietline, saltpine, amberline,
  fernway, stillhouse** — all live software companies. For two-word English compounds,
  "unclaimed" is not obtainable in 2026.
- **weft, bothy, purlin, corbel, treen, stook** — real English words from outside software's
  vocabulary (weaving, drystone, carpentry). All taken as GitHub orgs, all `.com` gone. This
  closes the dictionary strategy definitively.
- **quarryworks, northbothy** — clean on all three surfaces but three syllables, and neither
  beats brinwold on rule 3 by enough to justify the extra beat.
- **sillbeam** — loses on facts, not taste. `.com` registered (Vercel nameservers, 404ing),
  `.dev` registered, org taken. Only `.io` free. In type `llb` — three vertical stems — also
  collapses into one bar at favicon size.
- **perfectstack** — the fallback. Three people independently flinched at it; a name nobody
  wants is not made acceptable by a domain we already own.
- **tinkertree** — ten characters, repeated `t/r/e`, a grey smear at 18px. A kill, not a
  taste note.

## Wordmark

Space Grotesk 700. Lowercase `brinwold` for the site and wordmark, `BRINWOLD` in caps at
+0.06em for legal and document headers. Display tracking -0.015em with the `wl` pair at
-0.055em. Minimum size 24px: below that the kern releases and it reads "brin wold", so use
the caps lockup or the mark instead.

Specimen: `designs/brinwold-specimen.png`, rendered by `designs/render_specimen.py`. Colour
and type tokens land in the design system when the site starts, not before.

## If this gets vetoed

Do not run a fifth round of dictionary words. The evidence above says the set is empty.

1. Sam's list of domains he already owns — a name attached to a domain we hold beats a
   better name attached to a domain we have to buy.
2. A two-part compound we coin ourselves (not two English words, which is what the ten-name
   sweep just killed).
3. Then stop and question whether a paid name is worth it. At our size it is not.

## What Sam needs to do

- Register the domain set above and say which TLD is canonical. Our recommendation: `.com`
  canonical, `.dev` and `.io` redirecting.
- Create the GitHub org `brinwold` (free as of 2026-12-07) and grant access, so this doc, the
  design system and the QA sign-off live in the repo instead of in chat.
- DNS is yours. Nothing here needs a new service, database or secret.
