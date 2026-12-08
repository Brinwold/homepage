#!/usr/bin/env python3
r"""Check a title against the repo convention: `<type>: <subject> (#NN)`.

Issue #36. The convention is deliberately tiny, because we have five
contributors and one repo, and ceremony loses:

    <type>: <subject> (#NN)

  * type     one of build, ci, docs, designs, e2e, fix, test, chore
  * subject  lowercase first word, imperative, no trailing period
  * length   the whole line is at most 72 characters
  * issue    `(#NN)` at the end is **required** -- `(#12)`, or `(#12, #34)`
             for a PR that closes more than one. Squash merge makes the PR
             title the commit message on `main`, so a title with no ref lands
             as an orphan commit nobody can trace (issue #36 decision,
             2026-12-08T22:34Z).

    fix: address sits 1px under the AA minimum (#17)

The gate is the decision's regex, verbatim:

    ^(build|ci|docs|designs|e2e|fix|test|chore): .{1,72} \(#[0-9]+(, #[0-9]+)*\)$

Note its `.{1,72}` bounds the subject only; the line limit above is stricter
and still applies, so a 72-character subject plus a ref will not fit. That is
deliberate -- `git log --oneline` wraps around 72 and the repo has said so
since the convention landed. If the two ever really disagree, the line limit
is the one to argue about, not the required ref.

No scopes, no footers, no Conventional Commits proper. If a title needs more
than that, the PR is doing too much.

Why the title and not the commits: with squash merges the PR title *is* the
commit message on `main`, so this one check covers the whole history we write
from here on -- which is also why the issue ref is required here and nowhere
else. Commit subjects inside the PR are checked too, but only as an advisory
line (`--advisory-commits`) -- they never fail the build and the ref is not
required of them, because a squash throws them away and old branches predate
the rule. If the repo ever stops squashing, this flag is the thing to flip.

Usage:
  python3 scripts/check-title.py --title "fix: thing (#12)"
  python3 scripts/check-title.py --mode warn --title "Bad title"
  git log --format=%s origin/main..HEAD | python3 scripts/check-title.py --advisory-commits

Modes: `enforce` (default) exits 1 on a bad title; `warn` prints the same
messages as GitHub warnings and exits 0. CI runs warn-only for the first week
after the convention lands -- a wall with no signpost is just a wall.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

TYPES = ("build", "ci", "docs", "designs", "e2e", "fix", "test", "chore")
MAX_LENGTH = 72
# Commit subjects in a PR are advisory, and an old branch can have dozens of
# them; annotate the first few and summarise the rest so the checks tab stays
# readable.
MAX_ANNOTATIONS = 10

TYPE_LINE = ", ".join(TYPES)
SEPARATOR = re.compile(r"^(?P<head>[^:]*):(?P<rest>.*)$")
# The decision on issue #36 makes the trailing ref mandatory; this is that
# regex's tail, matched against the part after the colon so the `head` checks
# can still say something useful about the type. The leading space is part of
# the pattern, not an implementation detail: `fix: thing(#1)` is not the shape
# the decision agreed, and a check that waves it through is not the gate.
REF_AT_END = re.compile(r" \(#[0-9]+(?:, #[0-9]+)*\)$")


def ref_problems(rest: str) -> list[str]:
    """Is the issue ref present, well-formed and last? Empty list means yes."""
    text = rest.strip()
    if REF_AT_END.search(text):
        return []
    if text.endswith(")"):
        if re.search(r"\S\(#", text):
            return ["put exactly one space before the ref: `<subject> (#12)`"]
        if re.fullmatch(r"\(#[0-9]+(?:, #[0-9]+)*\)", text):
            # A well-formed ref with nothing in front of it: the subject check
            # already says the useful thing, so don't pile a second message on.
            return []
        return [
            "the issue ref at the end is malformed -- write `(#12)`, or "
            "`(#12, #34)` for several: comma, one space, no space after the `#`"
        ]
    if "(#" in text:
        return ["put the issue ref last: `<subject> (#12)`"]
    return [
        "missing the issue ref: end the title with `(#N)`. Squash merge makes "
        "this line the commit message on `main`, so an unlinked title lands as "
        "an orphan commit (issue #36 decision)"
    ]


def problems(title: str, *, require_ref: bool = True) -> list[str]:
    """Every way `title` breaks the convention. Empty list means it is fine.

    `require_ref=False` is for the advisory pass over commit subjects: history
    predates the rule and a squash merge throws those subjects away, so only the
    PR title -- the line that actually reaches `main` -- is held to the ref.
    """
    found: list[str] = []
    title = title.strip()

    if not title:
        return ["title is empty"]

    if len(title) > MAX_LENGTH:
        found.append(
            f"title is {len(title)} characters, limit is {MAX_LENGTH} "
            "(type, subject and issue ref together)"
        )

    match = SEPARATOR.match(title)
    if not match:
        # The most common miss is a bare subject, so name the expected shape.
        return found + [
            f"expected `<type>: <subject>` with type one of: {TYPE_LINE}, "
            "and the required issue ref `(#N)` at the end"
        ]

    head, rest = match.group("head"), match.group("rest")

    if "(" in head or ")" in head:
        found.append(
            f"no scopes: `{head}(...)` -- write `{head.strip()}: <subject>` "
            f"(types: {TYPE_LINE})"
        )
    elif head != head.strip() or head != head.lower():
        found.append(f"type `{head}` must be lowercase with no surrounding spaces")
    elif head not in TYPES:
        found.append(f"unknown type `{head}` -- use one of: {TYPE_LINE}")

    # The subject is the part between the colon and the ref; keeping the ref out
    # of it is what lets `fix:thing (#1)` and `fix: thing (#1)` differ below.
    ref_match = REF_AT_END.search(rest)
    subject = (rest[: ref_match.start()] if ref_match else rest).strip()

    if not rest:
        found.append("missing subject after `: `")
    elif not rest.startswith(" "):
        found.append("put exactly one space after the colon: `<type>: <subject>`")
    elif rest.startswith("  "):
        found.append("put exactly one space after the colon: `<type>: <subject>`")
    elif not subject:
        # `fix: (#6)` has a ref and nothing to attach it to. The decision's
        # regex needs at least one subject character before the space.
        found.append("missing subject after `: `")
    elif subject[:1].isupper():
        found.append(f"subject starts with a capital: `{subject[:1].lower()}{subject[1:]}`")
    elif subject.endswith("."):
        found.append("drop the trailing period")

    if require_ref:
        found.extend(ref_problems(rest))

    return found


def report(label: str, title: str, found: list[str], mode: str) -> None:
    if not found:
        print(f"ok {label}: {title}")
        return
    level = "warning" if mode == "warn" else "error"
    for problem in found:
        # Annotations put the message on the PR's checks tab, where a person
        # actually sees it; the plain line keeps the log readable.
        print(f"::{level} title={escape(title)}::{label}: {problem}")
        print(f"{level}: {label}: {problem} -- {title}")


def escape(value: str) -> str:
    """GitHub annotation property escaping: % , \\r and \\n."""
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a PR or commit title (#36).")
    parser.add_argument("--title", help="the title to check")
    parser.add_argument(
        "--mode",
        choices=("enforce", "warn"),
        default=os.environ.get("TITLE_CHECK_MODE", "enforce"),
        help="enforce exits 1 on a bad title, warn exits 0 (default: $TITLE_CHECK_MODE or enforce)",
    )
    parser.add_argument(
        "--advisory-commits",
        action="store_true",
        help="read one commit subject per line from stdin; never fails",
    )
    args = parser.parse_args(argv)

    if args.advisory_commits:
        subjects = [line for line in sys.stdin.read().splitlines() if line.strip()]
        bad = 0
        shown = 0
        for subject in subjects:
            found = problems(subject, require_ref=False)
            if found:
                bad += 1
                if shown < MAX_ANNOTATIONS:
                    report("commit subject", subject, found, "warn")
                    shown += 1
        if bad > shown:
            print(f"advisory: {bad - shown} more failing commit subject(s) not listed")
        total = len(subjects)
        print(
            f"advisory: {bad} of {total} commit subject(s) would not pass the title "
            "convention; not failing the build (squash uses the PR title)"
        )
        return 0

    if args.title is None:
        parser.error("either --title or --advisory-commits is required")

    found = problems(args.title)
    report("PR title", args.title.strip(), found, args.mode)
    if not found:
        return 0
    return 0 if args.mode == "warn" else 1


if __name__ == "__main__":
    sys.exit(main())
