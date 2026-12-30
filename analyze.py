"""Command-line entry point for the Healthcare CRM Funnel Analyzer.

Example:
    python analyze.py --input data/sample_leads.csv \
        --output-dir outputs --as-of 2026-12-30
"""

from __future__ import annotations

import argparse
from datetime import date

from crm_funnel import analyze


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze a healthcare CRM lead funnel from a CSV file."
    )
    parser.add_argument(
        "--input",
        default="data/sample_leads.csv",
        help="Path to the leads CSV file (default: data/sample_leads.csv).",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Folder for the report, charts, and overdue list.",
    )
    parser.add_argument(
        "--as-of",
        default=date.today().isoformat(),
        help="Date used to decide which follow-ups are overdue (YYYY-MM-DD).",
    )
    args = parser.parse_args()

    result = analyze(args.input, args.output_dir, date.fromisoformat(args.as_of))

    print(f"Leads analyzed: {result['total_leads']}")
    print(f"Appointments booked: {result['appointments']}")
    print(f"Overall conversion: {result['overall_conversion']:.1%}")
    print(f"Overdue follow-ups: {result['overdue_followups']}")
    print(f"Report written to: {result['report_path']}")


if __name__ == "__main__":
    main()
