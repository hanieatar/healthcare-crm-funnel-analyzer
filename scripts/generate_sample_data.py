"""Generate the synthetic sample dataset used by this project.

The data is invented for learning purposes. It does not contain real
patient, customer, or clinic records. A fixed random seed keeps the
sample reproducible: running this script again produces the same file.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "sample_leads.csv"
START = date(2026, 11, 2)
END = date(2026, 12, 27)
TOTAL_LEADS = 240

# Each source has a different volume and a different baseline quality,
# which is exactly the kind of pattern a CRM analysis should surface.
SOURCES = {
    "instagram": {"weight": 0.45, "quality": 0.50},
    "website": {"weight": 0.25, "quality": 0.68},
    "google": {"weight": 0.15, "quality": 0.75},
    "referral": {"weight": 0.15, "quality": 0.92},
}

SERVICES = [
    "nutrition_consultation",
    "weight_management",
    "diabetes_education",
    "general_consultation",
]


def random_response_hours() -> float:
    """Most replies are fast; a long tail is slow."""
    bucket = random.random()
    if bucket < 0.35:
        return round(random.uniform(0.1, 1.0), 2)
    if bucket < 0.65:
        return round(random.uniform(1.0, 4.0), 2)
    if bucket < 0.88:
        return round(random.uniform(4.0, 24.0), 2)
    return round(random.uniform(24.0, 72.0), 2)


def main() -> None:
    source_names = list(SOURCES)
    source_weights = [SOURCES[name]["weight"] for name in source_names]
    rows = []

    for index in range(1, TOTAL_LEADS + 1):
        source = random.choices(source_names, weights=source_weights)[0]
        quality = SOURCES[source]["quality"]
        created = START + timedelta(days=random.randint(0, (END - START).days))

        contacted = random.random() < 0.93
        response_hours = random_response_hours() if contacted else ""

        # Faster replies and higher-quality sources convert better.
        speed_bonus = 0.0
        if contacted:
            if response_hours <= 1:
                speed_bonus = 0.18
            elif response_hours <= 4:
                speed_bonus = 0.10
            elif response_hours > 24:
                speed_bonus = -0.15

        qualified = contacted and random.random() < min(0.97, max(0.05, quality + speed_bonus * 0.6))
        booked = qualified and random.random() < (0.30 + speed_bonus + quality * 0.35)

        if booked:
            status = "appointment_booked"
        elif qualified:
            status = random.choices(
                ["qualified", "lost"], weights=[0.7, 0.3]
            )[0]
        elif contacted:
            status = random.choices(
                ["contacted", "unresponsive", "lost"], weights=[0.5, 0.3, 0.2]
            )[0]
        else:
            status = random.choices(["new", "unresponsive"], weights=[0.6, 0.4])[0]

        # Older leads that never booked are eventually closed, so only
        # recent leads stay open in the follow-up queue.
        if status in {"new", "contacted", "qualified"} and created < date(2026, 12, 14):
            status = random.choices(["lost", "unresponsive"], weights=[0.55, 0.45])[0]

        last_contact = created + timedelta(days=random.randint(0, 6))
        if last_contact > date(2026, 12, 29):
            last_contact = date(2026, 12, 29)

        if status in {"new", "contacted", "qualified"}:
            next_follow_up = last_contact + timedelta(days=random.randint(1, 5))
        else:
            next_follow_up = ""

        rows.append(
            {
                "lead_id": f"L{index:04d}",
                "created_at": created.isoformat(),
                "source": source,
                "service_interest": random.choice(SERVICES),
                "first_response_hours": response_hours,
                "contacted": str(contacted).lower(),
                "qualified": str(qualified).lower(),
                "appointment_booked": str(booked).lower(),
                "status": status,
                "last_contact_at": last_contact.isoformat(),
                "next_follow_up_at": (
                    next_follow_up.isoformat() if next_follow_up else ""
                ),
            }
        )

    rows.sort(key=lambda row: row["created_at"])
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} synthetic leads to {OUTPUT}")


if __name__ == "__main__":
    main()
