"""Unit tests for the CRM funnel calculations.

Run with:  python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from crm_funnel import (  # noqa: E402
    funnel_summary,
    load_leads,
    overdue_followups,
    source_summary,
)


def sample_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "lead_id": ["L1", "L2", "L3", "L4"],
            "created_at": pd.to_datetime(
                ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
            ),
            "source": ["instagram", "instagram", "referral", "referral"],
            "service_interest": ["general_consultation"] * 4,
            "first_response_hours": [0.5, 30.0, 2.0, None],
            "contacted": [True, True, True, False],
            "qualified": [True, False, True, False],
            "appointment_booked": [True, False, True, False],
            "status": ["appointment_booked", "contacted", "appointment_booked", "new"],
            "last_contact_at": pd.to_datetime(
                ["2026-12-02", "2026-12-05", "2026-12-04", "2026-12-04"]
            ),
            "next_follow_up_at": pd.to_datetime(
                [None, "2026-12-10", None, "2027-01-05"]
            ),
        }
    )


class FunnelTests(unittest.TestCase):
    def test_funnel_counts(self):
        funnel = funnel_summary(sample_frame())
        self.assertEqual(funnel["leads"].tolist(), [4, 3, 2, 2])

    def test_source_conversion(self):
        sources = source_summary(sample_frame()).set_index("source")
        self.assertAlmostEqual(sources.loc["instagram", "conversion_rate"], 0.5)
        self.assertAlmostEqual(sources.loc["referral", "conversion_rate"], 0.5)

    def test_overdue_followups_only_open_and_past_due(self):
        overdue = overdue_followups(sample_frame(), date(2026, 12, 30))
        self.assertEqual(overdue["lead_id"].tolist(), ["L2"])
        self.assertEqual(int(overdue.iloc[0]["days_overdue"]), 20)

    def test_load_leads_rejects_missing_columns(self):
        bad_csv = Path(__file__).parent / "bad.csv"
        bad_csv.write_text("lead_id,source\nL1,instagram\n", encoding="utf-8")
        try:
            with self.assertRaises(ValueError):
                load_leads(bad_csv)
        finally:
            bad_csv.unlink()


if __name__ == "__main__":
    unittest.main()
