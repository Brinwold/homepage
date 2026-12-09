#!/usr/bin/env python3
"""Self-test for scripts/check-title.py (issue #36).

A title check that never fails is worse than none, because the convention then
looks enforced while `main` quietly fills with `Update stuff`. Every case below
asserts the failure it is supposed to produce, including the ones that would
tempt a reviewer to loosen the rule (acronyms, numbers, and -- since the #36
squash decision -- a title with no issue ref at all).

Run: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import importlib.util
import io
import re
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE.parent / "scripts" / "check-title.py"

spec = importlib.util.spec_from_file_location("check_title", CHECKER)
assert spec and spec.loader
check_title = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_title)


def run(argv, stdin=""):
    """Run main() in-process; return (exit code, stdout)."""
    out = io.StringIO()
    old_stdin = sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        with redirect_stdout(out):
            code = check_title.main(argv)
    finally:
        sys.stdin = old_stdin
    return code, out.getvalue()


class Accepts(unittest.TestCase):
    def test_the_example_from_the_issue(self):
        self.assertEqual(
            check_title.problems("fix: address sits 1px under the AA minimum (#17)"), []
        )

    def test_every_type_in_the_fixed_list(self):
        for kind in check_title.TYPES:
            with self.subTest(kind=kind):
                self.assertEqual(check_title.problems(f"{kind}: something happens (#12)"), [])

    def test_a_pr_can_close_more_than_one_issue(self):
        # Multi-issue PRs are fine -- the decision comment says so explicitly.
        self.assertEqual(check_title.problems("ci: run both suites (#12, #34)"), [])

    def test_a_subject_with_brackets_is_fine_when_the_ref_is_last(self):
        self.assertEqual(
            check_title.problems("fix: drop the 8px (AA) minimum (#17)"), []
        )

    def test_exactly_72_characters_is_fine(self):
        title = "fix: " + "a" * (check_title.MAX_LENGTH - len("fix: ") - len(" (#1)")) + " (#1)"
        self.assertEqual(len(title), 72)
        self.assertEqual(check_title.problems(title), [])

    def test_the_decision_regex_is_the_floor_the_checker_enforces(self):
        # The regex from the #36 decision comment, verbatim. The checker adds the
        # repo's older style rules on top (lowercase, no trailing period, one
        # space), so it is allowed to be stricter -- but it must never accept a
        # title the decision's regex would reject, or the code and the decision
        # have drifted apart.
        decision = re.compile(
            r"^(build|ci|docs|designs|e2e|fix|test|chore): .{1,72} \(#[0-9]+(, #[0-9]+)*\)$"
        )
        samples = [
            "fix: address sits 1px under the AA minimum (#17)",
            "chore: bump the runners (#12, #34)",
            "docs: note the deploy (#1)",
            "fix: drop the 8px (AA) minimum (#17)",
            "fix: no ref at all",
            "feat: a type we do not have (#3)",
            "fix: trailing period. (#4)",
            "fix: ref in the wrong place (#5) and more",
            "fix: spaces (# 6)",
            "fix: the address line(#6)",
            "fix: (#6)",
            "fix: \t(#6)",
            "fix: \u00a0(#6)",
            "fix: \u2003(#6)",
            "fix: \t (#6)",
            "fix: no space(#6)",
            "Update the homepage (#7)",
        ]
        for title in samples:
            with self.subTest(title=title):
                if not check_title.problems(title):
                    self.assertTrue(decision.match(title), f"{title!r} passed but the decision rejects it")
        # And the two failures the decision names explicitly do fail.
        for title in ("fix: no ref at all", "feat: a type we do not have (#3)"):
            self.assertTrue(check_title.problems(title), title)

    def test_a_long_subject_plus_the_ref_breaks_the_line_limit(self):
        # The decision's `.{1,72}` bounds the subject, but the repo's line limit
        # is 72 including the required ref -- the stricter rule wins, and it says
        # so instead of silently truncating anything.
        title = "fix: " + "a" * 72 + " (#1)"
        found = check_title.problems(title)
        self.assertTrue(any("limit is 72" in f for f in found), found)


class Rejects(unittest.TestCase):
    def assertProblem(self, title, fragment):
        found = check_title.problems(title)
        self.assertTrue(found, f"expected a problem for {title!r}")
        self.assertTrue(
            any(fragment in problem for problem in found),
            f"expected {fragment!r} in {found} for {title!r}",
        )

    def test_a_title_without_a_ref_is_rejected(self):
        # The whole point of the change on #36: squash makes the title the commit
        # message, so an unlinked title is an orphan commit on main.
        self.assertProblem("docs: add a note about the deploy", "missing the issue ref")
        self.assertProblem("fix: address sits 1px low", "missing the issue ref")

    def test_a_malformed_ref_is_rejected(self):
        self.assertProblem("fix: address sits low (# 12)", "malformed")
        self.assertProblem("fix: address sits low (#12,)", "malformed")
        self.assertProblem("fix: address sits low (#abc)", "malformed")

    def test_the_ref_has_to_be_last(self):
        self.assertProblem("fix: address sits low (#12) and more", "put the issue ref last")

    def test_the_ref_needs_one_space_before_it(self):
        # Found while verifying the gate against the decision regex: without the
        # leading space in the pattern, `fix: thing(#6)` sailed through and would
        # have landed on `main` as a commit nobody greps for.
        self.assertProblem("fix: the address line(#6)", "exactly one space before the ref")

    def test_a_whitespace_subject_before_the_ref_is_rejected(self):
        # QA round 2: `fix: \t(#1)`, `fix: \u00a0(#1)` and `fix: \u2003(#1)` sailed
        # through, because the ref was only split off when the character before
        # `(` was a literal space -- leaving a "subject" of `(#1)`, which is
        # non-empty. The decision regex needs exactly one plain space there.
        for gap in ("\t", "\u00a0", "\u2003", "\v", "\t "):
            with self.subTest(gap=gap):
                self.assertProblem(f"fix: {gap}(#6)", "space before the ref")
                self.assertProblem(f"fix: thing{gap}(#6)", "space before the ref")

    def test_a_ref_with_no_subject_is_rejected(self):
        self.assertProblem("fix: (#6)", "missing subject")
        # One message, not a pile: the ref itself is well-formed, the subject is
        # what is missing.
        self.assertEqual(len(check_title.problems("fix: (#6)")), 1)

    def test_bare_subject_with_no_type(self):
        self.assertProblem("Update the homepage", "expected `<type>: <subject>`")

    def test_unknown_type(self):
        self.assertProblem("feat: add the team block", "unknown type `feat`")
        self.assertProblem("ci stuff: thing", "unknown type `ci stuff`")

    def test_uppercase_type(self):
        self.assertProblem("Fix: the address line", "must be lowercase")

    def test_scope_is_not_allowed(self):
        self.assertProblem("fix(ui): the address line", "no scopes")

    def test_missing_space_after_colon(self):
        self.assertProblem("fix:the address line", "exactly one space after the colon")

    def test_two_spaces_after_colon(self):
        self.assertProblem("fix:  the address line", "exactly one space after the colon")

    def test_empty_subject(self):
        self.assertProblem("fix:", "missing subject")

    def test_capitalised_subject(self):
        self.assertProblem("fix: Address sits low", "starts with a capital")

    def test_trailing_period(self):
        self.assertProblem("docs: update the roster.", "trailing period")

    def test_too_long(self):
        title = "fix: " + "a" * (check_title.MAX_LENGTH - len("fix: ") + 1)
        self.assertProblem(title, "limit is 72")


class Modes(unittest.TestCase):
    def test_enforce_fails_a_bad_title(self):
        code, out = run(["--title", "Update stuff"])
        self.assertEqual(code, 1)
        self.assertIn("::error title=Update stuff::", out)

    def test_warn_passes_but_still_says_it(self):
        code, out = run(["--mode", "warn", "--title", "Update stuff"])
        self.assertEqual(code, 0)
        self.assertIn("::warning title=Update stuff::", out)

    def test_enforce_passes_a_good_title(self):
        code, out = run(["--title", "ci: add the title check (#36)"])
        self.assertEqual(code, 0)
        self.assertIn("ok PR title:", out)

    def test_mode_comes_from_the_environment(self):
        # The workflow sets TITLE_CHECK_MODE so the first week is lenient.
        import os

        os.environ["TITLE_CHECK_MODE"] = "warn"
        try:
            code, _ = run(["--title", "Update stuff"])
        finally:
            del os.environ["TITLE_CHECK_MODE"]
        self.assertEqual(code, 0)

    def test_annotation_escapes_percent_and_newlines(self):
        self.assertEqual(check_title.escape("100% a\nb"), "100%25 a%0Ab")


class AdvisoryCommits(unittest.TestCase):
    def test_commit_subjects_do_not_need_the_issue_ref(self):
        # Old branches predate the rule and a squash throws these subjects away.
        # Requiring a ref here would bury the one warning that matters.
        code, out = run(["--advisory-commits"], stdin="fix: one\nci: two\n")
        self.assertEqual(code, 0)
        self.assertIn("0 of 2", out)

    def test_commit_subjects_never_fail_the_build(self):
        stdin = "Update stuff\nMerge branch 'x' into y\nfix: a real one (#9)\n"
        code, out = run(["--advisory-commits"], stdin=stdin)
        self.assertEqual(code, 0)
        self.assertIn("2 of 3 commit subject(s)", out)
        self.assertIn("::warning", out)

    def test_a_clean_log_says_nothing_is_wrong(self):
        code, out = run(["--advisory-commits"], stdin="fix: one (#1)\nci: two\n")
        self.assertEqual(code, 0)
        self.assertIn("0 of 2", out)

    def test_blank_lines_are_ignored(self):
        code, out = run(["--advisory-commits"], stdin="\n\nfix: one\n\n")
        self.assertEqual(code, 0)
        self.assertIn("0 of 1", out)

    def test_long_logs_are_summarised_not_dumped(self):
        stdin = "".join(f"bad commit {i}\n" for i in range(15))
        code, out = run(["--advisory-commits"], stdin=stdin)
        self.assertEqual(code, 0)
        self.assertIn("15 of 15", out)
        self.assertIn(f"{15 - check_title.MAX_ANNOTATIONS} more failing", out)
        self.assertEqual(out.count("::warning"), check_title.MAX_ANNOTATIONS)


if __name__ == "__main__":
    unittest.main()
