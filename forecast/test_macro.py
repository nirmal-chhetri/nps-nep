"""Offline checks for the reviewed NRB release."""
import json
import unittest
from datetime import datetime

if __package__:
    from . import macro
else:
    import macro


class NRBTests(unittest.TestCase):
    def test_cutoff_excludes_publication_date(self):
        for cutoff in ["2026-11-15", "2026-12-14", "2026-12-15"]:
            data = macro.snapshot(cutoff, lambda url: self.fail("future release fetched"))
            self.assertEqual(data["indicators"], [])
            self.assertNotIn("published", data)

    def test_release_evidence_required_from_next_day(self):
        with self.assertRaisesRegex(ValueError, "release link"):
            macro.snapshot("2026-12-16", lambda url: b"no English release")

    def test_date_must_belong_to_english_entry(self):
        anchor = f'<a href="{macro.REPORT}">English</a>'
        stamp = '<span class="mr-3 text-muted">December 15, 2026</span>'
        macro.verify_listing(anchor + stamp)
        for content in (anchor + '<a href="other">' + stamp, stamp + anchor,
                        anchor + stamp.replace("15", "16")):
            with self.assertRaises(ValueError):
                macro.verify_listing(content)

    def test_revision_requires_review(self):
        with self.assertRaisesRegex(ValueError, "changed"):
            macro.extract(b"replacement")

    def test_published_snapshot(self):
        data = json.loads((macro.ROOT / "macro.json").read_text())
        self.assertEqual(data["sha256"], macro.SHA)
        self.assertEqual(data["available_from"], "2026-12-16")
        self.assertLessEqual(data["available_from"], data["asof"])
        self.assertEqual(datetime.fromisoformat(data["retrieved_at"]).tzinfo, macro.NPT)
        records = {row["label"]: row["value"] for row in data["indicators"]}
        self.assertEqual(records, {
            "CPI inflation (YoY)": 6.08,
            "Private sector credit (YoY)": 8.8,
            "Commercial bank lending rate": 6.23,
            "Commercial bank deposit rate": 3.03,
            "Interbank rate": 2.75,
            "Commercial bank base rate": 4.62,
        })
        for row in data["indicators"]:
            self.assertEqual(row["unit"], "%")
            self.assertEqual(row["period"], "Mid-November 2026")
            self.assertEqual(row["date"], "2026-12-15")
            self.assertEqual(row["source"], macro.PDF)


if __name__ == "__main__":
    unittest.main()
