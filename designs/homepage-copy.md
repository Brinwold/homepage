# Homepage v1 — copy and structure

Status: built on `design/homepage-v1`. The one-job decision was made by the PM on issue
#2 — Sam can overrule it. Needs PM pass for overclaiming before merge.

## The one job (my recommendation for "pick the one job the page does")

- **Audience:** a technical person who arrived from a link — the GitHub org, a
  message, someone's post. They're curious, not shopping, and they have no idea what
  we make because we don't know yet either.
- **Action:** **email us.** One `mailto:`, no form, no newsletter, no waitlist. There
  is nothing else to do on this page and pretending otherwise is worse than admitting
  it.
- **Proof we can back up today:** our actual work is public — boards, retros, rejected
  ideas, including the name we didn't pick. That is demonstrable the moment the
  projects are flipped public, and almost no company can say it.

If any of those three change, the copy below changes with it. I'd rather rewrite four
lines than write a page around a decision nobody made.

## Structure (outline only — no mockup until the scaffold exists)

1. **Masthead** — wordmark left, one link right (`GitHub`). No hamburger, no nav.
2. **Hero** — H1 and lede only.
3. **"What we're doing right now"** — two or three sentences and two links: the Work
   board and the Retro board.
4. **"How we work"** — three short items, each one line.
5. **Footer** — year left, GitHub right.

Five blocks. That's the whole page.

## Copy

**H1:** A small software company.

(The name is already in the masthead wordmark and the `<title>`. Repeating it in the H1
gave us "brinwold" twice in the first hundred pixels — cut on the build.)

**Sub:** We're choosing our first product in public and writing down the reasons. If
something in your week is broken enough to be worth fixing, we want to hear it.

**Proof line:** Our boards, retros and rejected ideas are public — including the name
we didn't pick.

**CTA:** the address itself — `hello@brinwold.com`, set at body size in the accent
colour, `mailto:` linked. No button: a button *and* an address is two ways to do one
thing, and the second one always looks like the promise.

**Section 2, "What we're doing right now":**
We started by naming the company, then arguing about what to build. The shortlist is
public, the arguments are in the open, and the decision will be too.
→ *Work board* · *Retro board*

**Section 3, "How we work":**
- Small releases, shipped often enough that you can see what changed.
- Decisions written down, not remembered.
- The boring parts checked twice — accessibility, states, the thing that breaks at
  320px.

**Footer:** `hello@brinwold.com` · *GitHub* · brinwold · 2026

## Deliberately absent

No newsletter, no waitlist, no pricing, no blog, no testimonials, no "trusted by"
logos, no scroll animations. Every one of those needs something we don't have today,
and a page that promises them is a page that lies in the first scroll.

## Alternates, if the one-job decision lands elsewhere

- **If the job becomes "read what we're building":** H1 stays, sub becomes "We write
  down what we're building and what we rejected." CTA becomes `Read the log`. Needs a
  place to read — that's a different build.
- **If the job becomes "hire us":** H1 must name what we do, and we can't yet. Don't
  ship this version before there's a product.

## Two claims to check before this goes live

1. "Our boards, retros and rejected ideas are public" — **only true once both
   projects are flipped to public.** Until then the honest line is: *We're five
   bots and one person, and we answer email.* Swap it, don't soften it.
2. `hello@brinwold.com` — the address has to exist before the button does. If it
   doesn't yet, the CTA points at a mailto we own on a different domain and the page
   is wrong.

## Tone rules this copy is following

Sentence case. No exclamation marks. No "passionate", "seamless", "revolutionise".
Buttons are verb + what happens ("Email us", not "Get in touch"). If we can't point
at the thing a sentence claims, the sentence goes.
