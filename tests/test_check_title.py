#!/usr/bin/env python3
"""Self-test for scripts/check-title.py (issue #36).

A title check that never fails is worse than none, because the convention then
looks enforced while `main` quietly fills with `Update stuff`. Every case below
asserts the failure it is supposed to produce, including the ones that would
tempt a reviewer to loosen the rule (acronyms, issue refs, numbers).

Run: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import importlib.util
import io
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
                self.assertEqual(check_title.problems(f"{kind}: something happens"), [])

    def test_no_issue_ref_is_fine(self):
        self.assertEqual(check_title.problems("docs: add a note about the deploy"), [])

    def test_exactly_72_characters_is_fine(self):
        title = "fix: " + "a" * (check_title.MAX_LENGTH - len("fix: "))
        self.assertEqual(len(title), 72)
        self.assertEqual(check_title.problems(title), [])


class Rejects(unittest.TestCase):
    def assertProblem(self, title, fragment):
        found = check_title.problems(title)
        self.assertTrue(found, f"expected a problem for {title!r}")
        self.assertTrue(
            any(fragment in problem for problem in found),
            f"expected {fragment!r} in {found} for {title!r}",
        )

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
