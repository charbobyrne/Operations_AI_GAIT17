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
    print(f"Wrote {len(frames) + 1} scenarios to {OUTPUT}")


if __name__ == "__main__":
    main()
