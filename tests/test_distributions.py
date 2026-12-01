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
