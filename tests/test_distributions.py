import numpy as np
import pandas as pd

from app.analysis.distributions import build_distribution_analysis
from app.analysis.statistics import analyze_duration_column


def test_distribution_analysis_produces_ranked_fits_and_chart_data() -> None:
    values = np.random.default_rng(17).lognormal(mean=4.5, sigma=0.45, size=180)
    frame = pd.DataFrame({"duration": values})
    evidence = analyze_duration_column(frame, "duration", "seconds")

    updated, visualizations = build_distribution_analysis(frame, "duration", evidence)

    assert len(updated.distribution_fits) == 4
    assert [fit.rank for fit in updated.distribution_fits] == [1, 2, 3, 4]
    assert updated.distribution_fits[0].delta_aic == 0
    assert all(fit.delta_aic >= 0 for fit in updated.distribution_fits)
    assert sum(item.count for item in visualizations.histogram) == len(values)
    assert visualizations.ecdf[-1].cumulative_probability == 1
    assert visualizations.distribution_curves
    assert visualizations.box_plot.whisker_minimum <= visualizations.box_plot.median
    assert visualizations.box_plot.median <= visualizations.box_plot.whisker_maximum


def test_uniform_values_skip_unreliable_distribution_ranking() -> None:
    frame = pd.DataFrame({"duration": [5.0] * 20})
    evidence = analyze_duration_column(frame, "duration", "minutes")

    updated, visualizations = build_distribution_analysis(frame, "duration", evidence)

    assert updated.distribution_fits == []
    assert len(visualizations.histogram) == 1
    assert visualizations.box_plot.outlier_count == 0


def test_leading_fit_support_is_never_strong() -> None:
    from app.analysis.distributions import assess_leading_fit
    from app.core.models import DistributionFitResult
    from app.core.report_models import EvidenceStrength

    def fit(label: str, delta: float) -> DistributionFitResult:
        return DistributionFitResult(
            name=label.lower(), label=label, parameters={}, ks_statistic=0.1,
            ks_pvalue=0.9, aic=100 + delta, delta_aic=delta,
        )

    assert assess_leading_fit([], 500)[0] == EvidenceStrength.NOT_ASSESSED
    assert assess_leading_fit([fit("Gamma", 0), fit("Weibull", 30)], 20)[0] == EvidenceStrength.WEAK
    assert assess_leading_fit([fit("Gamma", 0), fit("Weibull", 1.5)], 500)[0] == EvidenceStrength.WEAK
    assert assess_leading_fit([fit("Gamma", 0), fit("Weibull", 30)], 500)[0] == EvidenceStrength.MODERATE
