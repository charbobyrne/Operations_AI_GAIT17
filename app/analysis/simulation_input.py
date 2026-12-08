"""Copy-ready simulation inputs for the top-ranked fits, built by code from the fitted parameters.

The proposal promises "a possible simulation input". An engineer cannot paste SciPy's
(shape, loc, scale) into a simulation tool, so each of the top two candidates is restated as:

- plain moments of the fitted distribution (mean, standard deviation, median);
- an Arena expression (EXPO, GAMM, WEIB, LOGN, using Arena's parameter order);
- a NumPy expression, usable directly in SimPy or any Python simulation.

Every fit here uses a location of 0, so the expressions need no shift. Numbers are rounded to
four significant figures and written without exponents or thousands separators so they paste
into code. No model writes or edits these values.
"""

import math
from decimal import Decimal

from scipy import stats

from app.core.models import DistributionFitResult, SimulationInputSpec

MAX_SIMULATION_INPUTS = 2
SIGNIFICANT_FIGURES = 4
# Every fit starts at zero. When a process has a minimum time (a setup that always takes at least
# 25 minutes), a fit through zero still generates shorter values, and the KS check rarely notices
# because it is insensitive in the tails. Even a correct model puts about 1/(n + 1) of its values
# below the minimum of n observations, so the card warns only above five times that share, and
# never below 1%.
MAX_SHARE_BELOW_MINIMUM = 0.01
BELOW_MINIMUM_MULTIPLE = 5


def expression_number(value: float) -> str:
    """A number for code: four significant figures, no exponent, no separators."""

    if value == 0 or not math.isfinite(value):
        return "0"
    text = format(Decimal(f"{value:.{SIGNIFICANT_FIGURES}g}"), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _frozen(fit: DistributionFitResult):
    p = fit.parameters
    if fit.name == "exponential":
        return stats.expon(loc=p["loc"], scale=p["scale"])
    if fit.name == "gamma":
        return stats.gamma(p["shape"], loc=p["loc"], scale=p["scale"])
    if fit.name == "lognormal":
        return stats.lognorm(p["shape"], loc=p["loc"], scale=p["scale"])
    if fit.name == "weibull":
        return stats.weibull_min(p["shape"], loc=p["loc"], scale=p["scale"])
    raise ValueError(f"No simulation expression for distribution '{fit.name}'.")


def _expressions(fit: DistributionFitResult, mean: float, std: float) -> tuple[dict[str, float], str, str]:
    """Plain parameters, the Arena expression, and the NumPy expression for one fit."""

    p, n = fit.parameters, expression_number
    if fit.name == "exponential":
        return {"mean": p["scale"]}, f"EXPO({n(p['scale'])})", f"rng.exponential({n(p['scale'])})"
    if fit.name == "gamma":
        return (
            {"shape (alpha)": p["shape"], "scale (beta)": p["scale"]},
            f"GAMM({n(p['scale'])}, {n(p['shape'])})",
            f"rng.gamma({n(p['shape'])}, {n(p['scale'])})",
        )
    if fit.name == "weibull":
        return (
            {"shape (alpha)": p["shape"], "scale (beta)": p["scale"]},
            f"WEIB({n(p['scale'])}, {n(p['shape'])})",
            f"{n(p['scale'])} * rng.weibull({n(p['shape'])})",
        )
    # Lognormal: Arena's LOGN takes the mean and standard deviation of the durations themselves;
    # NumPy takes the mean and standard deviation of their natural logarithm.
    log_mean = math.log(p["scale"])
    return (
        {"log-mean (mu)": log_mean, "log-sd (sigma)": p["shape"]},
        f"LOGN({n(mean)}, {n(std)})",
        f"rng.lognormal({n(log_mean)}, {n(p['shape'])})",
    )


def _caution(
    fit: DistributionFitResult, leader: DistributionFitResult, sample_size: int,
    min_sample: int, reject_pvalue: float, share_below: float, floor: float, unit: str,
) -> str:
    notes = []
    if share_below > max(MAX_SHARE_BELOW_MINIMUM, BELOW_MINIMUM_MULTIPLE / (sample_size + 1)):
        notes.append(
            f"Generates {share_below:.1%} of values below the shortest observed duration "
            f"({floor:g} {unit}); if the process has a minimum time, those values are impossible."
        )
    if fit.rank > 1:
        notes.append(f"Alternative: {fit.delta_aic:.1f} AIC behind {leader.label}.")
    if fit.ks_pvalue < reject_pvalue:
        notes.append(
            "Fails the goodness-of-fit check; do not use without review. An empirical "
            "distribution of the observed values may describe the data better."
        )
    if sample_size < min_sample:
        notes.append(f"Fitted on only {sample_size} values; treat as provisional.")
    if not notes:
        notes.append("Leading tested candidate; a ranking is not proof of the process distribution.")
    return " ".join(notes)


def build_simulation_inputs(
    fits: list[DistributionFitResult], unit: str, sample_size: int,
    min_sample: int, reject_pvalue: float, observed_minimum: float, step: float | None = None,
) -> list[SimulationInputSpec]:
    """Copy-ready inputs for the leader and a plausible runner-up; empty when nothing was fitted.

    The runner-up is offered only when it passes the goodness-of-fit check: a failing
    alternative is not a usable input, and the leader's own caution covers a failing leader.
    """

    shown = fits[:1] + [fit for fit in fits[1:MAX_SIMULATION_INPUTS] if fit.ks_pvalue >= reject_pvalue]
    specs = []
    for fit in shown:
        frozen = _frozen(fit)
        # A value recorded as 1 whole minute may have been as short as half a minute.
        floor = observed_minimum - step / 2 if step else observed_minimum
        share_below = float(frozen.cdf(floor))
        mean, std, median = (float(frozen.mean()), float(frozen.std()), float(frozen.median()))
        parameters, arena, numpy_expression = _expressions(fit, mean, std)
        specs.append(
            SimulationInputSpec(
                rank=fit.rank,
                distribution=fit.name,
                label=fit.label,
                unit=unit,
                mean=mean,
                standard_deviation=std,
                median=median,
                parameters=parameters,
                arena=arena,
                numpy=numpy_expression,
                caution=_caution(
                    fit, fits[0], sample_size, min_sample, reject_pvalue, share_below, floor, unit
                ),
            )
        )
    return specs
