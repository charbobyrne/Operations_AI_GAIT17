"""Generate the manual test scenarios under ``sample_data/test_scenarios/``.

Each CSV is synthetic, deterministic (fixed seed), and offline: nothing calls a model. The
scenarios differ from the call-center sample on purpose: other industries, units, column
layouts, sample sizes, distribution shapes, and data problems. See the README in that folder for
what each one tests. Run from the repository root:

    python scripts/build_test_scenarios.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
OUTPUT = Path(__file__).resolve().parents[1] / "sample_data" / "test_scenarios"


def arrival_times(rng: np.random.Generator, start: str, per_hour: float, count: int) -> pd.Series:
    """Poisson arrivals: exponential gaps at the given hourly rate."""

    gaps = rng.exponential(3600.0 / per_hour, count)
    seconds = np.cumsum(gaps)
    return (pd.Timestamp(start) + pd.to_timedelta(seconds, unit="s")).floor("s")


def er_triage(rng: np.random.Generator) -> pd.DataFrame:
    """Emergency department: minutes, gamma-shaped, timestamps and nurse IDs, a few walk-outs."""

    n = 600
    frame = pd.DataFrame(
        {
            "visit_id": np.arange(50_001, 50_001 + n),
            "arrived_at": arrival_times(rng, "2026-03-02 00:00:00", 6.0, n),
            "triage_nurse": rng.choice([f"N{index:02d}" for index in range(1, 9)], n),
            "acuity_level": rng.choice([1, 2, 3, 4, 5], n, p=[0.05, 0.15, 0.4, 0.3, 0.1]),
            "treat_min": np.round(rng.gamma(2.5, 18.0, n), 1),
        }
    )
    left_without_care = rng.random(n) < 0.04
    frame["treat_min"] = frame["treat_min"].astype(object)
    frame.loc[left_without_care, "treat_min"] = ""
    return frame


def machine_cycles(rng: np.random.Generator) -> pd.DataFrame:
    """Machining line: tight Weibull cycle times in seconds, large numeric serials first, glitches."""

    n = 1000
    cycle = np.round(rng.weibull(6.0, n) * 48.0, 2)
    glitches = rng.choice(n, 12, replace=False)
    cycle[glitches] = 0.0
    return pd.DataFrame(
        {
            "part_serial": rng.choice(np.arange(9_000_000, 9_999_999), n, replace=False),
            "station": rng.choice(["ST-1", "ST-2", "ST-3", "ST-4"], n),
            "shift": rng.choice(["A", "B"], n),
            "logged": arrival_times(rng, "2026-04-06 06:00:00", 280.0, n),
            "cycle_s": cycle,
        }
    )


def loan_reviews(rng: np.random.Generator) -> pd.DataFrame:
    """Loan underwriting: hours, only 24 rows, so it stays below the 30-row readiness minimum."""

    n = 24
    return pd.DataFrame(
        {
            "application_no": [f"LA-{index:04d}" for index in range(1, n + 1)],
            "submitted": arrival_times(rng, "2026-02-02 09:00:00", 0.6, n),
            "underwriter": rng.choice(["Kim", "Osei", "Patel"], n),
            "review_hours": np.round(rng.lognormal(1.7, 0.5, n), 2),
        }
    )


def it_tickets(rng: np.random.Generator) -> pd.DataFrame:
    """IT service desk: heavy-tailed minutes with text, blanks, zeros, negatives, and infinities."""

    n = 400
    values: list[object] = list(np.round(rng.lognormal(4.0, 1.1, n), 0))
    problems = rng.choice(n, 110, replace=False)
    bad_values = ["", "N/A", "pending", "two hours", "0", "-15", "inf", "#VALUE!"]
    for index, position in enumerate(problems):
        values[position] = bad_values[index % len(bad_values)]
    return pd.DataFrame(
        {
            "ticket_id": np.arange(70_000, 70_000 + n),
            "opened": arrival_times(rng, "2026-05-04 08:00:00", 4.0, n),
            "team": rng.choice(["Network", "Desktop", "Access", "Apps"], n),
            "priority": rng.choice(["P1", "P2", "P3", "P4"], n, p=[0.05, 0.2, 0.5, 0.25]),
            "resolution_minutes": values,
        }
    )


def warehouse_picks(rng: np.random.Generator) -> pd.DataFrame:
    """Order picking: two processes mixed together, so no single candidate fits well."""

    n = 500
    multi_item = rng.random(n) < 0.35
    seconds = np.where(
        multi_item, rng.normal(190.0, 30.0, n), rng.normal(42.0, 8.0, n)
    ).clip(min=12.0)
    return pd.DataFrame(
        {
            "order_ref": [f"WO{index:05d}" for index in range(1, n + 1)],
            "picker": rng.choice([f"P{index}" for index in range(1, 7)], n),
            "items": np.where(multi_item, rng.integers(3, 9, n), 1),
            "picked_at": arrival_times(rng, "2026-06-01 07:00:00", 45.0, n),
            "pick_seconds": np.round(seconds, 1),
        }
    )


def clinic_milliseconds(rng: np.random.Generator) -> pd.DataFrame:
    """Outpatient visits stored in milliseconds; choosing "seconds" makes utilization implausible."""

    n = 300
    return pd.DataFrame(
        {
            "visit": np.arange(1, n + 1),
            "room": rng.choice(["R1", "R2", "R3"], n),
            "check_in": arrival_times(rng, "2026-07-13 08:00:00", 9.0, n),
            "duration_ms": np.round(rng.lognormal(np.log(900_000), 0.35, n), 0).astype(int),
        }
    )


def drive_thru(rng: np.random.Generator) -> pd.DataFrame:
    """Coffee drive-thru: exponential service in seconds, and demand above what two lanes serve."""

    n = 700
    return pd.DataFrame(
        {
            "car": np.arange(1, n + 1),
            "lane": rng.choice(["L1", "L2"], n),
            "arrived": arrival_times(rng, "2026-08-03 06:00:00", 55.0, n),
            "service_sec": np.round(rng.exponential(150.0, n), 0).clip(min=5),
        }
    )


def semicolon_export(rng: np.random.Generator) -> str:
    """A European spreadsheet export: semicolons and decimal commas, to test delimiter detection."""

    rows = ["job;operator;minutes"]
    for index in range(1, 61):
        minutes = f"{rng.gamma(4.0, 3.0):.2f}".replace(".", ",")
        rows.append(f"J{index:03d};OP{index % 4 + 1};{minutes}")
    return "\n".join(rows) + "\n"


# The second set uses its own seed, so adding it leaves the first eight files unchanged.
SECOND_SEED = 2027


def changeover_minimum(rng: np.random.Generator) -> pd.DataFrame:
    """Line changeovers: a hard 25-minute minimum plus a gamma tail, so fits through 0 strain."""

    n = 240
    return pd.DataFrame(
        {
            "changeover_id": [f"CO-{index:04d}" for index in range(1, n + 1)],
            "line": rng.choice(["L1", "L2", "L3"], n),
            "started": arrival_times(rng, "2026-05-04 06:00:00", 1.5, n),
            "changeover_min": np.round(25.0 + rng.gamma(2.0, 6.0, n), 1),
        }
    )


def call_log_clock_text(rng: np.random.Generator) -> pd.DataFrame:
    """A phone-system export: talk time as HH:MM:SS text and a seconds column next to it."""

    n = 500
    seconds = np.round(rng.lognormal(np.log(240.0), 0.5, n)).astype(int)
    clock = [f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}" for s in seconds]
    return pd.DataFrame(
        {
            "call_id": np.arange(700_001, 700_001 + n),
            "agent": rng.choice([f"AG{index}" for index in range(1, 13)], n),
            "answered_at": arrival_times(rng, "2026-06-01 08:00:00", 40.0, n),
            "talk_time": clock,
            "wrap_seconds": np.round(rng.gamma(3.0, 10.0, n)).astype(int),
        }
    )


def teller_whole_minutes(rng: np.random.Generator) -> pd.DataFrame:
    """Bank tellers: service recorded in whole minutes only, so the data have heavy ties."""

    n = 800
    return pd.DataFrame(
        {
            "ticket": np.arange(1, n + 1),
            "window": rng.choice(["W1", "W2", "W3", "W4"], n),
            "called_at": arrival_times(rng, "2026-07-06 09:00:00", 30.0, n),
            "service_min": np.maximum(1, np.round(rng.gamma(3.0, 2.2, n))).astype(int),
        }
    )


def kitchen_lunch_peak(rng: np.random.Generator) -> pd.DataFrame:
    """A restaurant kitchen over 14 days: steady prep times, but arrivals peak sharply at lunch."""

    rows = []
    for day in range(14):
        opening = pd.Timestamp("2026-08-03 10:00:00") + pd.Timedelta(days=int(day))
        # Ten open hours: 8 orders per hour, except 60 per hour from 12:00 to 13:00.
        for hour, per_hour in enumerate([8, 8, 60, 8, 8, 8, 8, 8, 8, 8]):
            count = rng.poisson(per_hour)
            minutes = np.sort(rng.uniform(0, 60, count))
            for minute in minutes:
                rows.append(opening + pd.Timedelta(hours=int(hour), minutes=float(minute)))
    n = len(rows)
    return pd.DataFrame(
        {
            "order_no": np.arange(1, n + 1),
            "placed_at": pd.Series(rows).dt.floor("s"),
            "cook": rng.choice(["C1", "C2", "C3"], n),
            "prep_min": np.round(rng.lognormal(np.log(6.0), 0.35, n), 2),
        }
    )


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    frames = {
        "er_triage_minutes": er_triage(rng),
        "machine_cycle_seconds": machine_cycles(rng),
        "loan_review_hours_small": loan_reviews(rng),
        "it_tickets_messy": it_tickets(rng),
        "warehouse_picks_bimodal": warehouse_picks(rng),
        "clinic_visits_milliseconds": clinic_milliseconds(rng),
        "drive_thru_overloaded": drive_thru(rng),
    }
    for name, frame in frames.items():
        frame.to_csv(OUTPUT / f"{name}.csv", index=False)
    (OUTPUT / "european_semicolon_export.csv").write_text(semicolon_export(rng), encoding="utf-8")
    second = np.random.default_rng(SECOND_SEED)
    more = {
        "changeover_minimum_minutes": changeover_minimum(second),
        "call_log_clock_text": call_log_clock_text(second),
        "teller_whole_minutes": teller_whole_minutes(second),
        "kitchen_lunch_peak": kitchen_lunch_peak(second),
    }
    for name, frame in more.items():
        frame.to_csv(OUTPUT / f"{name}.csv", index=False)
    print(f"Wrote {len(frames) + 1 + len(more)} scenarios to {OUTPUT}")


if __name__ == "__main__":
    main()
