# Homepage v1 — copy

Final copy as shipped on `design/homepage-v1`. The token and component contract is in
`designs/homepage-spec.md`.

Status: one-job decision made by the PM on issue #2 — Sam can overrule it. PM copy pass
applied; this file and `public/index.html` now say the same thing.

## The one job

**Email us.** One `mailto:`, no form, no newsletter, no waitlist. Audience is a technical
person who arrived from a link — the GitHub org, a message, someone's post. They are
curious, not shopping.

## The copy

**H1** — the line break is deliberate, not a wrap:

> The software
> you stop thinking about.

**Lede**

> Brinwold is a small software company. Whatever we ship will arrive with its docs, its
> tests, and a deploy you can run without us.

**How we work** — three columns

1. **Boring on purpose** — The interesting part should be your problem, not our stack.
2. **Small by choice** — A few projects at a time. The people who write the code answer
   your email.
3. **Yours to keep** — No lock-in. Standard tools, a normal repo, and nothing in the
   middle that only we can operate.

**Right now**

> We're choosing our first product in public and writing down the reasons. The retro
> board, the naming record — including the names we killed — and every open issue are
> public.

Links: *Retro board* · *Naming record* · *Issues*

**The action** — the address itself, `hello@brinwold.com`, at body size in the accent
colour, `mailto:` linked. No button: a button *and* an address are two ways to do one
thing, and the button is the one that looks like a promise.

**Footer** — `© 2026 Brinwold` left, `github.com/Brinwold` right.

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

## Before launch — two conditionals

1. `hello@brinwold.com` must actually receive mail. `brinwold.com` has Namecheap
   forwarding MX; there is no evidence of a rule for that address yet. Sam's call.
2. "The retro board, the naming record — including the names we killed — and every open
   issue are public" is only true once both org projects are public and
   `designs/naming.md` is on `main`. If they stay private, cut the sentence — don't
   soften it into something technically true and practically meaningless.

## Tone rules this copy follows

Sentence case. No exclamation marks. No "passionate", "seamless", "revolutionise". Links
are verb + what happens. Em dashes are used sparingly and never instead of a full stop.
If we can't point at the thing a sentence claims, the sentence goes.
