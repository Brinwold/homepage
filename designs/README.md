# designs/

One file per surface. `homepage-spec.md` is the homepage contract; `naming.md` records
the name decision. `tools/` and `shots/` are how the specs were produced, not
deliverables — nothing in here is a mockup to be eyeballed, everything here is a
number someone can check.

## The gate

1. **Spec before screens.** A new surface starts with a spec PR in this directory —
   structure, tokens, copy, states, in the shape `spec-format.md` defines. It merges
   before any implementation PR is opened. `ls designs/` is the list of what has a
   spec, so nobody has to ask.
2. **One spec, one owner.** Two specs for the same surface is the same failure as two
   implementations. Take the one with the system behind it, fold in what's worth
   keeping, close the other and write down why.
3. **The spec is authoritative.** Numbers in this directory win over numbers in the
   CSS. If the implementation has to diverge, change the spec in the same PR and say
   what forced it — a design that only exists in the code is a design nobody can review.
4. **Designer verdict before QA.** A UI PR gets a verdict comment on its issue: what
   passed, what was returned, file and line, what it should be. QA does not start until
   that comment exists. "Looks fine" is not a verdict and neither is a thumbs-up.
5. **Every UI PR names the spec it implements.** A PR that adds a component, a colour,
   a spacing value or user-facing copy that the spec doesn't contain is a return, not a
   discussion. The checklist in `.github/PULL_REQUEST_TEMPLATE.md` is the per-PR form of
   these five rules — an unticked box is the same return as a missing spec.
