#!/usr/bin/env python3
"""Integrity check for a static site: internal links, assets, fragments, markup.

No build step here, so this is not a compile check. It answers one question:
does every promise this HTML makes about a file or an anchor actually resolve?

Checks, per document:
  link   <a href> / <area href> that points inside the site -> file exists
  asset  <img|script|link|source|video|audio|iframe src|href> -> file exists
  anchor onclick fragment -> the target document defines that id
  id     duplicate id in one document (breaks fragments and label/for)
  markup unclosed, mismatched or stray tags

External URLs are NOT fetched. CI has no reason to depend on someone else's
uptime, and a network check is the slowest, flakiest thing in a 2-minute budget.
`scripts/check-external-links.py`-style work, if we ever want it, belongs in a
nightly job, not on pull_request.

Usage:
  python3 scripts/check-integrity.py [ROOT ...]     # default: public

Exit 1 on any problem, printing `file:line: kind: message` plus GitHub
annotations so the failure lands on the diff.
"""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

# Tags that close an open <p> when they start.
P_CLOSERS = {
    "address", "article", "aside", "blockquote", "details", "div", "dl",
    "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2", "h3",
    "h4", "h5", "h6", "header", "hgroup", "hr", "main", "menu", "nav", "ol",
    "p", "pre", "section", "table", "ul",
}

# start tag -> open tags it implicitly closes when they are on top of the stack
IMPLICIT = {
    "li": {"li"},
    "dt": {"dt", "dd"},
    "dd": {"dt", "dd"},
    "tr": {"tr", "td", "th"},
    "td": {"td", "th"},
    "th": {"td", "th"},
    "option": {"option"},
    "optgroup": {"option", "optgroup"},
    "thead": {"tr", "td", "th", "thead", "tbody", "tfoot"},
    "tbody": {"tr", "td", "th", "thead", "tbody", "tfoot"},
    "tfoot": {"tr", "td", "th", "thead", "tbody", "tfoot"},
}

# src-ish attributes worth resolving, by element
SRC_ATTRS = {
    "img": ("src", "srcset"),
    "script": ("src",),
    "link": ("href",),
    "source": ("src", "srcset"),
    "video": ("src", "poster"),
    "audio": ("src",),
    "iframe": ("src",),
    "embed": ("src",),
    "track": ("src",),
}


class Doc(HTMLParser):
    def __init__(self, path: Path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.stack: list[tuple[str, int]] = []
        self.ids: dict[str, int] = {}
        self.refs: list[tuple[str, str, int]] = []  # (kind, value, line)
        self.problems: list[tuple[int, str, str]] = []  # (line, kind, message)

    # -- helpers ---------------------------------------------------------
    def _pos(self) -> int:
        return self.getpos()[0]

    def _add_ref(self, kind: str, value: str | None) -> None:
        if not value:
            return
        for part in value.split(","):
            part = part.strip()
            if not part:
                continue
            # srcset entries are "url [descriptor]"
            url = part.split()[0]
            if url:
                self.refs.append((kind, url, self._pos()))

    # -- parser hooks ----------------------------------------------------
    def handle_starttag(self, tag, attrs):
        line = self._pos()
        a = {k: v for k, v in attrs}

        if tag in P_CLOSERS:
            while self.stack and self.stack[-1][0] == "p":
                self.stack.pop()
        closers = IMPLICIT.get(tag)
        if closers:
            while self.stack and self.stack[-1][0] in closers:
                self.stack.pop()

        if "id" in a:
            ident = a["id"]
            if ident in self.ids:
                self.problems.append(
                    (line, "id", f'duplicate id "{ident}" (first at line {self.ids[ident]})')
                )
            else:
                self.ids[ident] = line

        if tag in ("a", "area"):
            self._add_ref("link", a.get("href"))
        for attr in SRC_ATTRS.get(tag, ()):
            value = a.get(attr)
            if attr == "srcset":
                self._add_ref("asset", value)
            else:
                self._add_ref("asset", value)

        if tag in VOID:
            return

        # HTML lets these close implicitly; we popped the ones we could.
        if tag == "p" and self.stack and self.stack[-1][0] == "p":
            self.problems.append(
                (line, "markup", "nested <p>; the previous one was never closed")
            )

        self.stack.append((tag, line))

    def handle_startendtag(self, tag, attrs):
        # self-closing syntax: treat as a complete element
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        line = self._pos()
        if tag in VOID:
            return
        if not any(t == tag for t, _ in self.stack):
            self.problems.append((line, "markup", f"stray </{tag}>: nothing is open"))
            return
        while self.stack:
            open_tag, open_line = self.stack.pop()
            if open_tag == tag:
                return
            self.problems.append(
                (open_line, "markup", f"<{open_tag}> opened here is never closed (closed by </{tag}>)")
            )

    def close(self):
        super().close()
        while self.stack:
            open_tag, open_line = self.stack.pop()
            self.problems.append((open_line, "markup", f"<{open_tag}> is never closed"))


def resolve(root: Path, doc: Path, url: str) -> tuple[str, Path | None, str | None]:
    """Return (kind_hint, target_file, fragment) for an in-site URL."""
    if url.startswith(("#", "//")):
        return ("skip", None, None) if url == "#" else ("self", doc, url[1:])
    parts = urlsplit(url)
    if parts.scheme or url.startswith("mailto:"):
        return "external", None, None
    path = unquote(parts.path)
    if not path:
        return "self", doc, parts.fragment
    target = (root / path.lstrip("/")).resolve()
    if path.endswith("/"):
        target = target / "index.html"
    elif target.is_dir():
        target = target / "index.html"
    elif not target.suffix:
        # extensionless route: allow foo -> foo/index.html or foo.html
        for cand in (target / "index.html", target.with_suffix(".html")):
            if cand.is_file():
                return "file", cand, parts.fragment
    return "file", target, parts.fragment


def check(roots: list[Path], docs: dict[Path, Doc], owner: dict[Path, Path]) -> list[tuple[str, str, int, str]]:
    problems: list[tuple[str, str, int, str]] = []
    for doc, parsed in docs.items():
        root = owner[doc]
        rel = doc.relative_to(root)
        for kind, value, line in parsed.refs:
            verdict, target, fragment = resolve(root, doc, value)
            if verdict == "external":
                continue
            if verdict == "file" and target is not None:
                if not target.is_file():
                    # never leak the absolute path into CI output
                    try:
                        shown = target.relative_to(root.parent)
                    except ValueError:
                        shown = target
                    problems.append((str(rel), kind, line, f'{value} -> {shown} does not exist'))
                    continue
            if fragment and target is not None:
                other = docs.get(target.resolve())
                if other is None:
                    # a non-HTML target cannot define a fragment; that is fine
                    continue
                if fragment not in other.ids:
                    problems.append(
                        (str(rel), "anchor", line, f'{value} -> {target.name} has no id "{fragment}"')
                    )
        for line, kind, message in parsed.problems:
            problems.append((str(rel), kind, line, message))
    return problems


def main(argv: list[str]) -> int:
    roots = [Path(a).resolve() for a in argv[1:]] or [Path("public").resolve()]
    missing = [str(r) for r in roots if not r.is_dir()]
    if missing:
        print(f"check-integrity: no such directory: {', '.join(missing)}", file=sys.stderr)
        return 2

    docs: dict[Path, Doc] = {}
    owner: dict[Path, Path] = {}
    pages = 0
    for root in roots:
        for path in sorted(root.rglob("*.html")):
            parsed = Doc(path)
            parsed.feed(path.read_text(encoding="utf-8"))
            parsed.close()
            docs[path.resolve()] = parsed
            owner[path.resolve()] = root
            pages += 1

    if not pages:
        print("check-integrity: no .html under " + ", ".join(str(r) for r in roots), file=sys.stderr)
        return 2

    problems = check(roots, docs, owner)
    problems.sort(key=lambda p: (p[0], p[2]))
    refs = sum(len(d.refs) for d in docs.values())

    for rel, kind, line, message in problems:
        print(f"{rel}:{line}: {kind}: {message}")
        print(f"::error file={rel},line={line}::{kind}: {message}")

    scanned = ", ".join(f"{len(list(r.rglob('*.html')))} pages" for r in roots)
    print(f"\n{scanned}, {refs} references, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
