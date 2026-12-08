"""Independent check of the feasibility test's numbers (P4), outside the app's code path.

The proposal says: "We will independently check the numbers." This script recomputes the row
counts, descriptive statistics and candidate-fit ranking from the raw CSV using only the Python
standard library and SciPy. It never imports the app. Given a saved report JSON, it compares
each number with the app's and prints PASS or FAIL. Offline; no API call.

    python scripts/check_feasibility_numbers.py output/p4_run1.json
"""

import csv
import json
import math
import statistics
import sys
from pathlib import Path

from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evaluation" / "datasets" / "packing_times_feasibility.csv"
COLUMN = "pack_minutes"
RELATIVE_TOLERANCE = 1e-9
CANDIDATES = {
    "exponential": stats.expon,
    "gamma": stats.gamma,
    "lognormal": stats.lognorm,
    "weibull": stats.weibull_min,
}


def recompute(path: Path = DATASET) -> dict:
    """Counts, statistics and AIC ranking, read straight from the CSV text."""

    with path.open(newline="", encoding="utf-8") as handle:
        cells = [row[COLUMN].strip() for row in csv.DictReader(handle)]
    blank = sum(1 for cell in cells if cell == "")
    numbers = []
    non_numeric = 0
    for cell in cells:
        if cell == "":
            continue
        try:
            numbers.append(float(cell))
        except ValueError:
            non_numeric += 1
    non_positive = sum(1 for value in numbers if math.isfinite(value) and value <= 0)
    valid = [value for value in numbers if math.isfinite(value) and value > 0]

    aic = {}
    for name, family in CANDIDATES.items():
        parameters = family.fit(valid, floc=0)
        log_likelihood = float(sum(family.logpdf(valid, *parameters)))
        aic[name] = 2 * (len(parameters) - 1) - 2 * log_likelihood  # loc is fixed, not fitted
    return {
        "rows": len(cells),
        "blank": blank,
        "non_numeric": non_numeric,
        "non_positive": non_positive,
        "valid": len(valid),
        "mean": statistics.fmean(valid),
        "median": statistics.median(valid),
        "standard_deviation": statistics.stdev(valid),
        "minimum": min(valid),
        "maximum": max(valid),
        "ranking": sorted(aic, key=aic.get),
    }


def app_numbers(report: dict) -> dict:
    """The same numbers as the app reported them in a saved run JSON."""

    evidence = report["evidence"]
    statistic = evidence["statistics"]
    return {
        "rows": evidence["row_count_original"],
        "blank": evidence["exclusions"]["blank"],
        "non_numeric": evidence["exclusions"]["non_numeric"],
        "non_positive": evidence["exclusions"]["non_positive"],
        "valid": evidence["row_count_valid"],
        **{key: statistic[key] for key in ("mean", "median", "standard_deviation", "minimum", "maximum")},
        "ranking": [fit["name"] for fit in evidence["distribution_fits"]],
    }


def compare(independent: dict, app: dict) -> list[tuple[str, object, object, bool]]:
    rows = []
    for key, expected in independent.items():
        actual = app[key]
        if isinstance(expected, float):
            agrees = math.isclose(expected, actual, rel_tol=RELATIVE_TOLERANCE)
        else:
            agrees = expected == actual
        rows.append((key, expected, actual, agrees))
    return rows


def main() -> int:
    independent = recompute()
    if len(sys.argv) < 2:
        for key, value in independent.items():
            print(f"{key:20s} {value}")
        return 0
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    rows = compare(independent, app_numbers(report))
    for key, expected, actual, agrees in rows:
        print(f"{'PASS' if agrees else 'FAIL'}  {key:20s} independent={expected}  app={actual}")
    failures = sum(1 for row in rows if not row[3])
    print(f"{len(rows) - failures} of {len(rows)} agree.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
