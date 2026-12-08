#!/usr/bin/env python3
"""Self-test for scripts/check-integrity.py.

A link checker that never fails is worse than no checker: someone trusts it.
Every case below asserts the *failure* it is supposed to produce, so loosening
one of the rules breaks a test instead of silently greening the site.

Run: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE.parent / "scripts" / "check-integrity.py"

spec = importlib.util.spec_from_file_location("check_integrity", CHECKER)
assert spec and spec.loader
check_integrity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_integrity)

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>t</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <main id="main">
    <h1 id="top">t</h1>
    <p>one <a href="#top">self</a> and <a href="https://example.com">out</a>.</p>
    <p><a href="mailto:hi@example.com">mail</a> <a href="other.html">other</a></p>
    <img src="pic.png" alt="">
  </main>
</body>
</html>
"""

OTHER = """<!doctype html>
<html lang="en"><body><h2 id="there">other</h2></body></html>
"""


class IntegrityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "public"
        self.root.mkdir()
        (self.root / "styles.css").write_text("body{}\n", encoding="utf-8")
        (self.root / "pic.png").write_text("not really a png\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    # -- helpers ---------------------------------------------------------
    def write(self, html: str, name: str = "index.html") -> None:
        (self.root / name).write_text(html, encoding="utf-8")

    def run_checker(self) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = check_integrity.main(["check-integrity", str(self.root)])
        return code, buf.getvalue()

    def assert_fails(self, needle: str) -> None:
        code, out = self.run_checker()
        self.assertEqual(code, 1, f"expected failure, output was:\n{out}")
        self.assertIn(needle, out)

    def assert_passes(self) -> None:
        code, out = self.run_checker()
        self.assertEqual(code, 0, f"expected a pass, output was:\n{out}")

    # -- cases -----------------------------------------------------------
    def test_clean_page_passes(self):
        self.write(PAGE)
        self.write(OTHER, "other.html")
        self.assert_passes()

    def test_broken_internal_link_fails(self):
        self.write(PAGE.replace('href="other.html"', 'href="missing.html"'))
        self.write(OTHER, "other.html")
        self.assert_fails("missing.html")

    def test_missing_asset_fails(self):
        self.write(PAGE.replace('src="pic.png"', 'src="ghost.png"'))
        self.write(OTHER, "other.html")
        self.assert_fails("ghost.png")

    def test_missing_stylesheet_fails(self):
        self.write(PAGE.replace('href="styles.css"', 'href="nope.css"'))
        self.write(OTHER, "other.html")
        self.assert_fails("nope.css")

    def test_broken_fragment_fails(self):
        self.write(PAGE.replace('href="#top"', 'href="#nowhere"'))
        self.write(OTHER, "other.html")
        self.assert_fails('has no id "nowhere"')

    def test_fragment_across_documents(self):
        self.write(PAGE.replace('href="other.html"', 'href="other.html#there"'))
        self.write(OTHER, "other.html")
        self.assert_passes()
        self.write(PAGE.replace('href="other.html"', 'href="other.html#absent"'))
        self.assert_fails('has no id "absent"')

    def test_duplicate_id_fails(self):
        self.write(PAGE.replace('<h1 id="top">', '<h1 id="main">'))
        self.write(OTHER, "other.html")
        self.assert_fails("duplicate id")

    def test_unclosed_element_fails(self):
        self.write(PAGE.replace("</main>\n", ""))
        self.write(OTHER, "other.html")
        self.assert_fails("never closed")

    def test_stray_close_tag_fails(self):
        self.write(PAGE.replace("</main>", "</main></div>"))
        self.write(OTHER, "other.html")
        self.assert_fails("stray </div>")

    def test_external_and_mailto_are_not_fetched(self):
        self.write(PAGE.replace(
            "</main>",
            '<a href="https://unreachable.invalid/x">x</a>'
            '<a href="mailto:hi@example.com">m</a>'
            "</main>",
        ))
        self.write(OTHER, "other.html")
        self.assert_passes()

    def test_root_absolute_link_resolves_inside_public(self):
        self.write(PAGE.replace('href="other.html"', 'href="/other.html"'))
        self.write(OTHER, "other.html")
        self.assert_passes()

    def test_directory_link_resolves_to_index(self):
        (self.root / "deep").mkdir()
        (self.root / "deep" / "index.html").write_text(OTHER, encoding="utf-8")
        self.write(PAGE.replace('href="other.html"', 'href="deep/"'))
        self.assert_passes()

    def test_extensionless_route_resolves_to_html(self):
        self.write(PAGE.replace('href="other.html"', 'href="about"'))
        (self.root / "about.html").write_text(OTHER, encoding="utf-8")
        self.assert_passes()

    def test_no_html_is_a_usage_error(self):
        code, _ = self.run_checker()
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
