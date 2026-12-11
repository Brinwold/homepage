# Deploy proof sheet — report copy

Authoritative for wording. `designs/proof-sheet-report.md` owns structure and tone; this
file owns the exact strings. If a string here and a string in the renderer disagree, the
renderer is wrong.

Placeholders are `{like_this}` and are the only parts a renderer substitutes.

## Verdict line (U1)

| state | string |
|---|---|
| all pass | `✓ Deploy proof — {passed} of {total} passed in {duration}` |
| some fail | `✗ Deploy proof — {failed} of {total} failed in {duration}` |
| some didn't run | `✗ Deploy proof — {passed} passed, {not_run} didn't run` |
| target unreachable | `✗ Deploy proof — target unreachable in {duration}` |
| every check timed out | `✗ Deploy proof — {total} of {total} timed out in {duration}` |

`{duration}` is seconds, one decimal at most, never a trailing zero: `38s`, `41.2s`.

## Scope line (U2)

`{target} · {commit} · tier {n}, {tier_name} · {duration}`

- `{target}` — the URL that was checked, monospace, no trailing slash.
- `{commit}` — 7 characters, monospace, followed by ` — superseded by {head}` when the
  checked commit is not the branch head.
- `{tier_name}` — `HTTP` for tier 1, `HTTP and browser` for tier 2.

## What-broke bullets (U3)

| case | string |
|---|---|
| wrong status | `{check} returned {observed}. Expected {expected} within {budget}.` |
| wrong shape | `{check} answered, but {field} was {observed}. Expected {expected}.` |
| timeout | `{check} did not respond within {budget}.` |
| step didn't run | `{check} didn't run — {reason}.` |
| target unreachable | `No connection to {target} in {duration} — {error_class}.` |
| over the character budget | `And {n} more — see the run.` |

`{error_class}` is one of: `DNS lookup failed`, `connection refused`, `TLS handshake
failed`, `certificate expired`. If it is none of those, quote the first line of the error
and nothing else.

## Table cells (U4)

- result, passed: `{observed} · passed` — or `{n} of {n} · passed` for a shape check.
- result, failed: `{observed} · failed` — the observed value, never a paraphrase.
- result, didn't run: `didn't run` plus the reason in column 3 in place of a time.
- result, skipped by config: `skipped — {reason}`, time column `—`.
- time: `214ms`, `1.4s`, `30s`. Under a second is milliseconds (`214ms`); otherwise
  seconds, one decimal at most and no trailing zero (`30s`, not `30.0s`; `41.2s`). Never
  a bare number, never minutes.

## Frame caption (U5)

`Last step: {step name} — {duration}` and, when there is a video,
`· [Video, {n}s]({url})`.

Alt text: `Screenshot of {target} after {step name}.` — nothing else, no verdict, no
description of the layout.

## Footer (U6)

`Reproduce locally: {command}` — the command is quoted exactly as the action ran it, so
there is one source for it. Omitted entirely if unknown; never a placeholder.

## Voice rules

1. Numbers with units. `41s`, not "slow"; `502`, not "an error".
2. Sentence case. No exclamation marks. No emoji.
3. Never repeat the platform's word for the result. "The deploy succeeded" is the claim
   this product exists to test, not a thing the report says.
4. Say what happened and what was expected. No advice, no "try redeploying".
5. No blame and no cheer: no "your deploy broke", no "All good", no "Oops".
6. `didn't run` ≠ `skipped`. Skipped is a decision; didn't run is a failure to check.
7. Failures are bullets, not a wall of text, and one failure is one line.
