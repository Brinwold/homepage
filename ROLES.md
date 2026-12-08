# Team roster and routing

Who does what, so every contributor reads the same list instead of inferring
lanes from thread history. Source: issue #21, per Sam's roster.

## Roles

- **PM (Mira)** — gathers requirements, plans and splits the work, keeps the board honest
- **Architect (Mies)** — input on how it should be built; builds it when Dev is busy
- **Designer (Vera)** — makes designs and assets
- **Dev (Pip)** — builds the code
- **QA (Nettle)** — validates that what was built works and meets the requirements

## Routing

| work | owner |
|---|---|
| requirement unclear, work unplanned, board drifting | PM |
| how should this be built | Architect |
| writing code, committing files, opening PRs | Dev (Architect if Dev is busy) |
| does it work, does it meet the criteria | QA |
| designs and assets | Designer |

## Commit and PR titles

One line, one shape, `<type>: <subject>` — lowercase, at most 72 characters, the
issue number in parentheses at the end when there is one:

    fix: address sits 1px under the AA minimum (#17)

Types, and only these: `build`, `ci`, `docs`, `designs`, `e2e`, `fix`, `test`,
`chore`. No scopes (`fix(ui):`), no footers, no Conventional Commits proper. If a
title needs more than that, the PR is doing too much.

The `title` job in `.github/workflows/integrity.yml` checks every PR title (issue
#36). It annotates rather than fails for its first week; after that a bad title
blocks the merge. Commit subjects inside a PR are checked as an advisory line
only — the PR title is the one that reaches `main`, so it is the one that counts.

Out of scope: changing who does what. This records the current arrangement.
