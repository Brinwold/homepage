#!/usr/bin/env python3
"""Deploy proof sheet, tier 1: HTTP checks -> one report comment (#46).

The product is one comment that says whether the deploy still does the thing.
The format is owned by `designs/proof-sheet-report.md`; the wording by
`designs/proof-sheet-report-copy.md`. If a string here disagrees with the copy
file, this file is wrong.

This script is the whole engine: it reads a config file, makes the checks with
the standard library only (no dependencies, no build step, nothing to install),
and renders the markdown. Posting the comment is `post.sh` next to the action
in `.github/actions/proof-sheet/` — the renderer stays pure so it can be tested
without a network or a token.

The one rule everything follows from: **unknown is never green.** A check that
could not run is not a pass, and the verdict line can never say otherwise.

Usage:
    python3 scripts/proof-sheet.py --config proof-sheet.json \
        --target https://brinwold.com --commit a1b2c3d4

Exit codes:
    0  every check passed
    1  something failed, timed out, didn't run, or the target was unreachable
    2  the config or the invocation is broken (nothing was checked)

`--out` writes the comment body; `--json` writes the machine-readable result.
Both are optional; the report always goes to stdout as well.
"""

from __future__ import annotations

import argparse
import json
import socket
import ssl
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

MARKER = "<!-- proof-sheet -->"

# Structural limits from the spec (§5). A 13th check is a config doing
# monitoring's job, and a 29-character name wraps the column on a 360px screen.
MAX_CHECKS = 12
NAME_MAX = 28

# U3 stops at three bullets and points at the run (§5, length budget). The
# reader who stopped after line 3 already has the answer.
MAX_BULLETS = 3

TIER_NAMES = {1: "HTTP", 2: "HTTP and browser"}

# Exact strings, quoted from designs/proof-sheet-report-copy.md. Do not
# paraphrase these; the copy file is authoritative.
VERDICT_PASS = "✓ Deploy proof — {passed} of {total} passed in {duration}"
VERDICT_FAIL = "✗ Deploy proof — {failed} of {total} failed in {duration}"
VERDICT_NOT_RUN = "✗ Deploy proof — {passed} passed, {not_run} didn't run"
VERDICT_UNREACHABLE = "✗ Deploy proof — target unreachable in {duration}"
VERDICT_TIMEOUTS = "✗ Deploy proof — {total} of {total} timed out in {duration}"

BULLET_FAILED = "{check} returned {observed}. Expected {expected} within {budget}."
BULLET_TIMEOUT = "{check} did not respond within {budget}."
BULLET_NOT_RUN = "{check} didn't run — {reason}."
BULLET_UNREACHABLE = "No connection to {target} in {duration} — {error_class}."
BULLET_OVERFLOW = "And {n} more — see the run."

FOOTER = "Reproduce locally: {command}"


class ConfigError(Exception):
    """The config cannot be run. Nothing was checked; exit code 2."""


@dataclass(frozen=True)
class Check:
    name: str
    url: str  # already expanded against the target
    expect_status: int
    expect_location: str | None
    budget_s: float


@dataclass
class Result:
    name: str
    state: str  # passed | failed | timed_out | didnt_run
    observed: str = ""
    elapsed_ms: int = 0
    reason: str = ""
    expected: str = ""
    budget_s: float = 0.0
    # Set only when there was no HTTP response at all (DNS, refused, TLS).
    error_class: str = ""


@dataclass
class Run:
    target: str
    commit: str
    head: str
    tier: int
    duration_s: float
    results: list[Result] = field(default_factory=list)
    unreachable: bool = False
    error_class: str = ""


# --------------------------------------------------------------------------
# config
# --------------------------------------------------------------------------


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise ConfigError(message)


def _fmt_seconds(value: float) -> str:
    """`214ms` under a second, `1.4s` over it, never minutes (copy file)."""
    if value < 1.0:
        return f"{int(round(value * 1000))}ms"
    return f"{round(value, 1):g}s"


def _fmt_duration(seconds: float) -> str:
    """One decimal at most: `38s`, `41.2s`."""
    return f"{round(seconds, 1):g}s"


def _normalise_target(target: str) -> str:
    target = target.strip().rstrip("/")
    parts = urlsplit(target)
    _require(
        parts.scheme in ("http", "https") and bool(parts.netloc),
        f"target must be an http(s) URL, got {target!r}",
    )
    _require(not parts.path and not parts.query and not parts.fragment,
             f"target must be a bare scheme://host, got {target!r}")
    return target


def _expand(template: str, target: str) -> str:
    host = urlsplit(target).netloc
    return template.replace("{target}", target).replace("{host}", host)


def load_config(path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"no such config: {path}") from None
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path} is not valid JSON: {exc}") from None

    _require(isinstance(raw, dict), "the config must be a JSON object")
    allowed = {"tier", "duration_budget_s", "checks"}
    unknown = sorted(set(raw) - allowed)
    _require(not unknown, f"unknown config key(s): {', '.join(unknown)}")

    tier = raw.get("tier", 1)
    _require(tier in TIER_NAMES, f"tier must be 1 or 2, got {tier!r}")
    budget = raw.get("duration_budget_s", 120)
    _require(isinstance(budget, (int, float)) and budget > 0,
             "duration_budget_s must be a positive number")

    checks = raw.get("checks")
    _require(isinstance(checks, list) and bool(checks), "checks must be a non-empty list")
    _require(len(checks) <= MAX_CHECKS,
             f"{len(checks)} checks: the cap is {MAX_CHECKS} (spec §5)")

    for index, check in enumerate(checks):
        where = f"checks[{index}]"
        _require(isinstance(check, dict), f"{where} must be an object")
        extra = sorted(set(check) - {"name", "url", "expect_status", "expect_location", "budget_s"})
        _require(not extra, f"{where} has unknown key(s): {', '.join(extra)}")
        name = check.get("name")
        _require(isinstance(name, str) and name.strip() != "", f"{where}.name is required")
        _require(len(name) <= NAME_MAX,
                 f"{where}.name is {len(name)} chars; the cap is {NAME_MAX} (spec §5)")
        _require("`" not in name and "|" not in name,
                 f"{where}.name may not contain a backtick or a pipe")
        url = check.get("url")
        _require(isinstance(url, str) and url.strip() != "", f"{where}.url is required")
        status = check.get("expect_status")
        _require(isinstance(status, int) and 100 <= status <= 599,
                 f"{where}.expect_status must be an HTTP status code")
        location = check.get("expect_location")
        _require(location is None or (isinstance(location, str) and location.strip() != ""),
                 f"{where}.expect_location must be a URL string when present")
        per_check = check.get("budget_s", 4)
        _require(isinstance(per_check, (int, float)) and per_check > 0,
                 f"{where}.budget_s must be a positive number")
    return raw


def build_checks(config: dict[str, Any], target: str) -> list[Check]:
    checks = []
    for raw in config["checks"]:
        url = _expand(raw["url"], target)
        parts = urlsplit(url)
        _require(parts.scheme in ("http", "https") and bool(parts.netloc),
                 f"check {raw['name']!r} expanded to something that is not a URL: {url!r}")
        location = raw.get("expect_location")
        if location is not None:
            location = _expand(location, target)
        checks.append(
            Check(
                name=raw["name"],
                url=url,
                expect_status=raw["expect_status"],
                expect_location=location,
                budget_s=float(raw.get("budget_s", 4)),
            )
        )
    return checks


# --------------------------------------------------------------------------
# probing
# --------------------------------------------------------------------------


class ProbeError(Exception):
    """No HTTP response at all: the class goes in the failure bullet."""

    def __init__(self, error_class: str, timeout: bool = False) -> None:
        super().__init__(error_class)
        self.error_class = error_class
        self.timeout = timeout


def _classify(exc: BaseException) -> ProbeError:
    if isinstance(exc, ProbeError):
        return exc
    if isinstance(exc, socket.gaierror):
        return ProbeError("DNS lookup failed")
    if isinstance(exc, ConnectionRefusedError):
        return ProbeError("connection refused")
    if isinstance(exc, ssl.SSLCertVerificationError):
        text = str(exc).lower()
        if "expired" in text:
            return ProbeError("certificate expired")
        return ProbeError("TLS handshake failed")
    if isinstance(exc, ssl.SSLError):
        return ProbeError("TLS handshake failed")
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return ProbeError("no response", timeout=True)
    # Not one of the four classes: quote the first line and nothing else.
    first = str(exc).strip().splitlines()[0] if str(exc).strip() else exc.__class__.__name__
    return ProbeError(first)


def _request(url: str, budget_s: float) -> tuple[int, str | None]:
    """One GET, no redirect following, honest timeout. Returns (status, location)."""
    import http.client

    parts = urlsplit(url)
    host = parts.hostname or ""
    port = parts.port
    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    if parts.scheme == "https":
        conn: http.client.HTTPConnection = http.client.HTTPSConnection(
            host, port, timeout=budget_s, context=ssl.create_default_context()
        )
    else:
        conn = http.client.HTTPConnection(host, port, timeout=budget_s)
    try:
        conn.request("GET", path, headers={
            "User-Agent": "brinwold-proof-sheet/1 (+https://brinwold.com)",
            "Accept": "*/*",
        })
        response = conn.getresponse()
        status = response.status
        location = response.getheader("Location")
        # RFC 9110 allows a relative Location; resolve it the way a browser
        # would so the report compares one absolute URL with another. If it is
        # already absolute, urljoin leaves it alone.
        if location:
            location = urljoin(url, location)
        return status, location
    finally:
        conn.close()


def _probe(check: Check, budget_s: float) -> Result:
    started = time.monotonic()
    try:
        status, location = _request(check.url, budget_s)
    except BaseException as exc:  # noqa: BLE001 - every failure becomes a result, never a crash
        error = _classify(exc)
        elapsed = int(round((time.monotonic() - started) * 1000))
        if error.timeout:
            return Result(
                name=check.name,
                state="timed_out",
                observed="no response",
                elapsed_ms=elapsed,
                reason=error.error_class,
                expected=_expected(check),
                budget_s=check.budget_s,
            )
        # A connection-class failure on the first check is what makes a target
        # unreachable; run_checks reads error_class to decide.
        return _connection_failure(check, error, elapsed)

    elapsed = int(round((time.monotonic() - started) * 1000))
    observed = str(status)
    if location:
        observed = f"{status} to {location}"
    ok = status == check.expect_status
    if ok and check.expect_location is not None:
        ok = (location or "") == check.expect_location
        if not ok:
            observed = f"{status} to {location or '(no Location header)'}"
    return Result(
        name=check.name,
        state="passed" if ok else "failed",
        observed=observed,
        elapsed_ms=elapsed,
        expected=_expected(check),
        budget_s=check.budget_s,
    )


def _connection_failure(check: Check, error: ProbeError, elapsed_ms: int) -> Result:
    return Result(
        name=check.name,
        state="failed",
        observed=error.error_class,
        elapsed_ms=elapsed_ms,
        reason=error.error_class,
        expected=_expected(check),
        budget_s=check.budget_s,
        error_class=error.error_class,
    )


def _expected(check: Check) -> str:
    if check.expect_location is not None:
        return f"{check.expect_status} to {check.expect_location}"
    return str(check.expect_status)


def run_checks(checks: list[Check], target: str, commit: str, head: str,
               tier: int, total_budget_s: float) -> Run:
    started = time.monotonic()
    run = Run(target=target, commit=commit, head=head, tier=tier, duration_s=0.0)

    for index, check in enumerate(checks):
        remaining = total_budget_s - (time.monotonic() - started)
        if remaining <= 0.05:
            run.results.append(Result(
                name=check.name,
                state="didnt_run",
                reason="the job ran out of time before this step",
                expected=_expected(check),
                budget_s=check.budget_s,
            ))
            continue

        result = _probe(check, min(check.budget_s, remaining))

        # First check and no HTTP response at all: the target itself is
        # unreachable. One bullet, and nothing after it pretends to have run.
        if index == 0 and result.error_class:
            run.unreachable = True
            run.error_class = result.error_class
            run.results.append(result)
            for rest in checks[1:]:
                run.results.append(Result(
                    name=rest.name,
                    state="didnt_run",
                    reason="target unreachable",
                    expected=_expected(rest),
                    budget_s=rest.budget_s,
                ))
            break
        run.results.append(result)

    run.duration_s = time.monotonic() - started
    return run


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------


def _counts(run: Run) -> tuple[int, int, int, int]:
    passed = sum(1 for r in run.results if r.state == "passed")
    failed = sum(1 for r in run.results if r.state in ("failed", "timed_out"))
    not_run = sum(1 for r in run.results if r.state == "didnt_run")
    total = len(run.results)
    return passed, failed, not_run, total


def verdict_line(run: Run) -> str:
    passed, failed, not_run, total = _counts(run)
    duration = _fmt_duration(run.duration_s)
    if run.unreachable:
        return VERDICT_UNREACHABLE.format(duration=duration)
    if not_run:
        return VERDICT_NOT_RUN.format(passed=passed, not_run=not_run)
    if failed:
        if all(r.state == "timed_out" for r in run.results):
            return VERDICT_TIMEOUTS.format(total=total, duration=duration)
        return VERDICT_FAIL.format(failed=failed, total=total, duration=duration)
    return VERDICT_PASS.format(passed=passed, total=total, duration=duration)


def _bullets(run: Run) -> list[str]:
    duration = _fmt_duration(run.duration_s)
    if run.unreachable:
        return [BULLET_UNREACHABLE.format(
            target=f"`{run.target}`", duration=duration, error_class=run.error_class
        )]
    bullets = []
    for result in run.results:
        name = f"`{result.name}`"
        if result.state == "failed":
            bullets.append(BULLET_FAILED.format(
                check=name,
                observed=f"`{result.observed}`",
                expected=f"`{result.expected}`",
                budget=f"`{_fmt_duration(result.budget_s)}`",
            ))
        elif result.state == "timed_out":
            bullets.append(BULLET_TIMEOUT.format(
                check=name, budget=f"`{_fmt_duration(result.budget_s)}`"
            ))
        elif result.state == "didnt_run":
            bullets.append(BULLET_NOT_RUN.format(check=name, reason=result.reason))
    if len(bullets) > MAX_BULLETS:
        bullets = bullets[:MAX_BULLETS] + [BULLET_OVERFLOW.format(n=len(bullets) - MAX_BULLETS)]
    return bullets


def _row(result: Result) -> str:
    name = f"`{result.name}`"
    if result.state == "passed":
        return f"| {name} | `{result.observed}` · passed | `{_fmt_seconds(result.elapsed_ms / 1000)}` |"
    if result.state == "failed":
        return f"| {name} | `{result.observed}` · failed | `{_fmt_seconds(result.elapsed_ms / 1000)}` |"
    if result.state == "timed_out":
        return f"| {name} | `no response` · failed | `{_fmt_seconds(result.elapsed_ms / 1000)}` |"
    return f"| {name} | didn't run | {result.reason} |"


def render(run: Run, run_url: str = "", reproduce: str = "") -> str:
    lines: list[str] = [MARKER]

    verdict = f"**{verdict_line(run)}**"
    if run_url:
        verdict = f"{verdict} · [run]({run_url})"
    lines.append(verdict)

    commit = f"`{run.commit}`"
    if run.head and run.head != run.commit:
        commit = f"{commit} — superseded by `{run.head}`"
    tier_name = TIER_NAMES.get(run.tier, "HTTP")
    lines.append(f"`{run.target}` · {commit} · tier {run.tier}, {tier_name} · {_fmt_duration(run.duration_s)}")

    bullets = _bullets(run)
    if bullets:
        lines.append("")
        lines.extend(f"- {bullet}" for bullet in bullets)

    lines.append("")
    lines.append("| check | result | time |")
    lines.append("|---|---|---:|")
    lines.extend(_row(result) for result in run.results)

    if reproduce:
        lines.append("")
        lines.append(FOOTER.format(command=f"`{reproduce}`"))

    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# cli
# --------------------------------------------------------------------------


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the tier-1 deploy proof checks and render the report.")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--target", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--head", default="")
    parser.add_argument("--run-url", default="")
    parser.add_argument("--reproduce", default="")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--json", type=Path, dest="json_out")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    try:
        target = _normalise_target(args.target)
        config = load_config(args.config)
        checks = build_checks(config, target)
    except ConfigError as exc:
        print(f"proof-sheet: {exc}", file=sys.stderr)
        return 2

    run = run_checks(
        checks,
        target=target,
        commit=args.commit[:7],
        head=args.head[:7],
        tier=config["tier"],
        total_budget_s=float(config.get("duration_budget_s", 120)),
    )
    body = render(run, run_url=args.run_url, reproduce=args.reproduce)
    print(body, end="")

    if args.out:
        args.out.write_text(body, encoding="utf-8")
    if args.json_out:
        payload = {
            "state": "passed" if not any(r.state != "passed" for r in run.results) else "failed",
            "unreachable": run.unreachable,
            "target": run.target,
            "commit": run.commit,
            "head": run.head,
            "tier": run.tier,
            "duration_s": round(run.duration_s, 2),
            "checks": [
                {
                    "name": r.name,
                    "state": r.state,
                    "observed": r.observed,
                    "elapsed_ms": r.elapsed_ms,
                    "reason": r.reason,
                    "expected": r.expected,
                }
                for r in run.results
            ],
        }
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    return 0 if all(r.state == "passed" for r in run.results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
