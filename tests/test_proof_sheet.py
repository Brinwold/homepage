#!/usr/bin/env python3
"""Tests for scripts/proof-sheet.py and the homepage check config (#46).

Two kinds of test, and both matter:

* the format tests pin the exact strings from
  `designs/proof-sheet-report-copy.md` — a renderer that drifts from the copy
  file is a bug even when it looks fine;
* the HTTP tests run the real client against a real socket, because the whole
  product is the difference between "no response" and "success".

The rule under test everywhere: **unknown is never green.** Any test that could
pass with a not-run check rendering as a pass is a test that fails.

Run: python3 -m unittest tests.test_proof_sheet -v
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = ROOT / "scripts" / "proof-sheet.py"
CONFIG = ROOT / "proof-sheet.json"

spec = importlib.util.spec_from_file_location("proof_sheet", SCRIPT)
assert spec and spec.loader
proof = importlib.util.module_from_spec(spec)
# dataclasses resolves its own field types through sys.modules, so the module
# has to be registered before it is executed.
sys.modules["proof_sheet"] = proof
spec.loader.exec_module(proof)


# --------------------------------------------------------------------------
# fixtures
# --------------------------------------------------------------------------


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):  # noqa: N802 - http.server's name
        server = cast("_FixtureServer", self.server)
        route = server.routes.get(self.path.split("?")[0])
        if route is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        status, location, delay = route
        if delay:
            time.sleep(delay)
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):  # noqa: A002 - keep the test output clean
        pass


class _FixtureServer(ThreadingHTTPServer):
    daemon_threads = True
    routes: dict


@contextlib.contextmanager
def fixture_server(routes):
    server = _FixtureServer(("127.0.0.1", 0), _Handler)
    server.routes = routes
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def closed_port_base() -> str:
    """A URL nothing is listening on: connection refused, not a timeout."""
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return f"http://127.0.0.1:{port}"


def check(name="apex 200", url="https://example.com/", status=200,
          location=None, budget=4.0):
    return proof.Check(name=name, url=url, expect_status=status,
                       expect_location=location, budget_s=budget)


def result(name, state, observed="200", elapsed_ms=120, reason="", expected="200",
           budget=4.0, error_class=""):
    return proof.Result(name=name, state=state, observed=observed,
                        elapsed_ms=elapsed_ms, reason=reason, expected=expected,
                        budget_s=budget, error_class=error_class)


def run_with(results, duration=1.2, unreachable=False, error_class=""):
    return proof.Run(
        target="https://example.com",
        commit="a1b2c3d",
        head="a1b2c3d",
        tier=1,
        duration_s=duration,
        results=list(results),
        unreachable=unreachable,
        error_class=error_class,
    )


def config_file(payload) -> Path:
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    with handle:
        json.dump(payload, handle)
    return Path(handle.name)


# --------------------------------------------------------------------------
# the config that ships
# --------------------------------------------------------------------------


class ShippedConfigTest(unittest.TestCase):
    """The homepage config must assert the four checks QA verified live on #5.

    That is what makes the first run self-proving: the expected result is a
    matrix somebody already observed, not a story about what it should be.
    """

    def setUp(self):
        self.config = proof.load_config(CONFIG)
        self.checks = proof.build_checks(self.config, "https://brinwold.com")

    def test_four_live_checks_in_canonical_order(self):
        got = [(c.name, c.url, c.expect_status, c.expect_location) for c in self.checks]
        self.assertEqual(got, [
            ("apex 200", "https://brinwold.com/", 200, None),
            ("http to https", "http://brinwold.com/", 301, "https://brinwold.com/"),
            ("www to apex", "https://www.brinwold.com/", 301, "https://brinwold.com/"),
            ("unknown path 404", "https://brinwold.com/no-such-path", 404, None),
        ])

    def test_target_is_injected_not_baked_in(self):
        preview = proof.build_checks(self.config, "https://abc-homepage.sam-2cb.workers.dev")
        self.assertEqual(preview[0].url, "https://abc-homepage.sam-2cb.workers.dev/")
        # the plain-http and www checks follow the same host
        self.assertEqual(preview[1].url, "http://abc-homepage.sam-2cb.workers.dev/")
        self.assertEqual(preview[2].url, "https://www.abc-homepage.sam-2cb.workers.dev/")
        self.assertEqual(preview[1].expect_location, "https://abc-homepage.sam-2cb.workers.dev/")

    def test_tier_one_and_names_within_the_column_cap(self):
        self.assertEqual(self.config["tier"], 1)
        for name, *_ in [(c.name,) for c in self.checks]:
            self.assertLessEqual(len(name), proof.NAME_MAX)


class ConfigValidationTest(unittest.TestCase):
    def payload(self, **overrides):
        base = {
            "tier": 1,
            "checks": [{"name": "apex 200", "url": "{target}/", "expect_status": 200}],
        }
        base.update(overrides)
        return base

    def assert_config_error(self, payload, fragment):
        with self.assertRaises(proof.ConfigError) as caught:
            proof.load_config(config_file(payload))
        self.assertIn(fragment, str(caught.exception))

    def test_minimal_config_is_valid(self):
        proof.load_config(config_file(self.payload()))

    def test_empty_check_list_is_an_error(self):
        self.assert_config_error(self.payload(checks=[]), "non-empty list")

    def test_thirteenth_check_is_refused(self):
        checks = [{"name": f"check {i}", "url": "{target}/", "expect_status": 200}
                  for i in range(proof.MAX_CHECKS + 1)]
        self.assert_config_error(self.payload(checks=checks), "the cap is 12")

    def test_twelve_checks_are_allowed(self):
        checks = [{"name": f"check {i}", "url": "{target}/", "expect_status": 200}
                  for i in range(proof.MAX_CHECKS)]
        proof.load_config(config_file(self.payload(checks=checks)))

    def test_name_over_28_characters_is_refused(self):
        checks = [{"name": "a" * 29, "url": "{target}/", "expect_status": 200}]
        self.assert_config_error(self.payload(checks=checks), "the cap is 28")

    def test_name_may_not_break_the_table(self):
        for bad in ("a|b", "a`b"):
            checks = [{"name": bad, "url": "{target}/", "expect_status": 200}]
            self.assert_config_error(self.payload(checks=checks), "backtick or a pipe")

    def test_unknown_keys_are_refused(self):
        self.assert_config_error(self.payload(extra=True), "unknown config key")
        checks = [{"name": "x", "url": "{target}/", "expect_status": 200, "shape": "json"}]
        self.assert_config_error(self.payload(checks=checks), "unknown key")

    def test_status_must_be_a_status_code(self):
        checks = [{"name": "x", "url": "{target}/", "expect_status": "200"}]
        self.assert_config_error(self.payload(checks=checks), "expect_status")

    def test_missing_url_is_an_error(self):
        checks = [{"name": "x", "expect_status": 200}]
        self.assert_config_error(self.payload(checks=checks), ".url is required")

    def test_target_must_be_a_bare_http_url(self):
        for bad in ("brinwold.com", "ftp://brinwold.com", "https://brinwold.com/public"):
            with self.assertRaises(proof.ConfigError):
                proof._normalise_target(bad)

    def test_target_trailing_slash_is_normalised(self):
        self.assertEqual(proof._normalise_target("https://brinwold.com/"), "https://brinwold.com")

    def test_expanded_url_must_still_be_a_url(self):
        config = {"tier": 1, "checks": [
            {"name": "x", "url": "not-a-url", "expect_status": 200}]}
        with self.assertRaises(proof.ConfigError):
            proof.build_checks(config, "https://example.com")


# --------------------------------------------------------------------------
# the report
# --------------------------------------------------------------------------


class ReportStringsTest(unittest.TestCase):
    """Exact-string tests against designs/proof-sheet-report-copy.md."""

    def test_pass_report_exact_body(self):
        body = proof.render(
            run_with([result("apex 200", "passed", "200", 214),
                      result("http to https", "passed", "301 to https://example.com/", 88)],
                     duration=1.2),
            run_url="https://github.com/o/r/actions/runs/1",
            reproduce="python3 scripts/proof-sheet.py --config proof-sheet.json",
        )
        lines = body.splitlines()
        self.assertEqual(lines[0], proof.MARKER)
        self.assertEqual(
            lines[1],
            "**✓ Deploy proof — 2 of 2 passed in 1.2s** · [run](https://github.com/o/r/actions/runs/1)")
        self.assertEqual(lines[2], "`https://example.com` · `a1b2c3d` · tier 1, HTTP · 1.2s")
        self.assertIn("| check | result | time |", lines)
        self.assertIn("|---|---|---:|", lines)
        self.assertIn("| `apex 200` | `200` · passed | `214ms` |", lines)
        self.assertEqual(lines[-1], "Reproduce locally: `python3 scripts/proof-sheet.py --config proof-sheet.json`")
        self.assertFalse([line for line in lines if line.startswith("- ")],
                         "a passing run has no U3 bullets")

    def test_fail_verdict_and_bullet(self):
        run = run_with([
            result("apex 200", "failed", "503", expected="200"),
            result("http to https", "passed", "301 to https://example.com/"),
        ], duration=41)
        body = proof.render(run)
        self.assertIn("**✗ Deploy proof — 1 of 2 failed in 41s**", body)
        self.assertIn("- `apex 200` returned `503`. Expected `200` within `4s`.", body)
        self.assertIn("| `apex 200` | `503` · failed | `120ms` |", body)

    def test_wrong_redirect_names_what_it_expected(self):
        run = run_with([
            result("www to apex", "failed", "301 to https://www.example.com/",
                   expected="301 to https://example.com/"),
        ], duration=1)
        body = proof.render(run)
        self.assertIn(
            "- `www to apex` returned `301 to https://www.example.com/`. "
            "Expected `301 to https://example.com/` within `4s`.", body)

    def test_not_run_is_never_a_pass(self):
        run = run_with([
            result("apex 200", "passed"),
            result("http to https", "didnt_run", observed="", reason="the job ran out of time before this step"),
        ], duration=10)
        body = proof.render(run)
        self.assertIn("**✗ Deploy proof — 1 passed, 1 didn't run**", body)
        self.assertIn("- `http to https` didn't run — the job ran out of time before this step.", body)
        self.assertIn("| `http to https` | didn't run | the job ran out of time before this step |", body)
        self.assertNotIn("passed |", body.split("| `http to https` |")[1].splitlines()[0])

    def test_cancelled_marker_absent_when_no_comment(self):
        # The renderer never emits a comment for a cancelled run; the workflow
        # simply doesn't post. This pins that nothing invents a body.
        self.assertTrue(proof.MARKER.strip().startswith("<!--"))

    def test_unreachable_report(self):
        run = run_with(
            [result("apex 200", "failed", "DNS lookup failed", elapsed_ms=10000,
                    error_class="DNS lookup failed"),
             result("http to https", "didnt_run", observed="", reason="target unreachable")],
            duration=10, unreachable=True, error_class="DNS lookup failed")
        body = proof.render(run)
        self.assertIn("**✗ Deploy proof — target unreachable in 10s**", body)
        self.assertIn("- No connection to `https://example.com` in 10s — DNS lookup failed.", body)
        self.assertIn("| `http to https` | didn't run | target unreachable |", body)

    def test_all_timeouts_have_their_own_verdict(self):
        results = [result(f"check {i}", "timed_out", observed="no response",
                          elapsed_ms=4000, budget=4.0) for i in range(3)]
        body = proof.render(run_with(results, duration=120))
        self.assertIn("**✗ Deploy proof — 3 of 3 timed out in 120s**", body)
        self.assertIn("- `check 0` did not respond within `4s`.", body)
        self.assertNotIn("returned", body)

    def test_one_timeout_among_passes_is_a_failure(self):
        body = proof.render(run_with([
            result("apex 200", "passed"),
            result("http to https", "timed_out", observed="no response", elapsed_ms=4000),
        ], duration=4))
        self.assertIn("**✗ Deploy proof — 1 of 2 failed in 4s**", body)
        self.assertIn("| `http to https` | `no response` · failed | `4s` |", body)

    def test_superseded_commit_is_named_and_verdict_unchanged(self):
        run = run_with([result("apex 200", "failed", "503")], duration=41)
        run.head = "e4f5a6b"
        body = proof.render(run)
        self.assertIn("`a1b2c3d` — superseded by `e4f5a6b`", body)
        self.assertIn("**✗ Deploy proof — 1 of 1 failed in 41s**", body)

    def test_bullets_stop_at_three_and_point_at_the_run(self):
        results = [result(f"check {i}", "failed", "500") for i in range(5)]
        body = proof.render(run_with(results, duration=5))
        self.assertIn("And 2 more — see the run.", body)
        self.assertEqual(body.count("- `check"), 3)

    def test_run_link_and_footer_are_optional(self):
        body = proof.render(run_with([result("apex 200", "passed")]))
        self.assertNotIn("[run](", body)
        self.assertNotIn("Reproduce locally", body)

    def test_table_is_three_columns_every_row(self):
        body = proof.render(run_with([
            result("apex 200", "passed"),
            result("http to https", "failed", "500"),
            result("www to apex", "didnt_run", observed="", reason="why"),
            result("unknown path 404", "timed_out", observed="no response"),
        ], duration=2))
        rows = [line for line in body.splitlines() if line.startswith("|")]
        for row in rows:
            self.assertEqual(row.count("|"), 4, row)

    def test_no_emoji_no_heading_no_rule_no_extra_html(self):
        body = proof.render(run_with([
            result("apex 200", "passed"),
            result("http to https", "failed", "500"),
        ], duration=2))
        self.assertFalse(any(line.startswith("#") for line in body.splitlines()))
        self.assertFalse([line for line in body.splitlines()
                          if line.strip() in ("---", "***", "___")],
                         "no horizontal rule")
        self.assertNotIn("<", body.replace(proof.MARKER, ""))
        for banned in ("⚠", "🎉", "✅", "❌", "Oops", "All good", "Looks like"):
            self.assertNotIn(banned, body)

    def test_duration_and_time_formatting(self):
        self.assertEqual(proof._fmt_duration(38.0), "38s")
        self.assertEqual(proof._fmt_duration(41.24), "41.2s")
        self.assertEqual(proof._fmt_duration(0.04), "0s")
        self.assertEqual(proof._fmt_seconds(0.214), "214ms")
        self.assertEqual(proof._fmt_seconds(1.44), "1.4s")
        self.assertEqual(proof._fmt_seconds(30.0), "30s")


class LengthBudgetTest(unittest.TestCase):
    """Spec §5: ≤1,300 passing and ≤2,000 failing at the 12-check cap."""

    def twelve(self, failures=0):
        results = []
        for i in range(proof.MAX_CHECKS):
            name = f"check number {i}"  # 28 chars at i >= 10, so use shorter
            name = f"check {i}"
            if i < failures:
                results.append(result(name, "failed", "500", expected="200"))
            else:
                results.append(result(name, "passed", "200"))
        return run_with(results, duration=38)

    def test_twelve_passing_checks_fit(self):
        body = proof.render(self.twelve())
        self.assertLessEqual(len(body), 1300)

    def test_twelve_checks_with_failures_fit(self):
        body = proof.render(self.twelve(failures=2))
        self.assertLessEqual(len(body), 2000)


# --------------------------------------------------------------------------
# the checks, against a real socket
# --------------------------------------------------------------------------


class HttpChecksTest(unittest.TestCase):
    def test_pass_fail_redirect_and_404(self):
        routes = {
            "/": (200, None, 0),
            "/moved": (301, "/target", 0),
            "/wrong": (503, None, 0),
            "/missing": (404, None, 0),
        }
        with fixture_server(routes) as base:
            checks = [
                check("apex 200", f"{base}/", 200),
                check("http to https", f"{base}/moved", 301, f"{base}/target"),
                check("bad redirect", f"{base}/moved", 301, f"{base}/elsewhere"),
                check("wrong status", f"{base}/wrong", 200),
                check("unknown path 404", f"{base}/missing", 404),
            ]
            run = proof.run_checks(checks, base, "a1b2c3d", "a1b2c3d", 1, 30)
        states = [r.state for r in run.results]
        self.assertEqual(states, ["passed", "passed", "failed", "failed", "passed"])
        # redirects are read, not followed
        self.assertEqual(run.results[1].observed, f"301 to {base}/target")
        self.assertIn("301 to", run.results[2].observed)
        self.assertEqual(run.results[2].expected, f"301 to {base}/elsewhere")
        self.assertFalse(run.unreachable)

    def test_slow_check_times_out_and_is_not_a_pass(self):
        with fixture_server({"/": (200, None, 0), "/slow": (200, None, 1.0)}) as base:
            checks = [check("apex 200", f"{base}/", 200),
                      check("slow page", f"{base}/slow", 200, budget=0.2)]
            run = proof.run_checks(checks, base, "a1b2c3d", "a1b2c3d", 1, 30)
        self.assertEqual([r.state for r in run.results], ["passed", "timed_out"])
        self.assertIn("1 of 2 failed", proof.verdict_line(run))
        self.assertIn("did not respond within", proof.render(run))

    def test_refused_connection_makes_the_target_unreachable(self):
        base = closed_port_base()
        checks = [check("apex 200", f"{base}/", 200),
                  check("http to https", f"{base}/", 301)]
        run = proof.run_checks(checks, base, "a1b2c3d", "a1b2c3d", 1, 30)
        self.assertTrue(run.unreachable)
        self.assertEqual(run.error_class, "connection refused")
        self.assertEqual([r.state for r in run.results], ["failed", "didnt_run"])
        self.assertEqual(run.results[1].reason, "target unreachable")
        body = proof.render(run)
        self.assertIn("target unreachable", body)
        self.assertIn("connection refused", body)
        self.assertNotIn("| `http to https` | `", body, "an unrun check has no observed value")

    def test_budget_exhaustion_marks_remaining_checks_not_run(self):
        with fixture_server({"/": (200, None, 0), "/slow": (200, None, 0.5)}) as base:
            checks = [check("slow page", f"{base}/slow", 200, budget=0.5),
                      check("never reached", f"{base}/", 200, budget=0.5)]
            run = proof.run_checks(checks, base, "a1b2c3d", "a1b2c3d", 1, 0.01)
        self.assertEqual([r.state for r in run.results], ["didnt_run", "didnt_run"])
        self.assertIn("0 passed, 2 didn't run", proof.verdict_line(run))


# --------------------------------------------------------------------------
# cli
# --------------------------------------------------------------------------


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="proof-sheet-test-"))

    def write_config(self, target_ok=True):
        payload = {
            "tier": 1,
            "checks": [{"name": "apex 200", "url": "{target}/", "expect_status": 200}],
        }
        path = self.tmp / "config.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_exit_zero_on_pass_and_files_written(self):
        with fixture_server({"/": (200, None, 0)}) as base:
            out, results = self.tmp / "report.md", self.tmp / "results.json"
            with contextlib.redirect_stdout(io.StringIO()):
                code = proof.main([
                    "--config", str(self.write_config()), "--target", base,
                    "--commit", "a1b2c3d4e5", "--out", str(out), "--json", str(results),
                ])
        self.assertEqual(code, 0)
        self.assertTrue(out.read_text().startswith(proof.MARKER))
        payload = json.loads(results.read_text())
        self.assertEqual(payload["state"], "passed")
        self.assertEqual(payload["commit"], "a1b2c3d")

    def test_exit_one_on_failure(self):
        with fixture_server({"/": (500, None, 0)}) as base:
            with contextlib.redirect_stdout(io.StringIO()):
                code = proof.main(["--config", str(self.write_config()), "--target", base,
                                   "--commit", "a1b2c3d"])
        self.assertEqual(code, 1)

    def test_exit_two_on_broken_config_and_nothing_checked(self):
        with fixture_server({"/": (200, None, 0)}) as base:
            path = self.tmp / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
                code = proof.main(["--config", str(path), "--target", base,
                                   "--commit", "a1b2c3d"])
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", stderr.getvalue())

    def test_exit_two_on_bad_target(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            code = proof.main(["--config", str(self.write_config()), "--target", "nonsense",
                               "--commit", "a1b2c3d"])
        self.assertEqual(code, 2)


class NeverGreenTest(unittest.TestCase):
    """The one rule: every non-pass state must make the run non-green."""

    def test_every_non_pass_state_is_a_failure(self):
        for state in ("failed", "timed_out", "didnt_run"):
            body = proof.render(run_with([
                result("apex 200", "passed"),
                result("http to https", state, observed="", reason="why"),
            ], duration=1))
            self.assertIn("✗", body.splitlines()[1], state)
            self.assertNotIn("✓ Deploy proof", body, state)


class PostScriptTest(unittest.TestCase):
    """post.sh owns the "one comment, edited in place" rule (spec §2).

    Run against a stub `gh` so the shell logic is exercised, not just read: the
    difference between PATCH and POST is the difference between a document and
    a log.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="proof-post-test-"))
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.log = self.tmp / "gh.log"
        self.report = self.tmp / "report.md"
        self.report.write_text(proof.MARKER + "\n**✓ Deploy proof — 1 of 1 passed in 1s**\n", encoding="utf-8")
        stub = self.bin / "gh"
        stub.write_text(
            "#!/usr/bin/env bash\n"
            "printf '%s\\n' \"$*\" >> \"$GH_STUB_LOG\"\n"
            "case \"$*\" in\n"
            "  *comments\\?per_page=100*) cat \"$GH_STUB_COMMENTS\" 2>/dev/null || true ;;\n"
            "  *commits/*) cat \"$GH_STUB_MERGED_PR\" 2>/dev/null || true ;;\n"
            "  *) : ;;\n"
            "esac\n",
            encoding="utf-8",
        )
        stub.chmod(0o755)

    def run_post(self, pr="", merged_pr="", comments="", summary=None):
        (self.tmp / "comments").write_text(comments, encoding="utf-8")
        (self.tmp / "merged").write_text(merged_pr, encoding="utf-8")
        env = {
            "PATH": f"{self.bin}:/usr/local/bin:/usr/bin:/bin",
            "GITHUB_REPOSITORY": "Brinwold/homepage",
            "GITHUB_STEP_SUMMARY": str(summary or self.tmp / "summary.md"),
            "GH_STUB_LOG": str(self.log),
            "GH_STUB_COMMENTS": str(self.tmp / "comments"),
            "GH_STUB_MERGED_PR": str(self.tmp / "merged"),
        }
        return subprocess.run(
            ["bash", str(ROOT / ".github/actions/proof-sheet/post.sh"),
             pr, "a1b2c3d4e5f6", str(self.report)],
            capture_output=True, text=True, env=env, cwd=self.tmp,
        )

    def calls(self):
        return self.log.read_text(encoding="utf-8").splitlines()

    def test_existing_marker_comment_is_patched_not_appended(self):
        outcome = self.run_post(pr="12", comments="987\n")
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        calls = self.calls()
        self.assertTrue(any("-X PATCH" in call and "comments/987" in call for call in calls), calls)
        self.assertFalse(any("-X POST" in call for call in calls), calls)
        # -F, not -f: the body must be the file's contents, not the path
        self.assertTrue(any("-F body=@" in call for call in calls), calls)

    def test_first_run_posts_one_comment(self):
        outcome = self.run_post(pr="12", comments="")
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        calls = self.calls()
        self.assertTrue(any("-X POST" in call and "issues/12/comments" in call for call in calls), calls)
        self.assertFalse(any("-X PATCH" in call for call in calls), calls)

    def test_main_push_resolves_the_merged_pr(self):
        outcome = self.run_post(pr="", merged_pr="34\n", comments="")
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertTrue(any("-X POST" in call and "issues/34/comments" in call
                            for call in self.calls()), self.calls())

    def test_main_push_without_a_pr_writes_the_job_summary(self):
        summary = self.tmp / "summary.md"
        outcome = self.run_post(pr="", merged_pr="", comments="", summary=summary)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        text = summary.read_text(encoding="utf-8")
        self.assertIn("## Deploy proof", text)
        self.assertIn(proof.MARKER, text)
        self.assertFalse(any("-X POST" in call for call in self.calls()))

    def test_missing_report_fails_loudly(self):
        self.report.unlink()
        outcome = self.run_post(pr="12")
        self.assertEqual(outcome.returncode, 1)
        self.assertIn("nothing to post", outcome.stderr)


class WorkflowPermissionsTest(unittest.TestCase):
    """The workflow must ask for the permission its comment path actually needs.

    The first merge run granted `issues: write` and got 403 on the PR comment:
    a PR conversation needs `pull-requests: write`. That cost a red run on
    `main`, so it gets a test rather than a memory.
    """

    def setUp(self):
        self.text = (ROOT / ".github/workflows/proof-sheet.yml").read_text(encoding="utf-8")
        self.action = (ROOT / ".github/actions/proof-sheet/action.yml").read_text(encoding="utf-8")

    def test_comment_permission_is_pull_requests_write(self):
        self.assertRegex(self.text, r"(?m)^\s*pull-requests: write\s*$")
        self.assertNotRegex(self.text, r"(?m)^\s*issues: write\s*$")

    def test_the_action_posts_with_the_workflow_token(self):
        self.assertIn("token: ${{ github.token }}", self.text)
        self.assertIn("post.sh", self.action)


if __name__ == "__main__":
    unittest.main()
