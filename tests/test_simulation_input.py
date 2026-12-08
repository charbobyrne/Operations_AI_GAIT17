"""Copy-ready simulation inputs: code-built, and checked against the fitted distributions."""

import math
import re

import numpy as np
import pandas as pd
import pytest

from app.analysis.simulation_input import expression_number
from app.orchestration.pipeline import run_pipeline

RNG = np.random.default_rng(11)
SAMPLES = 200_000


class SizedRng:
    """Evaluates a pasted one-draw NumPy expression many times at once."""

    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)

    def __getattr__(self, name: str):
        return lambda *args: getattr(self.rng, name)(*args, size=SAMPLES)


def leader_for(values: np.ndarray, unit: str = "minutes"):
    result = run_pipeline(pd.DataFrame({"d": values}), "d", unit)
    return result.evidence.simulation_inputs, result


def arena_moments(expression: str) -> tuple[float, float]:
    """Mean and standard deviation under Arena's documented parameter order."""

    name, args = re.fullmatch(r"([A-Z]+)\((.*)\)", expression).groups()
    values = [float(item) for item in args.split(",")]
    if name == "EXPO":
        return values[0], values[0]
    if name == "GAMM":  # GAMM(beta, alpha): scale, then shape
        beta, alpha = values
        return alpha * beta, math.sqrt(alpha) * beta
    if name == "WEIB":  # WEIB(beta, alpha): scale, then shape
        beta, alpha = values
        first, second = math.gamma(1 + 1 / alpha), math.gamma(1 + 2 / alpha)
        return beta * first, beta * math.sqrt(second - first**2)
    if name == "LOGN":  # LOGN(mean, standard deviation) of the durations themselves
        return values[0], values[1]
    raise AssertionError(expression)


@pytest.mark.parametrize(
    ("expected", "values"),
    [
        ("Exponential", RNG.exponential(8.0, 3000)),
        ("Gamma", RNG.gamma(5.0, 2.0, 3000)),
        ("Lognormal", RNG.lognormal(3.0, 0.5, 3000)),
        ("Weibull", 40.0 * RNG.weibull(6.0, 3000)),
    ],
)
def test_expressions_reproduce_the_fitted_distribution(expected: str, values: np.ndarray) -> None:
    specs, _ = leader_for(values)
    spec = specs[0]

    assert spec.label == expected
    draws = eval(spec.numpy, {"rng": SizedRng(3)})
    assert draws.mean() == pytest.approx(spec.mean, rel=0.01)
    assert draws.std() == pytest.approx(spec.standard_deviation, rel=0.02)
    arena_mean, arena_std = arena_moments(spec.arena)
    assert arena_mean == pytest.approx(spec.mean, rel=0.002)
    assert arena_std == pytest.approx(spec.standard_deviation, rel=0.002)
    # The fitted moments describe the data they came from.
    assert spec.mean == pytest.approx(values.mean(), rel=0.03)


@pytest.mark.parametrize(
    ("value", "text"),
    [(48.4588, "48.46"), (6.0813, "6.081"), (988035.6, "988000"), (0.000123456, "0.0001235"),
     (25.0, "25"), (1797.2, "1797")],
)
def test_expression_numbers_paste_into_code(value: float, text: str) -> None:
    assert expression_number(value) == text


def test_a_failing_runner_up_is_not_offered() -> None:
    # Weibull-shaped cycle times: the runner-up fails the goodness-of-fit check.
    specs, result = leader_for(45.0 * RNG.weibull(6.0, 1000), unit="seconds")

    assert [spec.label for spec in specs] == ["Weibull"]
    assert result.evidence.distribution_fits[1].ks_pvalue < 0.01


def test_a_plausible_runner_up_is_offered_as_an_alternative() -> None:
    specs, _ = leader_for(RNG.gamma(6.0, 1.7, 60))

    assert len(specs) == 2
    assert specs[1].caution.startswith("Alternative: ")
    assert "AIC behind" in specs[1].caution


def test_a_failing_leader_is_shown_with_a_warning() -> None:
    bimodal = np.concatenate([RNG.normal(3.0, 0.4, 300), RNG.normal(14.0, 1.5, 300)])

    specs, result = leader_for(bimodal[bimodal > 0])

    assert result.evidence.distribution_fits[0].ks_pvalue < 0.01
    assert "Fails the goodness-of-fit check" in specs[0].caution
    assert "empirical distribution" in specs[0].caution


def test_small_samples_are_marked_provisional() -> None:
    specs, _ = leader_for(RNG.gamma(4.0, 2.0, 20))

    assert "Fitted on only 20 values; treat as provisional." in specs[0].caution


def test_no_fit_gives_no_simulation_input() -> None:
    specs, _ = leader_for(np.full(50, 5.0))

    assert specs == []
