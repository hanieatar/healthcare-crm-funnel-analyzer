"""Core analysis for the Healthcare CRM Funnel Analyzer.

The module reads lead-level CRM data from a CSV file, validates it, and
calculates a small set of operational metrics:

* funnel conversion (lead -> contacted -> qualified -> appointment booked)
* conversion and response time by lead source
* conversion by first-response-time bucket
* open leads whose follow-up date has passed

Only synthetic sample data is included in this repository. No real patient
or customer records should ever be committed to a public repository.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

REQUIRED_COLUMNS = [
    "lead_id",
    "created_at",
    "source",
    "service_interest",
    "first_response_hours",
    "contacted",
    "qualified",
    "appointment_booked",
    "status",
    "last_contact_at",
    "next_follow_up_at",
]

OPEN_STATUSES = {"new", "contacted", "qualified"}

# A calm teal/navy palette that stays readable in light and dark viewers.
COLORS = ["#0f766e", "#155e75", "#1d4ed8", "#7c3aed", "#b45309"]


def _parse_bool(value: object) -> bool:
    """Convert common CSV boolean spellings to ``bool``."""
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n", ""}:
        return False
    raise ValueError(f"Cannot parse boolean value: {value!r}")


def load_leads(path: str | Path) -> pd.DataFrame:
    """Load and validate a leads CSV file.

    Raises:
        ValueError: if required columns are missing or values are invalid.
    """
    df = pd.read_csv(path)

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    df = df.copy()
    for column in ["created_at", "last_contact_at", "next_follow_up_at"]:
        df[column] = pd.to_datetime(df[column], errors="coerce")

    if df["created_at"].isna().any():
        raise ValueError("Some rows have an invalid created_at date.")

    df["first_response_hours"] = pd.to_numeric(
        df["first_response_hours"], errors="coerce"
    )
    if (df["first_response_hours"].dropna() < 0).any():
        raise ValueError("first_response_hours cannot be negative.")

    for column in ["contacted", "qualified", "appointment_booked"]:
        df[column] = df[column].map(_parse_bool)

    # A booked appointment implies the earlier funnel stages happened.
    df.loc[df["appointment_booked"], ["contacted", "qualified"]] = True
    df.loc[df["qualified"], "contacted"] = True

    df["source"] = df["source"].astype(str).str.strip().str.lower()
    df["status"] = df["status"].astype(str).str.strip().str.lower()
    return df


def funnel_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return lead counts and stage-to-stage conversion for the funnel."""
    stages = [
        ("Leads", len(df)),
        ("Contacted", int(df["contacted"].sum())),
        ("Qualified", int(df["qualified"].sum())),
        ("Appointment booked", int(df["appointment_booked"].sum())),
    ]
    rows = []
    previous = None
    for name, count in stages:
        conversion = None if previous in (None, 0) else count / previous
        rows.append(
            {
                "stage": name,
                "leads": count,
                "conversion_from_previous": conversion,
                "share_of_all_leads": count / len(df) if len(df) else 0.0,
            }
        )
        previous = count
    return pd.DataFrame(rows)


def source_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return volume, conversion, and response time grouped by source."""
    grouped = df.groupby("source").agg(
        leads=("lead_id", "count"),
        appointments=("appointment_booked", "sum"),
        median_first_response_hours=("first_response_hours", "median"),
    )
    grouped["conversion_rate"] = grouped["appointments"] / grouped["leads"]
    return grouped.reset_index().sort_values(
        "conversion_rate", ascending=False
    )


def response_bucket_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return conversion grouped by how quickly a lead first got a reply."""
    labels = ["<= 1 hour", "1-4 hours", "4-24 hours", "> 24 hours"]
    buckets = pd.cut(
        df["first_response_hours"],
        bins=[-0.001, 1, 4, 24, float("inf")],
        labels=labels,
    )
    grouped = (
        df.assign(response_bucket=buckets)
        .dropna(subset=["response_bucket"])
        .groupby("response_bucket", observed=True)
        .agg(
            leads=("lead_id", "count"),
            appointments=("appointment_booked", "sum"),
        )
    )
    grouped["conversion_rate"] = grouped["appointments"] / grouped["leads"]
    return grouped.reset_index()


def overdue_followups(df: pd.DataFrame, as_of: date) -> pd.DataFrame:
    """Return open leads whose next follow-up date is before ``as_of``."""
    as_of_ts = pd.Timestamp(as_of)
    mask = (
        df["status"].isin(OPEN_STATUSES)
        & df["next_follow_up_at"].notna()
        & (df["next_follow_up_at"] < as_of_ts)
    )
    overdue = df.loc[mask].copy()
    overdue["days_overdue"] = (as_of_ts - overdue["next_follow_up_at"]).dt.days
    columns = [
        "lead_id",
        "created_at",
        "source",
        "service_interest",
        "status",
        "last_contact_at",
        "next_follow_up_at",
        "days_overdue",
    ]
    return overdue[columns].sort_values("days_overdue", ascending=False)


def _pct(value: float) -> str:
    return f"{value:.1%}"


def build_recommendations(
    df: pd.DataFrame,
    sources: pd.DataFrame,
    funnel: pd.DataFrame,
    overdue: pd.DataFrame,
) -> list[str]:
    """Create simple, rule-based recommendations from the metrics."""
    recommendations: list[str] = []

    if not sources.empty:
        best = sources.iloc[0]
        recommendations.append(
            f"**{best['source'].title()}** is the strongest source in this "
            f"sample ({_pct(best['conversion_rate'])} conversion). Protect "
            "what works there before spending more on weaker channels."
        )
        slowest = sources.sort_values(
            "median_first_response_hours", ascending=False
        ).iloc[0]
        recommendations.append(
            f"**{slowest['source'].title()}** has the slowest median first "
            f"response ({slowest['median_first_response_hours']:.1f} hours). "
            "A faster first reply is the cheapest experiment to run next."
        )

    stage_conversions = funnel.dropna(subset=["conversion_from_previous"])
    if not stage_conversions.empty:
        weakest = stage_conversions.sort_values(
            "conversion_from_previous"
        ).iloc[0]
        recommendations.append(
            f"The largest funnel drop happens before **{weakest['stage']}** "
            f"({_pct(weakest['conversion_from_previous'])} of the previous "
            "stage continues). Review the messages and criteria used at "
            "that step first."
        )

    if len(overdue):
        recommendations.append(
            f"**{len(overdue)} open leads** are past their follow-up date. "
            "Work the overdue list before generating new demand; these "
            "people already asked for help."
        )
    else:
        recommendations.append(
            "No open lead is past its follow-up date. Keep the current "
            "follow-up rhythm and re-check weekly."
        )

    return recommendations


def _save_bar_chart(
    labels: list[str],
    values: list[float],
    title: str,
    ylabel: str,
    path: Path,
    percent: bool = False,
) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(labels, values, color=COLORS[: len(labels)])
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    for bar, value in zip(bars, values):
        label = _pct(value) if percent else f"{value:g}"
        ax.annotate(
            label,
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=9,
        )
    if percent:
        ax.set_ylim(0, max(values) * 1.25 if values and max(values) else 1)
    plt.tight_layout()
    fig.savefig(path, format="svg")
    plt.close(fig)


def create_charts(df: pd.DataFrame, output_dir: str | Path) -> list[Path]:
    """Create the funnel, source, and response-time charts as SVG files."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    funnel = funnel_summary(df)
    sources = source_summary(df)
    buckets = response_bucket_summary(df)

    paths = []
    funnel_path = output_dir / "funnel.svg"
    _save_bar_chart(
        funnel["stage"].tolist(),
        funnel["leads"].tolist(),
        "CRM funnel",
        "Leads",
        funnel_path,
    )
    paths.append(funnel_path)

    source_path = output_dir / "conversion_by_source.svg"
    _save_bar_chart(
        [name.title() for name in sources["source"]],
        sources["conversion_rate"].tolist(),
        "Appointment conversion by source",
        "Conversion rate",
        source_path,
        percent=True,
    )
    paths.append(source_path)

    bucket_path = output_dir / "conversion_by_response_time.svg"
    _save_bar_chart(
        buckets["response_bucket"].astype(str).tolist(),
        buckets["conversion_rate"].tolist(),
        "Conversion by first response time",
        "Conversion rate",
        bucket_path,
        percent=True,
    )
    paths.append(bucket_path)
    return paths


def _markdown_table(df: pd.DataFrame, columns: list[tuple[str, str]]) -> str:
    """Render selected columns as a small Markdown table."""
    header = "| " + " | ".join(title for _, title in columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    lines = [header, separator]
    for _, row in df.iterrows():
        cells = []
        for key, _ in columns:
            value = row[key]
            if pd.isna(value):
                cells.append("-")
            elif isinstance(value, float) and "rate" in key:
                cells.append(_pct(value))
            elif isinstance(value, float) and "conversion" in key:
                cells.append(_pct(value))
            elif isinstance(value, float):
                cells.append(f"{value:.1f}")
            else:
                cells.append(str(value))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def build_report(df: pd.DataFrame, as_of: date) -> str:
    """Build a Markdown summary report for the given leads."""
    funnel = funnel_summary(df)
    sources = source_summary(df)
    buckets = response_bucket_summary(df)
    overdue = overdue_followups(df, as_of)
    recommendations = build_recommendations(df, sources, funnel, overdue)

    overall = df["appointment_booked"].mean() if len(df) else 0.0
    median_response = df["first_response_hours"].median()

    funnel_table = _markdown_table(
        funnel,
        [
            ("stage", "Stage"),
            ("leads", "Leads"),
            ("conversion_from_previous", "From previous stage"),
        ],
    )
    source_table = _markdown_table(
        sources,
        [
            ("source", "Source"),
            ("leads", "Leads"),
            ("appointments", "Appointments"),
            ("conversion_rate", "Conversion"),
            ("median_first_response_hours", "Median first response (h)"),
        ],
    )
    bucket_table = _markdown_table(
        buckets,
        [
            ("response_bucket", "First response"),
            ("leads", "Leads"),
            ("appointments", "Appointments"),
            ("conversion_rate", "Conversion"),
        ],
    )
    recommendation_lines = "\n".join(f"- {item}" for item in recommendations)

    return f"""# Healthcare CRM Funnel Report

> Generated from synthetic sample data for learning purposes.
> Report date: {as_of.isoformat()}

## Headline numbers

- **Total leads:** {len(df)}
- **Appointments booked:** {int(df['appointment_booked'].sum())}
- **Overall conversion:** {_pct(overall)}
- **Median first response:** {median_response:.1f} hours
- **Overdue follow-ups:** {len(overdue)}

## Funnel

{funnel_table}

![CRM funnel](charts/funnel.svg)

## Conversion by source

{source_table}

![Conversion by source](charts/conversion_by_source.svg)

## Conversion by first response time

{bucket_table}

![Conversion by response time](charts/conversion_by_response_time.svg)

## Recommendations

{recommendation_lines}
"""


def analyze(
    input_path: str | Path,
    output_dir: str | Path,
    as_of: date,
) -> dict[str, object]:
    """Run the full analysis and write report, charts, and overdue list."""
    df = load_leads(input_path)
    output_dir = Path(output_dir)
    charts_dir = output_dir / "charts"
    output_dir.mkdir(parents=True, exist_ok=True)

    chart_paths = create_charts(df, charts_dir)

    report_path = output_dir / "report.md"
    report_path.write_text(build_report(df, as_of), encoding="utf-8")

    overdue = overdue_followups(df, as_of)
    overdue_path = output_dir / "overdue_followups.csv"
    overdue.to_csv(overdue_path, index=False)

    return {
        "total_leads": len(df),
        "appointments": int(df["appointment_booked"].sum()),
        "overall_conversion": float(df["appointment_booked"].mean()),
        "overdue_followups": len(overdue),
        "report_path": report_path,
        "overdue_path": overdue_path,
        "chart_paths": chart_paths,
    }
