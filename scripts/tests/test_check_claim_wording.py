"""Tests for scripts/check_claim_wording.py. Run: python3 -m unittest discover -s scripts/tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import check_claim_wording as cw  # noqa: E402


def hits(text, path="x.md"):
    return cw.find_overclaims(path, text)


class PositiveControls(unittest.TestCase):
    """Each banned phrase is caught, including the forms a plain grep misses."""

    def test_each_banned_phrase(self):
        samples = [
            "a tamper-proof record",
            "Organization is audit-ready",
            "this replaces sampling",
            "it proves compliance",
            "an unforgeable record",
            "anchored on a blockchain",
        ]
        self.assertEqual(len(samples), len(cw.BANNED), "one sample per banned phrase")
        for s in samples:
            self.assertEqual(len(hits(s)), 1, s)

    def test_lookalike_hyphens(self):
        for h in ("‐", "‑", "‒", "–", "­"):
            self.assertEqual(len(hits(f"a tamper{h}proof record")), 1, repr(h))
            self.assertEqual(len(hits(f"audit{h}ready")), 1, repr(h))

    def test_no_break_space(self):
        self.assertEqual(len(hits("it proves compliance")), 1)

    def test_split_across_a_line_wrap(self):
        found = hits("first line\nthe record is tamper-\nproof, we say\n")
        self.assertEqual([h.line for h in found], [2])
        self.assertEqual(len(hits("it\nreplaces\n\n  sampling")), 1)

    def test_reports_the_starting_line(self):
        found = hits("ok\nok\nan unforgeable record\n")
        self.assertEqual([(h.line, h.phrase) for h in found], [(3, "unforgeable")])


class NegativeControls(unittest.TestCase):
    """Honest wording is left alone."""

    def test_honest_wording(self):
        fine = [
            "a tamper-evident record",
            "ready for your auditor to test",
            "additional assurance alongside your existing procedures",
            "the record is intact and sealed no later than the time shown",
            "immutable storage",
            "audit trail; ready-made fixtures",
        ]
        for s in fine:
            self.assertEqual(hits(s), [], s)


class Exemptions(unittest.TestCase):
    def test_named_line_is_exempt_only_on_that_line(self):
        path = "docs/auditor-validation-pack.md"
        line = next(iter(cw.EXEMPT_LINES[path]))
        self.assertEqual(hits(line + " It does not replace sampling.", path), [])
        # The same phrase on another line of the same file is still caught.
        self.assertEqual(len(hits(line + "\nAnd it is tamper-proof.", path)), 1)

    def test_exempt_files_skip(self):
        for path in cw.EXEMPT_FILES:
            self.assertEqual(hits("tamper-proof", path), [])

    def test_stale_exemption_is_reported(self):
        self.assertTrue(cw.stale_exemptions({}))
        texts = {p: "" for p in cw.EXEMPT_FILES}
        texts["docs/auditor-validation-pack.md"] = "the line was reworded"
        problems = cw.stale_exemptions(texts)
        self.assertEqual(len(problems), 1)
        self.assertIn("no longer in docs/auditor-validation-pack.md", problems[0])


class RealRepository(unittest.TestCase):
    def test_repo_is_clean_and_scan_is_real(self):
        found, stale, texts = cw.scan(cw.ROOT)
        self.assertIn("README.md", texts)
        self.assertIn("docs/auditor-validation-pack.md", texts)
        self.assertEqual([str(h) for h in found], [])
        self.assertEqual(stale, [])


if __name__ == "__main__":
    unittest.main()
