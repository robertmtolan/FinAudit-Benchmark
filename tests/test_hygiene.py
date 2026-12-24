"""Unit tests for tools/check_public_hygiene.py."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_public_hygiene as gate  # noqa: E402

ANYWHERE = ("oc" + "ean", "mar" + "ine", "mari" + "time", "austr" + "alia", "pantha" + "lassa")
WHOLE_WORD = ("nb" + "im", "emp" + "loyer", "emp" + "loyers")
RESTRICTED = ANYWHERE + WHOLE_WORD
PRIVATE_TOPICS = ("E" + "B" + "-1A", "e" + "b" + "1a", "U" + "SC" + "IS", "K" + "aza" + "rian", "A" + "A" + "O")


class RestrictedTermTests(unittest.TestCase):
    def test_restricted_terms_are_found_in_any_case_and_inside_longer_words(self):
        for term in RESTRICTED:
            for shape in (term, term.upper(), term.capitalize(), f"the {term}, again", f"{term}-related"):
                self.assertTrue(gate.restricted_hits(shape), shape)
        for term in ANYWHERE:
            for shape in (f"sub{term}", f"{term}ic"):
                self.assertTrue(gate.restricted_hits(shape), shape)

    def test_ordinary_finance_prose_is_not_flagged(self):
        for line in (
            "Revenue for fiscal 2025 was restated.",
            "The margin of safety is thin.",
            "Adjusted EBITDA bridges to net income.",
        ):
            self.assertFalse(gate.restricted_hits(line), line)

    def test_the_list_is_stored_only_as_digests(self):
        source = (ROOT / "tools" / "check_public_hygiene.py").read_text(encoding="utf-8").lower()
        for term in RESTRICTED:
            self.assertNotIn(term, source)

    def test_a_restricted_file_name_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / (RESTRICTED[1] + "_notes.md")).write_text("nothing here\n", encoding="utf-8")
            findings = gate.scan(Path(directory))
        self.assertEqual(len(findings), 1)
        self.assertIn("file name", findings[0])

    def test_private_topics_flagged_in_public_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "note.md").write_text(f"Draft for {PRIVATE_TOPICS[0]} review.\n", encoding="utf-8")
            findings = gate.scan(Path(directory), public_tree=True)
        self.assertTrue(any("private-topic" in f for f in findings), findings)
