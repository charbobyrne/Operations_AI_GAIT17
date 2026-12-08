import math
import warnings
from collections.abc import Sequence

import numpy as np
import pandas as pd
from scipy import stats

from app.analysis.simulation_input import build_simulation_inputs
from app.analysis.statistics import format_number
from app.core.models import (
    BoxPlotSummary,
    DistributionCurvePoint,
    DistributionFitResult,
    ECDFPoint,
    EvidencePackage,
    HistogramBin,
    VisualizationData,
)
from app.core.report_models import EvidenceStrength

DISTRIBUTIONS = (
    ("exponential", "Exponential", stats.expon, ("loc", "scale")),
    ("gamma", "Gamma", stats.gamma, ("shape", "loc", "scale")),
    ("lognormal", "Lognormal", stats.lognorm, ("shape", "loc", "scale")),
    ("weibull", "Weibull", stats.weibull_min, ("shape", "loc", "scale")),
)


def _valid_values(frame: pd.DataFrame, column: str) -> np.ndarray:
    numeric = pd.to_numeric(frame[column], errors="coerce").astype(float)
    return numeric[numeric.gt(0) & np.isfinite(numeric)].to_numpy(dtype=float)


# Durations recorded in whole steps (for example whole minutes) have heavy ties. The KS check
# assumes continuous data, so ties make it reject a correct model. When most values repeat and all
# sit on a common step, each value is spread evenly within its step (fixed seed) before fitting
# and checking, the standard treatment for rounded measurements.
TIE_SHARE_FOR_ROUNDING = 0.5
ROUNDING_SEED = 2026


def recording_step(values: np.ndarray) -> float | None:
    """The step durations were recorded in, when heavy ties show they were rounded; else None."""

    unique = np.unique(values)
    if len(unique) < 2 or 1 - len(unique) / len(values) < TIE_SHARE_FOR_ROUNDING:
        return None
    # Decimal values carry float noise (0.01 arrives as 0.00999...); keep 10 significant figures.
    step = float(f"{np.min(np.diff(unique)):.10g}")
    multiples = (unique - unique[0]) / step
    return step if np.allclose(multiples, np.round(multiples), atol=1e-6) else None


def spread_within_step(values: np.ndarray, step: float) -> np.ndarray:
    """Each value spread uniformly over its rounding interval; values stay positive."""

    spread = values + np.random.default_rng(ROUNDING_SEED).uniform(-step / 2, step / 2, len(values))
    return np.where(spread > 0, spread, values)


def _fit_candidates(values: np.ndarray) -> list[tuple[DistributionFitResult, object, Sequence[float]]]:
    if len(values) < 5 or np.allclose(values, values[0]):
        return []

    fitted: list[tuple[DistributionFitResult, object, Sequence[float]]] = []
    for name, label, distribution, parameter_names in DISTRIBUTIONS:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parameters = distribution.fit(values, floc=0)
                log_likelihood = float(np.sum(distribution.logpdf(values, *parameters)))
                ks_statistic, ks_pvalue = stats.kstest(values, distribution.cdf, args=parameters)
            if not all(
                math.isfinite(value)
                for value in (log_likelihood, float(ks_statistic), float(ks_pvalue))
            ):
                continue
            aic = 2 * len(parameters) - 2 * log_likelihood
            fitted.append(
                (
                    DistributionFitResult(
                        name=name,
                        label=label,
                        parameters={
                            parameter_name: float(value)
                            for parameter_name, value in zip(parameter_names, parameters, strict=True)
                        },
                        ks_statistic=float(ks_statistic),
                        ks_pvalue=float(ks_pvalue),
                        aic=float(aic),
                    ),
                    distribution,
                    parameters,
                )
            )
        except (FloatingPointError, RuntimeError, ValueError):
            continue

    fitted.sort(key=lambda item: item[0].aic)
    if not fitted:
        return []
    best_aic = fitted[0][0].aic
    ranked: list[tuple[DistributionFitResult, object, Sequence[float]]] = []
    for rank, (result, distribution, parameters) in enumerate(fitted, start=1):
        ranked.append(
            (
                result.model_copy(update={"rank": rank, "delta_aic": result.aic - best_aic}),
                distribution,
                parameters,
            )
        )
    return ranked


def _histogram(values: np.ndarray) -> list[HistogramBin]:
    if np.allclose(values, values[0]):
        half_width = max(abs(values[0]) * 0.05, 0.5)
        edges = np.array([values[0] - half_width, values[0] + half_width])
    else:
        bin_count = max(5, min(30, math.ceil(math.sqrt(len(values)))))
        edges = np.linspace(float(values.min()), float(values.max()), bin_count + 1)
    counts, _ = np.histogram(values, bins=edges)
    densities, _ = np.histogram(values, bins=edges, density=True)
    return [
        HistogramBin(
            start=float(edges[index]),
            end=float(edges[index + 1]),
            count=int(counts[index]),
            density=float(densities[index]),
        )
        for index in range(len(counts))
    ]


def _ecdf(values: np.ndarray, maximum_points: int = 250) -> list[ECDFPoint]:
    ordered = np.sort(values)
    if len(ordered) > maximum_points:
        indices = np.unique(np.linspace(0, len(ordered) - 1, maximum_points, dtype=int))
    else:
        indices = np.arange(len(ordered))
    return [
        ECDFPoint(
            x=float(ordered[index]),
            cumulative_probability=float((index + 1) / len(ordered)),
        )
        for index in indices
    ]


def _box_plot(values: np.ndarray) -> BoxPlotSummary:
    first_quartile, median, third_quartile = np.quantile(values, [0.25, 0.5, 0.75])
    interquartile_range = third_quartile - first_quartile
    lower_fence = first_quartile - 1.5 * interquartile_range
    upper_fence = third_quartile + 1.5 * interquartile_range
    inliers = values[(values >= lower_fence) & (values <= upper_fence)]
    return BoxPlotSummary(
        whisker_minimum=float(inliers.min()),
        first_quartile=float(first_quartile),
        median=float(median),
        third_quartile=float(third_quartile),
        whisker_maximum=float(inliers.max()),
        lower_fence=float(lower_fence),
        upper_fence=float(upper_fence),
        outlier_count=int(((values < lower_fence) | (values > upper_fence)).sum()),
    )


# Thresholds for how clearly the leading candidate outranks the runner-up (Burnham & Anderson):
# a delta AIC below 4 leaves the runner-up plausible. Goodness-of-fit tests on parameters
# estimated from the same sample cannot confirm a fit, so support is never rated "strong".
MIN_FIT_SAMPLE = 30
CLEAR_DELTA_AIC = 4.0
# A leader that fails the KS check is a poor description of the data. With parameters estimated
# from the same sample the KS p-value is too high, not too low, so a failure is meaningful.
KS_REJECT_PVALUE = 0.01


def assess_leading_fit(fits: list[DistributionFitResult], sample_size: int) -> tuple[EvidenceStrength, str]:
    """Deterministic support level for the leading candidate; never above moderate."""

    if not fits:
        return EvidenceStrength.NOT_ASSESSED, "No distribution ranking was produced."
    leader = fits[0]
    if sample_size < MIN_FIT_SAMPLE:
        return (
            EvidenceStrength.WEAK,
            f"{leader.label} ranks first, but {sample_size} observations are too few for a reliable ranking.",
        )
    if leader.ks_pvalue < KS_REJECT_PVALUE:
        return (
            EvidenceStrength.WEAK,
            (f"{leader.label} ranks first by AIC but fails the Kolmogorov-Smirnov check "
            f"(p < {KS_REJECT_PVALUE:g}), so none of the tested candidates describes these "
            "durations well. The data may mix more than one process."),
        )
    if len(fits) > 1 and fits[1].delta_aic < CLEAR_DELTA_AIC:
        return (
            EvidenceStrength.WEAK,
            (f"{leader.label} ranks first, but {fits[1].label} is within {CLEAR_DELTA_AIC:g} AIC "
            "and remains plausible."),
        )
    return (
        EvidenceStrength.MODERATE,
        (f"{leader.label} is the leading tested candidate by AIC. A candidate ranking is not "
        "confirmation of the process distribution."),
    )


def build_distribution_analysis(
    frame: pd.DataFrame,
    column: str,
    evidence: EvidencePackage,
) -> tuple[EvidencePackage, VisualizationData]:
    values = _valid_values(frame, column)
    step = recording_step(values)
    fitted = _fit_candidates(spread_within_step(values, step) if step else values)
    fits = [result for result, _, _ in fitted]

    x_min = max(0.0, float(values.min()) * 0.8)
    x_max = float(values.max()) * 1.05
    if math.isclose(x_min, x_max):
        x_min = max(0.0, x_min - 0.5)
        x_max += 0.5
    x_values = np.linspace(x_min, x_max, 140)
    curves: list[DistributionCurvePoint] = []
    for result, distribution, parameters in fitted:
        densities = distribution.pdf(x_values, *parameters)
        cumulative = distribution.cdf(x_values, *parameters)
        curves.extend(
            DistributionCurvePoint(
                distribution=result.name,
                label=result.label,
                x=float(x_value),
                density=float(density),
                cumulative_probability=float(cdf),
            )
            for x_value, density, cdf in zip(x_values, densities, cumulative, strict=True)
            if math.isfinite(float(density)) and math.isfinite(float(cdf))
        )

    support, reason = assess_leading_fit(fits, len(values))
    box_plot = _box_plot(values)
    facts = list(evidence.known_facts)
    if step:
        facts.append(
            f"Durations are recorded in steps of {step:g} {evidence.unit} "
            f"({len(np.unique(values))} distinct values), so each value was spread evenly within "
            "its step before fitting and the goodness-of-fit check."
        )
    if box_plot.outlier_count:
        facts.append(
            f"{box_plot.outlier_count} valid observations lie outside the box-plot fences "
            f"({_fence_text(box_plot.lower_fence, box_plot.upper_fence)}); the mean is "
            "sensitive to them."
        )
    return (
        evidence.model_copy(
            update={
                "distribution_fits": fits,
                "leading_fit_support": support,
                "leading_fit_support_reason": reason,
                "outlier_count": box_plot.outlier_count,
                "recording_step": step,
                "known_facts": facts,
                "simulation_inputs": build_simulation_inputs(
                    fits, evidence.unit, len(values), MIN_FIT_SAMPLE, KS_REJECT_PVALUE,
                    float(values.min()), step,
                ),
            }
        ),
        VisualizationData(
            histogram=_histogram(values),
            distribution_curves=curves,
            ecdf=_ecdf(values),
            box_plot=box_plot,
        ),
    )


def _fence_text(lower: float, upper: float) -> str:
    """The fences as a reader sees them; a lower fence at or below zero cannot flag a duration."""

    if lower <= 0:
        return f"above {format_number(upper)}"
    return f"below {format_number(lower)} or above {format_number(upper)}"
