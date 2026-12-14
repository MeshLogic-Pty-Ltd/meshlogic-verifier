#!/usr/bin/env python3
"""Claim-wording check: blocks wording that over-claims what a verified bundle proves.

A bundle that verifies proves integrity and origin: the records are the ones that were sealed,
unaltered, and sealed no later than the time shown. It does not prove the records are complete or
accurate, or that a control worked. One "tamper-proof" or "audit-ready" in front of an auditor
discounts the whole method, so this is a blocking check, not a style note.

What it scans: every file git tracks, except binaries. Two things a plain line-by-line grep misses
are handled on purpose:
  * look-alike characters: text is NFKC-normalised (fullwidth letters and dashes become ASCII),
    invisible format characters (zero-width space/joiners, soft hyphen, BOM: Unicode category Cf)
    are removed, every dash (category Pd, e.g. U+2011 non-breaking hyphen, U+2014 em dash) and the
    minus sign U+2212 become "-", and every space separator becomes " ";
  * a phrase broken across a line wrap ("tamper-\\nproof", "audit\\nready") still matches, because
    runs of whitespace are collapsed before matching. A hit is reported at the line it starts on.

An exemption is a NAMED line, the NAMED phrase(s) it may contain, and a reason; never a pattern. A
second banned phrase added to an exempt line is still caught. The check cannot tell whose claim a
sentence makes, so each "this sentence states the rule, it does not make the claim" is a reviewed
decision. An exemption whose file or line has gone is itself a failure: a stale exemption would wave
through the next over-claim written in its place.

Exit status: 0 clean, 1 over-claim or stale exemption found, 2 the scan itself is broken.
Standard library only; Python 3.8+.
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
import sys
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, NamedTuple, Tuple

ROOT = Path(__file__).resolve().parent.parent


class Banned(NamedTuple):
    key: str
    pattern: "re.Pattern[str]"
    say_instead: str


# Matching runs on folded, collapsed text (see fold() and collapse()), so "-" here also covers the
# look-alike hyphens, and " " covers any run of whitespace including a line break. SEP allows the
# two words to be joined, hyphenated, spaced, or hyphenated at a line end ("tamper-" / "proof").
SEP = r"(?:-? ?)"

BANNED: Tuple[Banned, ...] = (
    Banned("tamper-proof", re.compile(r"tamper" + SEP + r"proof", re.I), "tamper-evident: alteration is detected, not prevented"),
    Banned("audit-ready", re.compile(r"audit" + SEP + r"ready", re.I), "ready for your auditor to test"),
    Banned("replaces-sampling", re.compile(r"replace[sd]? (?:audit )?(?:sampling|procedures)", re.I),
           "additional assurance alongside your existing procedures"),
    Banned("proves-compliance", re.compile(r"proves? compliance", re.I), "proves the record is intact and when it was sealed"),
    Banned("unforgeable", re.compile(r"unforgeable", re.I), "a forged or altered record fails verification"),
    Banned("blockchain", re.compile(r"blockchain", re.I), "signed, hash-chained, and witnessed in a public transparency log"),
)

# Whole files exempt, with the reason. Only files that must spell out the banned phrases.
EXEMPT_FILES: Dict[str, str] = {
    "scripts/check_claim_wording.py": "defines the banned phrases",
    "scripts/tests/test_check_claim_wording.py": "positive controls quote the banned phrases",
}

# Single lines exempt: file -> exact substring of the line -> (banned keys allowed on it, reason).
EXEMPT_LINES: Dict[str, Dict[str, Tuple[FrozenSet[str], str]]] = {
    "docs/auditor-validation-pack.md": {
        "The verifier is **tamper-evident**, not tamper-proof:": (
            frozenset({"tamper-proof", "replaces-sampling"}),
            "states the rule to the reader (tamper-evident, NOT tamper-proof; does NOT replace sampling)",
        ),
    },
}

_MINUS = "\u2212"


def fold(text: str) -> str:
    """Normalise look-alikes to ASCII so a banned phrase cannot hide behind them.

    NFKC, then drop format characters (Cf: zero-width space/joiners, soft hyphen, BOM), then map
    every dash (Pd) and the minus sign to "-" and every space separator (Zs) to " ". Newlines are
    never added or removed, so line numbers computed afterwards are the file's own.
    """
    out = []
    for ch in unicodedata.normalize("NFKC", text):
        cat = unicodedata.category(ch)
        if cat == "Cf":
            continue
        if cat == "Pd" or ch == _MINUS:
            out.append("-")
        elif cat == "Zs":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def collapse(text: str) -> Tuple[str, List[int]]:
    """Collapse each whitespace run to one space. Returns the text and, per output char, its source line (1-based)."""
    out: List[str] = []
    line_of: List[int] = []
    line = 1
    for m in re.finditer(r"\s+|\S+", text):
        chunk = m.group(0)
        if chunk[0].isspace():
            out.append(" ")
            line_of.append(line)
            line += chunk.count("\n")
        else:
            out.append(chunk)
            line_of.extend([line] * len(chunk))
    return "".join(out), line_of


class Hit(NamedTuple):
    path: str
    line: int
    phrase: str
    say_instead: str

    def __str__(self) -> str:
        return f'{self.path}:{self.line}: "{self.phrase}" over-claims. Say instead: "{self.say_instead}"'


def find_overclaims(path: str, text: str) -> List[Hit]:
    if path in EXEMPT_FILES:
        return []
    lines = text.split("\n")
    exempt = EXEMPT_LINES.get(path, {})
    flat, line_of = collapse(fold(text))
    hits: List[Hit] = []
    for banned in BANNED:
        for m in banned.pattern.finditer(flat):
            start = line_of[m.start()]
            end = line_of[m.end() - 1]
            span = "\n".join(lines[start - 1:end])
            if any(s in span and banned.key in keys for s, (keys, _reason) in exempt.items()):
                continue
            hits.append(Hit(path, start, m.group(0), banned.say_instead))
    return sorted(hits)


def tracked_files(root: Path) -> List[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def read_text(root: Path, rel: str):
    data = (root / rel).read_bytes()
    if b"\0" in data:
        return None  # binary
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def stale_exemptions(texts: Dict[str, str]) -> List[str]:
    problems = []
    for rel in EXEMPT_FILES:
        if rel not in texts:
            problems.append(f"exempt file {rel} is no longer tracked")
    known = {b.key for b in BANNED}
    for rel, subs in EXEMPT_LINES.items():
        for s, (keys, _reason) in subs.items():
            for k in sorted(keys - known):
                problems.append(f'exempt line "{s}" in {rel} names an unknown phrase key "{k}"')
    for rel, subs in EXEMPT_LINES.items():
        if rel not in texts:
            problems.append(f"exempt-line file {rel} is no longer tracked")
            continue
        for s in subs:
            if s not in texts[rel]:
                problems.append(f'exempt line "{s}" is no longer in {rel}')
    return problems


def scan(root: Path) -> Tuple[List[Hit], List[str], Dict[str, str]]:
    texts = {}
    for rel in tracked_files(root):
        t = read_text(root, rel)
        if t is not None:
            texts[rel] = t
    hits: List[Hit] = []
    for rel, t in sorted(texts.items()):
        hits.extend(find_overclaims(rel, t))
    return hits, stale_exemptions(texts), texts


def main(argv: Iterable[str] = ()) -> int:
    hits, stale, texts = scan(ROOT)
    # Floor: a broken walk (wrong root, nothing tracked) would otherwise pass with nothing scanned.
    if "README.md" not in texts or len(texts) < 3:
        print(f"claim-wording: scan is broken, only {len(texts)} text file(s) found, README.md "
              f"{'present' if 'README.md' in texts else 'MISSING'}", file=sys.stderr)
        return 2
    for h in hits:
        print(h)
    for p in stale:
        print(f"stale exemption: {p}")
    print(f"claim-wording: scanned {len(texts)} text files, {len(hits)} over-claim(s), "
          f"{len(stale)} stale exemption(s)")
    return 1 if hits or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
