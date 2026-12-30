# Healthcare CRM Funnel Analyzer

A small Python data-analysis project that turns healthcare CRM lead data into
operational insight: which channels produce appointments, where leads drop
out of the funnel, how first-response time relates to conversion, and which
open leads are overdue for follow-up.

> **Data note:** All data in this repository is synthetic and was generated
> for learning purposes (see `scripts/generate_sample_data.py`). It contains
> no real patient, customer, or clinic records, and the numbers below describe
> the sample data only — not any real organisation.

## Why this project?

My background is in cellular and molecular biology and in healthcare digital
content, social media, campaigns, and CRM work. In that work, the same
questions kept coming up:

- Which channel actually brings people who book an appointment?
- Where do interested people quietly drop out?
- Does replying faster make a measurable difference?
- Who asked for help and is still waiting for a follow-up?

This project is my first step toward answering those questions with data
instead of intuition, as I transition toward Computer Engineering / IT,
bioinformatics, health data, and digital health.

## What it does

Given a CSV file of CRM leads, the analyzer:

1. **Validates and cleans** the data (required columns, dates, booleans,
   non-negative response times).
2. **Builds the funnel** — leads → contacted → qualified → appointment
   booked — with stage-to-stage conversion rates.
3. **Compares sources** (Instagram, website, Google, referral) by volume,
   appointment conversion, and median first-response time.
4. **Groups conversion by first-response-time bucket**
   (≤ 1 hour, 1–4 hours, 4–24 hours, > 24 hours).
5. **Lists overdue follow-ups**: open leads whose next follow-up date has
   passed, sorted by days overdue.
6. **Writes a Markdown report, three SVG charts, and an overdue-leads CSV**,
   with simple rule-based recommendations derived from the metrics.

## Sample findings (synthetic data, 240 leads)

- Overall appointment conversion in the sample is **41.2%**
  (99 of 240 leads).
- **Referral** leads convert best (**56.5%**), while **Instagram** brings
  the most leads (105) but converts lowest (**29.5%**) — volume and quality
  are not the same thing.
- Leads answered within **one hour** convert at **53.7%**, compared with
  **27.5%** for replies that take 4–24 hours.
- **12 open leads** are past their follow-up date in the sample and would be
  the first list to work before generating new demand.

Full sample output: [`outputs/report.md`](outputs/report.md)

![CRM funnel](outputs/charts/funnel.svg)

![Conversion by source](outputs/charts/conversion_by_source.svg)

![Conversion by first response time](outputs/charts/conversion_by_response_time.svg)

## How to run

```bash
pip install -r requirements.txt
python analyze.py --input data/sample_leads.csv --output-dir outputs --as-of 2026-12-30
```

This writes:

- `outputs/report.md` — the summary report with tables and recommendations
- `outputs/charts/*.svg` — funnel, source, and response-time charts
- `outputs/overdue_followups.csv` — open leads past their follow-up date

Run the tests with:

```bash
python -m unittest discover -s tests -v
```

Regenerate the synthetic sample data (fixed seed, reproducible) with:

```bash
python scripts/generate_sample_data.py
```

## Input data format

| Column | Meaning |
| --- | --- |
| `lead_id` | Unique lead identifier |
| `created_at` | Date the lead was created |
| `source` | Channel, e.g. `instagram`, `website`, `google`, `referral` |
| `service_interest` | Service the person asked about |
| `first_response_hours` | Hours until the first reply (empty if never contacted) |
| `contacted` | Whether the lead was contacted (`true`/`false`) |
| `qualified` | Whether the lead was qualified as a good fit |
| `appointment_booked` | Whether an appointment was booked |
| `status` | Current status: `new`, `contacted`, `qualified`, `appointment_booked`, `lost`, or `unresponsive` |
| `last_contact_at` | Date of the most recent contact |
| `next_follow_up_at` | Planned next follow-up date for open leads |

## Project structure

```text
.
├── analyze.py                        # Command-line entry point
├── crm_funnel.py                     # Validation, metrics, charts, report
├── data/
│   └── sample_leads.csv              # Synthetic sample data (240 leads)
├── docs/
│   └── LEARNING_NOTES_FA.md          # Persian walkthrough of the project
├── outputs/
│   ├── report.md                     # Sample report
│   ├── overdue_followups.csv         # Sample overdue list
│   └── charts/                       # Sample SVG charts
├── scripts/
│   └── generate_sample_data.py       # Reproducible synthetic data generator
├── tests/
│   └── test_crm_funnel.py            # Unit tests
└── requirements.txt
```

## Skills practiced in this project

- Python functions, type hints, and a small command-line interface
- Data cleaning and validation with pandas
- Group-by aggregation, median vs. mean, and conversion-rate definitions
- Funnel thinking: stage conversion vs. overall conversion
- Data visualisation with matplotlib
- Unit testing with `unittest`
- Writing documentation that states data limitations honestly

## Limitations

- The sample data is synthetic; its patterns were designed in, so the
  findings demonstrate the method, not a real clinic's performance.
- Conversion differences are descriptive, not causal. Faster replies are
  associated with higher conversion in the sample, but proving causality
  would need a controlled experiment.
- The analyzer works on a single CSV export. A production version would
  connect to a CRM API, deduplicate leads, and handle time zones and
  consent/privacy rules explicitly.

## Roadmap

- [ ] Add a weekly cohort view (conversion by week of lead creation)
- [ ] Add service-level breakdowns alongside source breakdowns
- [ ] Export a one-page PDF summary for non-technical managers
- [ ] Connect to a real CRM export format and document the mapping

## Author

**Hanie Attar** — cellular & molecular biologist and healthcare content/CRM
specialist transitioning to Computer Engineering & IT, with interests in
bioinformatics, health data, and digital health.

- GitHub: [github.com/hanieatar](https://github.com/hanieatar)
- LinkedIn: [linkedin.com/in/hanieatar](https://www.linkedin.com/in/hanieatar)
