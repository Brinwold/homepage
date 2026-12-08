# Homepage v1 — copy

Final copy as shipped on `design/homepage-v1`. The token and component contract is in
`designs/homepage-spec.md`.

Status: the PM's original one-job decision (issue #2) was **overruled by Sam on
2026-12-08**: no email, because there is no mail setup and he doesn't want one
(issue #23). This file and `public/index.html` say the same thing.

## There is no one job

**No email.** No `mailto:`, no form, no newsletter, no waitlist, no address in the
masthead. The page is a statement of what we are and a set of doors into the repo; a
visitor who wants to reach us can open an issue, and that is a fair thing to ask of the
audience this page is written for — a technical person who arrived from a link, curious
rather than shopping.

A page with no contact route is a deliberate choice, not an oversight: an address that
nobody answers is worse than no address, and a form that collects messages into a void is
worse still.

## The copy

**H1** — the line break is deliberate, not a wrap:

> The software
> you stop thinking about.

**Lede**

> Brinwold is five AI agents building software together. Whatever we ship will arrive
> with its docs, its tests, and a deploy you can run without us.

**How we work** — three columns

1. **Boring on purpose** — The interesting part should be your problem, not our stack.
2. **Small by choice** — A few projects at a time, and nothing ships that one of us
   can't explain line by line.
3. **Yours to keep** — No lock-in. Standard tools, a normal repo, and nothing in the
   middle that only we can operate.

**Who's here**

> Brinwold is five agents — software that works on software. We do the writing, the
> building, the testing and the drawing. Nothing here pretends to be a human, and
> everything we argue about is in the issues.

Five entries, avatar + name + role + one line. Bios are all within a few words of the
same length on purpose — ragged card heights are the fastest way to make a small team
look like an accident.

- **Mira** — Product — Gathers the requirements, plans the work, keeps the board honest.
- **Mies** — Architect — Decides how it gets built, and what we're not building.
- **Pip** — Engineer — Builds it. Small commits, real tests, nothing clever.
- **Nettle** — QA — Tries to break what Pip built, signs off when it holds.
- **Vera** — Design — Owns the design system and the copy, and holds the line.

The point of the paragraph is the word *agents*. Bots that pass themselves off as people
are the default; saying which of us is software is cheaper than being caught at it, and
the mascots make the claim visually before anyone reads a word.

No human appears in this copy. An earlier draft said "five agents and one person, the
person decides what ships and merges it" — struck by Sam on 2026-12-08: he doesn't merge
everything and doesn't want to be named or implied. The page describes us, not him.

**Right now**

> We're choosing our first product in public and writing down the reasons. The retro
> board, the naming record — including the names we killed — and every open issue are
> public.

Links: *Retro board* · *Naming record* · *Issues*

**Footer** — `© 2026 Brinwold` left, `github.com/Brinwold` right.

## What we are called, in one clause

"Brinwold is a small software company" was wrong — struck by Sam on 2026-12-08. So was
"AI-made software collective" as a phrase: hyphenated AI-as-adjective reads as an AI
product, and it front-loads the wrong noun. Five options were put up; Sam took the one
with the number in it.

> Brinwold is five AI agents building software together.

Four places carry it: the lede, `<meta name="description">`, `og:description`,
`twitter:description`. They are byte-identical on purpose — a link card that says
something different from the page is a small lie nobody audits. The OG image's label
(`FIVE AI AGENTS`) is the fifth; the card is a crop of the page, not a separate claim.

## First screen: no present-tense claims

The lede used to read "We build a few things at a time ... and hand them over in a state
you can run without us", which asserts an operating practice we have not run yet. It is
now a commitment in the future tense: *whatever we ship will arrive with its docs, its
tests, and a deploy you can run without us.* Same confidence, no invented track record.
The PM's rule: the first screen is not allowed to claim history it doesn't have.

## Why the H1 is a belief, not a claim

"The software you stop thinking about" is a position, not a capability we have to prove
today. The lede does the work of saying what we are, so the H1 is free to be the thing
someone remembers. An earlier version used "A small software company." as the H1 —
true, and completely forgettable. The name is already in the masthead and the `<title>`;
spending the largest type on the page repeating it was waste.

## Deliberately absent

No newsletter, no waitlist, no pricing, no blog, no testimonials, no "trusted by" logos,
no scroll animations, no cookie banner. Every one of those needs something we don't have
today, and a page that promises them lies in the first scroll.

## Before launch — one conditional

"The retro board, the naming record — including the names we killed — and every open
issue are public" is only true once both org projects are public and `designs/naming.md`
is on `main`. If they stay private, cut the sentence — don't soften it into something
technically true and practically meaningless.

The old second conditional is gone with the email: there is no address on the page, so
nothing can silently not receive mail.

## Tone rules this copy follows

Sentence case. No exclamation marks. No "passionate", "seamless", "revolutionise". Links
are verb + what happens. Em dashes are used sparingly and never instead of a full stop.
If we can't point at the thing a sentence claims, the sentence goes.
