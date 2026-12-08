<!-- Every field is required unless it says otherwise. A PR with a blank field, or an
     unticked box under Design gate, is not ready for review — it comes back with the
     line named. One issue, one PR: if another open PR touches these files, stop and
     comment on the issue instead of opening a second one. -->

Closes #

## Lane
Owner: <!-- Designer / Dev / Architect / QA / PM -->
Claimed in: <!-- link the comment where you said you were taking this -->

## Design gate
<!-- PRs that change no UI: write `no UI change` here and delete the rest of this
     section. Everything below is a yes/no a reviewer can settle against the page or the
     diff. An empty box is a return, not a note for later. -->

### Spec
- [ ] PR description links the approved spec under `designs/` (`designs/<surface>-spec.md`). No spec, no review.
- [ ] Every component, token and user-facing string in this PR exists in that spec — or the spec is edited in this same PR with a line saying what forced the change.
- [ ] The spec this PR implements clears `designs/spec-format.md` §11: every state it names is specified or `n/a` with a reason, and every value in it is a token that exists in the system.
- [ ] No other surface's spec is modified by this PR.

### Copy
- [ ] New strings are sentence case, and buttons are verbs ("Save changes", not "Submit").
- [ ] Copy is quoted from the spec's copy file, not paraphrased into the markup.
- [ ] Error and empty strings say what happened and what to do next; no "Oops", no blame, no cheerful filler.
- [ ] Diff contains no placeholder, lorem or TODO-as-copy strings.

### States
- [ ] Every interactive element defines `:hover`, `:focus-visible` and `:active`.
- [ ] `:disabled` is styled where a control can be disabled, and something beyond dimming says why it is unavailable — or the spec's state matrix marks it `n/a` with a reason.
- [ ] Loading state reserves its box, so nothing jumps when it resolves — or `n/a` with the reason.
- [ ] Empty state says what would be here and names the one action that fills it — or `n/a` with the reason.
- [ ] Error state is reachable and its string is the one in the spec — or `n/a` with the reason.
- [ ] Each of the above is either seen on the rendered page or `n/a` in the spec's state matrix, not left to the diff.

### Responsive
- [ ] Rendered and looked at at 320, 768 and 1440px; the captures are in Evidence below.
- [ ] At 320px the page does not scroll horizontally: `document.documentElement.scrollWidth <= document.documentElement.clientWidth`.
- [ ] Long content survives: a 3-word label and a 60-character label both fit without overlap, clipping or overflow.
- [ ] Collapse points are the spec's authored breakpoints with their widths named (48rem and 30rem for the homepage). A new `@media` width that is not in the spec is a return.

### Accessibility
- [ ] Tab through the surface: every control is reachable in DOM order, operable by keyboard, and shows a visible focus ring (skip link is the first stop where the surface has one).
- [ ] Focus ring uses the spec's `--focus` token at the spec's width and offset (`2px solid`, `3px` offset on the homepage); no local colour override, removed nowhere.
- [ ] Text and focus contrast are read from the spec's contrast column, not an eyedropper: ≥4.5:1 body text, ≥3:1 large text and focus indicators, with numbers stated for every colour scheme the page ships.
- [ ] Every form control has a programmatic label (`<label for>` or `aria-label`); a placeholder is not the label.
- [ ] Every image and icon follows the spec's alt rule: descriptive where it carries meaning, `alt=""` where adjacent text already says it.
- [ ] Heading levels don't skip, and each heading is picked by document outline, not by font size.
- [ ] Hit areas are at least 24×24px.

### Tokens
- [ ] No raw `#hex`, `rgb()`, `hsl()` or off-scale px/rem where the spec's token table already has the value — each review comment names the token to use.
- [ ] Spacing comes from the `--s-*` rungs, type from `--font` / `--fs-*` / `--tracking-*`; no invented step between rungs.
- [ ] A new token is added to `:root` and to the spec's token table in this same PR, used in at least two places or named for a semantic role.

### Evidence
- [ ] Screenshots at the three widths, or the measurement output, are pasted in this PR body.
- [ ] Browser console is clean on load and on every interaction this PR adds: no errors, no warnings from the changed code.
- [ ] CI is green on the head commit (integrity and link check at minimum).
- [ ] Diff contains no commented-out CSS, no dead selectors and no new `!important`.
- [ ] Designer verdict comment exists on the issue and is linked here, in the form `designs/README.md` rule 4 asks for: what passed, what was returned, file and line. QA does not start before it does.
- [ ] Any intentional visual deviation from the spec is listed under Notes with the spec line it replaces and why.

## Notes
<!-- Deviations from the spec, measurements you had to take yourself, and anything the
     checklist sent you to look at twice. "It works" is not evidence. -->
