import json
import sys
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from openai import OpenAIError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ai.client import OpenAIClient
from app.analysis.columns import estimate_inputs_from_columns
from app.analysis.statistics import AnalysisError, describe_exclusions, preview_exclusions
from app.chat.client import DockerModelRunnerClient
from app.chat.models import ChatMessage
from app.chat.service import ReportChatService
from app.core.config import get_settings
from app.core.models import OperationalInputs
from app.data.csv_loader import (
    CSVValidationError,
    candidate_numeric_columns,
    default_duration_column,
    load_csv,
    unit_from_name,
)
from app.orchestration.pipeline import (
    estimate_column_review,
    estimate_pipeline_cost,
    record_column_review_usage,
    record_pipeline_usage,
    review_columns,
    run_pipeline,
    usage_cost_usd,
)
from ui.workspace import (
    conversation_topic,
    load_workspace_styles,
    preview_card,
    section_header,
    select_section,
    show_section_styles,
)

SAMPLE_DATA = ROOT / "sample_data" / "call_center_calls.csv"
CHART_COLORS = ["#38bdf8", "#a78bfa", "#34d399", "#fb7185", "#fbbf24"]
UNITS = ["milliseconds", "seconds", "minutes", "hours"]


def format_usd(value: float) -> str:
    return f"${value:.4f}" if value < 0.01 else f"${value:.3f}"


def render_exclusion_confirmation(data: pd.DataFrame, data_label: str, column: str, unit: str) -> bool:
    """The proposal's approval step: the user sees the excluded rows and confirms the unit.

    The confirmation is keyed to the file, column and unit, so changing any of them clears it.
    """

    try:
        summary, rows = preview_exclusions(data, column)
    except AnalysisError as exc:
        st.error(str(exc))
        return False
    valid = len(data) - summary.total
    with st.container(border=True):
        st.markdown("**Confirm before the run**")
        if summary.total:
            st.warning(
                f"{summary.total} of {len(data):,} rows will be excluded "
                f"({describe_exclusions(summary)}); {valid:,} will be analyzed."
            )
            st.dataframe(rows, hide_index=True, width="stretch")
            if summary.total > len(rows):
                st.caption(f"Showing the first {len(rows)} of {summary.total} excluded rows.")
        else:
            st.success(f"All {len(data):,} rows in '{column}' are valid; none will be excluded.")
        return st.checkbox(
            f"I confirm the unit is {unit} and the rows to exclude",
            key=f"confirm_exclusions_{hash((data_label, len(data), column, unit))}",
        )


def render_cost_estimate(estimate, live: bool) -> None:
    """Show the pre-run token and cost estimate; computing it calls no model."""

    prefix = "This OpenAI run" if live else "An OpenAI run on this data"
    basis = (
        f"calibrated from {estimate.calibration_runs} earlier live run(s)"
        if estimate.calibration_runs
        else "not yet calibrated by earlier live runs"
    )
    st.markdown(
        f"**Estimated API cost:** {prefix} should cost about "
        f"**{format_usd(estimate.estimated_cost_usd)}** "
        f"(~{estimate.estimated_input_tokens:,} input and "
        f"~{estimate.estimated_output_tokens:,} output tokens), "
        f"and at most **{format_usd(estimate.maximum_cost_usd)}** under the safety limits."
    )
    st.caption(
        f"Estimate {basis}. Prices: ${estimate.price_input_per_million:.2f} input and "
        f"${estimate.price_output_per_million:.2f} output per million tokens, from your settings. "
        "Estimating does not call any model."
    )
    if estimate.exceeds_input_limit:
        st.warning("This data's evidence exceeds the configured API input limit; a live run would stop.")
    with st.expander("Estimate by stage", expanded=False):
        st.dataframe(
            pd.DataFrame(
                {
                    "Stage": stage.task,
                    "Model": stage.model,
                    "Input tokens": stage.estimated_input_tokens,
                    "Output tokens": stage.estimated_output_tokens,
                    "Max input": stage.maximum_input_tokens,
                    "Max output": stage.maximum_output_tokens,
                }
                for stage in estimate.stages
            ),
            hide_index=True,
            width="stretch",
        )


def confirm_token_allowance(estimate, selection: tuple) -> bool:
    """Require explicit approval of one live run's token allowance before it can start.

    The approval resets whenever the data, column, unit, or operational inputs change, and after
    every live run.
    """

    calls = len(estimate.stages)
    limits = ", ".join(
        f"{stage.task.replace('_', ' ')} up to {stage.maximum_output_tokens:,}"
        for stage in estimate.stages
    )
    with st.container(border=True):
        st.markdown("**Confirm token allowance for this OpenAI run**")
        st.markdown(
            f"- **Expected use:** ~{estimate.estimated_input_tokens:,} input + "
            f"~{estimate.estimated_output_tokens:,} output = "
            f"~{estimate.estimated_input_tokens + estimate.estimated_output_tokens:,} tokens "
            f"(about {format_usd(estimate.estimated_cost_usd)})\n"
            f"- **Allowance:** {calls} calls ({limits} output tokens). "
            f"Up to ~{estimate.maximum_input_tokens:,} input + "
            f"{estimate.maximum_output_tokens:,} output tokens in total "
            f"(at most {format_usd(estimate.maximum_cost_usd)})\n"
            "- Nothing is retried. If a stage fails, the report shows the explanation written by "
            "code, and the tokens already used are still recorded."
        )
        if estimate.exceeds_input_limit:
            st.error("This data exceeds the input limit, so the run cannot be approved.")
            return False
        approval_key = f"approve_live_{hash(selection)}_{st.session_state.live_runs_started}"
        return st.checkbox(
            f"I approve up to {estimate.maximum_input_tokens + estimate.maximum_output_tokens:,} "
            f"tokens (at most {format_usd(estimate.maximum_cost_usd)}) for one run",
            key=approval_key,
        )


CHOOSE_PRESET = "Fill with example values…"
CLEAR_INPUTS = "Clear both inputs"
# Example values only, for quick tests and demos; the report labels them as examples.
INPUT_PRESETS: dict[str, tuple[float | None, int | None]] = {
    "Example: 60 per hour, 5 resources": (60.0, 5),
    "Example: 12 per hour, 2 resources": (12.0, 2),
    "Example: 120 per hour, 10 resources": (120.0, 10),
    CLEAR_INPUTS: (None, None),
}


def apply_input_preset() -> None:
    """Selectbox callback: copy a preset into both fields, then reset the selectbox."""

    choice = st.session_state.input_preset
    if choice in INPUT_PRESETS:
        rate, resources = INPUT_PRESETS[choice]
        source = "entered" if choice == CLEAR_INPUTS else "example"
        st.session_state.arrival_rate_input = rate
        st.session_state.resource_count_input = resources
        st.session_state.input_sources = {"arrival_rate": source, "resource_count": source}
        st.session_state.input_notes = {}
    st.session_state.input_preset = CHOOSE_PRESET


def mark_input_entered(field: str) -> None:
    """Number-field callback: a value the user typed is theirs; drop any earlier caveat."""

    st.session_state.input_sources = {**st.session_state.input_sources, field: "entered"}
    st.session_state.input_notes = {
        key: note for key, note in st.session_state.input_notes.items() if key != field
    }


def current_operational_inputs(arrival_rate: float | None, resource_count: int | None) -> OperationalInputs:
    """The setup fields as inputs, with where each value came from and its caveat."""

    sources = st.session_state.input_sources
    notes = st.session_state.input_notes
    has_rate, has_resources = bool(arrival_rate), bool(resource_count)
    # The busiest hour belongs to the derived arrival rate; a typed or example rate drops it.
    peak = st.session_state.input_peak if sources.get("arrival_rate") == "derived" else None
    return OperationalInputs(
        peak_hour=peak[0] if peak and has_rate else None,
        peak_arrival_rate_per_hour=peak[1] if peak and has_rate else None,
        arrival_rate_per_hour=arrival_rate if has_rate else None,
        resource_count=int(resource_count) if has_resources else None,
        arrival_rate_source=sources.get("arrival_rate", "entered"),
        resource_count_source=sources.get("resource_count", "entered"),
        notes=[
            notes[field]
            for field, present in (("arrival_rate", has_rate), ("resource_count", has_resources))
            if present and notes.get(field)
        ],
    )


def apply_column_suggestions(review, suggestion, candidates: list[str]) -> None:
    """Button callback: copy AI 1 suggestions and computed estimates into the setup fields."""

    if review.duration_column in candidates:
        st.session_state.duration_column = review.duration_column
    if review.duration_unit in UNITS:
        st.session_state.duration_unit = review.duration_unit
    if suggestion.arrival_rate_per_hour:
        st.session_state.arrival_rate_input = float(suggestion.arrival_rate_per_hour)
        st.session_state.input_sources = {**st.session_state.input_sources, "arrival_rate": "derived"}
        st.session_state.input_peak = (
            (suggestion.peak_hour, suggestion.peak_arrival_rate_per_hour)
            if suggestion.peak_arrival_rate_per_hour
            else None
        )
        st.session_state.input_notes = {
            **st.session_state.input_notes, "arrival_rate": suggestion.arrival_rate_note
        }
    if suggestion.resource_count:
        st.session_state.resource_count_input = int(suggestion.resource_count)
        st.session_state.input_sources = {**st.session_state.input_sources, "resource_count": "derived"}
        st.session_state.input_notes = {
            **st.session_state.input_notes, "resource_count": suggestion.resource_count_note
        }


def current_column_review(data: pd.DataFrame, data_label: str):
    """The stored AI 1 review if it belongs to this file and has not been used by a run yet."""

    stored = st.session_state.column_review
    if stored and stored["label"] == data_label and stored["rows"] == len(data):
        return stored
    return None


def render_column_review(
    data: pd.DataFrame, data_label: str, candidates: list[str], column: str, unit: str
) -> None:
    """AI 1, step 1 of an OpenAI run: one approved call that suggests how to read the file.

    The run that follows reuses this call's client, so its limit of three calls covers AI 1,
    the Interpreter and the Critic together.
    """

    reviewed = current_column_review(data, data_label) is not None
    with st.expander(
        "Step 1 · AI column review (AI 1, one OpenAI call)" + (" · done" if reviewed else ""),
        expanded=not reviewed,
    ):
        st.caption(
            "An OpenAI run has three AI steps: AI 1 reviews the columns, you check the setup, "
            "then AI 2 explains the results and AI 3 checks the explanation. AI 1 receives "
            "column profiles and the first five rows, each cell cut to 40 characters. It "
            "suggests the duration column and unit, plus timestamp and resource columns, from "
            "which code computes the arrival rate and resource count. Nothing changes until "
            "you apply the suggestions."
        )
        note = st.text_input("Anything the AI should know (optional)", max_chars=500, key="column_note")
        estimate = estimate_column_review(data, settings, note)
        whole_run = ""
        try:
            rest = estimate_pipeline_cost(data, column, unit, settings)
            whole_run = (
                f" The whole run (AI 1, AI 2 and AI 3) is about "
                f"**{format_usd(estimate.estimated_cost_usd + rest.estimated_cost_usd)}**, at most "
                f"**{format_usd(estimate.maximum_cost_usd + rest.maximum_cost_usd)}**."
            )
        except (AnalysisError, ValueError):
            pass
        st.markdown(
            f"AI 1: about **{format_usd(estimate.estimated_cost_usd)}**, at most "
            f"**{format_usd(estimate.maximum_cost_usd)}** "
            f"({estimate.maximum_input_tokens + estimate.maximum_output_tokens:,} tokens).{whole_run}"
        )
        approval_key = (
            f"approve_columns_{hash((data_label, len(data)))}_"
            f"{st.session_state.column_reviews_started}"
        )
        approved = st.checkbox(
            "I approve one OpenAI call for the column review",
            key=approval_key,
            disabled=estimate.exceeds_input_limit,
        )
        if st.button("Review columns with AI", disabled=not approved, width="stretch"):
            st.session_state.column_reviews_started += 1
            st.session_state.column_review_error = None
            st.session_state.run_client = None
            client = OpenAIClient(settings)
            try:
                with st.spinner("Reviewing columns..."):
                    review, dropped = review_columns(data, client, note)
                st.session_state.column_review = {
                    "label": data_label,
                    "rows": len(data),
                    "review": review,
                    "dropped": dropped,
                    "usage": list(client.usage_records),
                }
                # AI 2 and AI 3 of this run reuse the client, within its limit of three calls.
                st.session_state.run_client = client
            except (OpenAIError, RuntimeError, ValueError) as exc:
                st.session_state.column_review = None
                used = sum(record.total_tokens for record in client.usage_records)
                st.session_state.column_review_error = (
                    f"Column review failed: {exc} Tokens used: {used:,}."
                )
            record_column_review_usage(
                data,
                client.usage_records,
                settings,
                note,
                completed=st.session_state.column_review is not None,
            )
            st.rerun()

        if st.session_state.column_review_error:
            st.error(st.session_state.column_review_error)
        stored = current_column_review(data, data_label)
        if stored is None:
            return
        review = stored["review"]
        suggestion = estimate_inputs_from_columns(
            data, review.arrival_time_column, review.resource_id_column
        )
        used = sum(record.total_tokens for record in stored["usage"])
        st.markdown(
            f"- **Duration column:** {review.duration_column or 'none found'} "
            f"({review.duration_unit})\n"
            f"- **Arrival timestamps:** {review.arrival_time_column or 'none found'}\n"
            f"- **Resource IDs:** {review.resource_id_column or 'none found'}"
        )
        for note_text in suggestion.notes:
            st.caption(note_text)
        for dropped in stored["dropped"]:
            st.warning(f"Ignored a suggestion: {dropped}.")
        if review.column_meanings:
            st.dataframe(
                pd.DataFrame(item.model_dump() for item in review.column_meanings),
                hide_index=True,
                width="stretch",
            )
        for flag in review.quality_flags:
            st.warning(flag)
        for question in review.questions_for_user:
            st.info(f"Please confirm: {question}")
        st.button(
            "Apply suggestions",
            on_click=apply_column_suggestions,
            args=(review, suggestion, candidates),
            width="stretch",
        )
        st.caption(
            f"Review used {used:,} tokens. Suggestions are provisional: check the setup below, "
            "then run AI 2 and AI 3. The report records what AI 1 suggested and what you kept."
        )


def render_data_quality_chart(evidence) -> None:
    exclusions = evidence.exclusions
    frame = pd.DataFrame(
        {
            "category": ["Valid", "Blank", "Non-numeric", "Non-positive"],
            "records": [
                evidence.row_count_valid,
                exclusions.blank,
                exclusions.non_numeric,
                exclusions.non_positive,
            ],
            "group": ["Records"] * 4,
        }
    )
    chart = (
        alt.Chart(frame)
        .mark_bar(cornerRadius=5, height=34)
        .encode(
            x=alt.X("records:Q", title="Records", stack="zero"),
            y=alt.Y("group:N", title=None, axis=None),
            color=alt.Color(
                "category:N",
                title="Validation result",
                scale=alt.Scale(
                    domain=["Valid", "Blank", "Non-numeric", "Non-positive"],
                    range=["#34d399", "#64748b", "#fbbf24", "#fb7185"],
                ),
            ),
            tooltip=["category:N", "records:Q"],
        )
        .properties(height=95)
    )
    st.altair_chart(
        chart,
        width="stretch",
        alt="Validated records compared with blank, non-numeric, and non-positive exclusions.",
    )


def render_distribution_chart(result, compact: bool = False) -> None:
    histogram = pd.DataFrame(item.model_dump() for item in result.visualizations.histogram)
    curves = pd.DataFrame(item.model_dump() for item in result.visualizations.distribution_curves)
    bars = (
        alt.Chart(histogram)
        .mark_bar(color="#38bdf8", opacity=0.34, stroke="#38bdf8", strokeWidth=1)
        .encode(
            x=alt.X("start:Q", title=f"Duration ({result.evidence.unit})"),
            x2="end:Q",
            y=alt.Y("density:Q", title="Probability density"),
            y2=alt.datum(0),
            tooltip=[
                alt.Tooltip("start:Q", title="From", format=".2f"),
                alt.Tooltip("end:Q", title="To", format=".2f"),
                alt.Tooltip("count:Q", title="Records"),
            ],
        )
    )
    if curves.empty:
        st.altair_chart(
            bars.properties(height=300 if compact else 380),
            width="stretch",
            alt="Histogram of validated process durations; no candidate fit was available.",
        )
        return
    lines = (
        alt.Chart(curves)
        .mark_line(strokeWidth=2.2)
        .encode(
            x=alt.X("x:Q", title=f"Duration ({result.evidence.unit})"),
            y=alt.Y("density:Q", title="Probability density"),
            color=alt.Color(
                "label:N",
                title="Candidate fit",
                legend=alt.Legend(orient="bottom") if compact else alt.Undefined,
                scale=alt.Scale(range=CHART_COLORS),
            ),
            tooltip=[
                alt.Tooltip("label:N", title="Distribution"),
                alt.Tooltip("x:Q", title="Duration", format=".2f"),
                alt.Tooltip("density:Q", title="Density", format=".5f"),
            ],
        )
    )
    st.altair_chart(
        (bars + lines).properties(height=300 if compact else 380),
        width="stretch",
        alt="Histogram of validated durations with deterministic candidate distribution overlays.",
    )


def render_ecdf_chart(result) -> None:
    observed = pd.DataFrame(item.model_dump() for item in result.visualizations.ecdf)
    observed["Series"] = "Observed ECDF"
    chart = (
        alt.Chart(observed)
        .mark_line(interpolate="step-after", color="#f8fafc", strokeWidth=3)
        .encode(
            x=alt.X("x:Q", title=f"Duration ({result.evidence.unit})"),
            y=alt.Y(
                "cumulative_probability:Q",
                title="Cumulative probability",
                scale=alt.Scale(domain=[0, 1]),
            ),
            tooltip=[
                alt.Tooltip("x:Q", title="Duration", format=".2f"),
                alt.Tooltip(
                    "cumulative_probability:Q", title="Observed cumulative", format=".3f"
                ),
            ],
        )
    )
    curves = pd.DataFrame(item.model_dump() for item in result.visualizations.distribution_curves)
    if not curves.empty:
        fitted = (
            alt.Chart(curves)
            .mark_line(strokeWidth=2, opacity=0.88)
            .encode(
                x=alt.X("x:Q", title=f"Duration ({result.evidence.unit})"),
                y=alt.Y(
                    "cumulative_probability:Q",
                    title="Cumulative probability",
                    scale=alt.Scale(domain=[0, 1]),
                ),
                color=alt.Color(
                    "label:N",
                    title="Candidate fit",
                    scale=alt.Scale(range=CHART_COLORS),
                ),
                tooltip=[
                    alt.Tooltip("label:N", title="Distribution"),
                    alt.Tooltip("x:Q", title="Duration", format=".2f"),
                    alt.Tooltip(
                        "cumulative_probability:Q", title="Fitted cumulative", format=".3f"
                    ),
                ],
            )
        )
        chart += fitted
    st.altair_chart(
        chart.properties(height=360),
        width="stretch",
        alt="Observed empirical cumulative distribution compared with candidate fitted distributions.",
    )


def render_box_summary(result) -> None:
    box = result.visualizations.box_plot
    frame = pd.DataFrame([box.model_dump() | {"series": result.evidence.column}])
    whisker = (
        alt.Chart(frame)
        .mark_rule(color="#94a3b8", strokeWidth=3)
        .encode(
            x=alt.X("whisker_minimum:Q", title=f"Duration ({result.evidence.unit})"),
            x2="whisker_maximum:Q",
            y=alt.Y("series:N", title=None, axis=None),
        )
    )
    box_mark = (
        alt.Chart(frame)
        .mark_bar(color="#38bdf8", opacity=0.65, size=42, cornerRadius=4)
        .encode(x="first_quartile:Q", x2="third_quartile:Q", y="series:N")
    )
    median = (
        alt.Chart(frame)
        .mark_tick(color="#f8fafc", thickness=4, size=48)
        .encode(x="median:Q", y="series:N")
    )
    endpoints = (
        alt.Chart(frame)
        .transform_fold(
            ["whisker_minimum", "whisker_maximum"], as_=["endpoint", "value"]
        )
        .mark_tick(color="#94a3b8", thickness=3, size=28)
        .encode(x="value:Q", y="series:N")
    )
    st.altair_chart(
        (whisker + box_mark + median + endpoints).properties(height=120),
        width="stretch",
        alt=(
            "Box-and-whisker summary of validated durations showing quartiles, median, and "
            f"non-outlier range; {box.outlier_count} potential outliers."
        ),
    )
    st.caption(
        f"Potential outliers: **{box.outlier_count}** · Middle 50%: "
        f"**{box.first_quartile:.2f}–{box.third_quartile:.2f} {result.evidence.unit}**"
    )


def render_simulation_inputs(evidence, report) -> None:
    """Copy-ready service-time inputs, built by code from the fitted parameters."""

    if not report.grounding.passed:
        st.error("Review required: the report was blocked, so no input is offered for use.")
    elif report.missing_information:
        st.warning(
            "Not ready for simulation input. Still needed: "
            + "; ".join(report.missing_information)
            + ". The expressions below are shown for review only."
        )
    else:
        st.success("Ready for simulation input. Review the cautions before use.")
    if not evidence.simulation_inputs:
        st.info("No candidate distribution was fitted, so there is no expression to offer.")
        return
    st.markdown(
        f'<div class="section-note">Each expression returns one service time in '
        f"<b>{escape(evidence.unit)}</b>; convert it if your model uses another time unit. "
        "Arena's order is WEIB(beta, alpha), GAMM(beta, alpha), and LOGN(mean, standard "
        "deviation). Numbers are rounded to four significant figures.</div>",
        unsafe_allow_html=True,
    )
    for spec in evidence.simulation_inputs:
        with st.container(border=True):
            role = "Leading candidate" if spec.rank == 1 else "Alternative"
            st.markdown(f"#### {role}: {spec.label}")
            st.caption(spec.caution)
            moments, code = st.columns([1, 1.4])
            with moments:
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Quantity": [
                                f"Mean ({spec.unit})", f"Std. deviation ({spec.unit})",
                                f"Median ({spec.unit})", *spec.parameters,
                            ],
                            "Value": [
                                spec.mean, spec.standard_deviation, spec.median,
                                *spec.parameters.values(),
                            ],
                        }
                    ),
                    hide_index=True,
                    width="stretch",
                    column_config={"Value": st.column_config.NumberColumn(format="%.4g")},
                )
            with code:
                st.markdown("**Arena expression**")
                st.code(spec.arena, language=None)
                st.markdown("**Python (NumPy, SimPy)**")
                st.code(
                    "import numpy as np\n"
                    "rng = np.random.default_rng()\n"
                    f"service_time = {spec.numpy}  # {spec.unit}",
                    language="python",
                )


def render_fit_comparison(evidence) -> None:
    if not evidence.distribution_fits:
        st.info("This sample is too small or too uniform for a meaningful candidate-fit ranking.")
        return
    frame = pd.DataFrame(item.model_dump() for item in evidence.distribution_fits)
    chart = (
        alt.Chart(frame)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            x=alt.X("ks_statistic:Q", title="KS distance (lower is better)"),
            y=alt.Y("label:N", title=None, sort=alt.SortField(field="rank", order="ascending")),
            color=alt.Color(
                "delta_aic:Q",
                title="ΔAIC",
                scale=alt.Scale(scheme="blues", reverse=True),
            ),
            tooltip=[
                alt.Tooltip("rank:Q", title="Rank"),
                alt.Tooltip("label:N", title="Distribution"),
                alt.Tooltip("ks_statistic:Q", title="KS distance", format=".4f"),
                alt.Tooltip("ks_pvalue:Q", title="KS p-value", format=".4f"),
                alt.Tooltip("aic:Q", title="AIC", format=".2f"),
                alt.Tooltip("delta_aic:Q", title="ΔAIC", format=".2f"),
            ],
        )
        .properties(height=240)
    )
    st.altair_chart(
        chart,
        width="stretch",
        alt="Candidate distribution comparison using KS distance and delta AIC; lower is better.",
    )


st.set_page_config(page_title="Operations AI", page_icon="📊", layout="wide")
st.markdown(
    """
    <style>
    .block-container {max-width: 1280px; padding-top: 1.8rem; padding-bottom: 3rem;}
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(56,189,248,.10), var(--secondary-background-color));
        border: 1px solid rgba(125, 211, 252, .22);
        padding: 1rem 1.1rem;
        border-radius: 14px;
    }
    [data-testid="stMetricValue"] {font-weight: 700;}
    .hero {
        padding: 1.4rem 1.6rem;
        border: 1px solid rgba(125, 211, 252, .20);
        border-radius: 18px;
        background: linear-gradient(125deg, rgba(14,165,233,.16), rgba(139,92,246,.08));
        margin-bottom: 1.25rem;
    }
    .eyebrow {color: #7dd3fc; font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 700;}
    .status-ready {border-left: 5px solid #34d399; padding: .9rem 1rem; background: rgba(52,211,153,.08); border-radius: 8px;}
    .status-blocked {border-left: 5px solid #fb7185; padding: .9rem 1rem; background: rgba(251,113,133,.08); border-radius: 8px;}
    .section-note {color: #94a3b8; margin-top: -.45rem; margin-bottom: .8rem;}
    div[data-testid="stVerticalBlockBorderWrapper"] {border-color: rgba(148,163,184,.22); border-radius: 14px;}
    </style>
    """,
    unsafe_allow_html=True,
)

for key, default in {
    "test_open": False,
    "environment_running": False,
    "pipeline_result": None,
    "chat_transcript": [],
    "active_section": None,
    "chat_pinned": False,
    "live_runs_started": 0,
    "run_messages": [],
    "column_reviews_started": 0,
    "column_review": None,
    "column_review_error": None,
    "run_client": None,
    "arrival_rate_input": None,
    "resource_count_input": None,
    "input_preset": CHOOSE_PRESET,
    "input_sources": {},
    "input_notes": {},
    "input_peak": None,
    "duration_unit": "seconds",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

settings = get_settings()

load_workspace_styles()
with st.container(key="top_navigation"):
    brand, menu = st.columns([5, 1])
    brand.markdown("### Operations AI")
    with menu, st.popover("☰ Menu", width="stretch"):
        if st.button("Analysis workspace", width="stretch"):
            st.session_state.test_open = True
        st.button("Report overview", on_click=select_section, args=(None,),
                  disabled=st.session_state.pipeline_result is None, width="stretch")
        st.caption("Process analytics · Evidence first")

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">Operations intelligence workspace</div>
      <h1 style="margin:.25rem 0 .35rem 0;">Process-time analysis you can audit</h1>
      <div style="color:#cbd5e1;">Validate uploaded data, compare service-time distributions,
      and produce a grounded operational interpretation.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.test_open:
    left, right = st.columns([1.7, 1])
    with left:
        st.subheader("A guided, evidence-first workflow")
        st.write(
            "Open the **Analysis workspace** to inspect a sample dataset or upload your own CSV. "
            "The backend calculates every number and chart; the AI stages explain and critique "
            "only the validated evidence."
        )
        st.markdown("**Workflow:** Prepare data → Run analysis → Review evidence → Export report")
    with right, st.container(border=True):
        st.markdown("#### Workspace status")
        st.write("**Environment:** Not started")
        st.write("**Available module:** Analysis workspace")
        st.write("**Live-call ceiling:** 3")
    if st.button("Open workspace", type="primary"):
        st.session_state.test_open = True
        st.rerun()
    st.stop()

with st.expander("Analysis setup", expanded=st.session_state.pipeline_result is None):
    st.markdown("### 1 · Prepare the environment")
    ready_items = {
        "Sample dataset": SAMPLE_DATA.exists(),
        "Primary model": bool(settings.openai_model_primary),
        "OpenAI key": bool(settings.openai_api_key),
    }
    status_columns = st.columns(len(ready_items))
    for status_column, (label, ready) in zip(status_columns, ready_items.items(), strict=True):
        status_column.metric(label, "Ready" if ready else "Optional" if label == "OpenAI key" else "Missing")

    required_ready = ready_items["Sample dataset"] and ready_items["Primary model"]
    if not st.session_state.environment_running:
        if not required_ready:
            st.error("The sample dataset or primary-model configuration is missing.")
            st.button("Start workspace", disabled=True, width="stretch")
            st.stop()
        st.info(
            "Starting prepares the local pipeline. It does not spend API credits. "
            "Without a configured key, the workspace remains available in Offline mode."
        )
        if st.button("Start workspace", type="primary", width="stretch"):
            st.session_state.environment_running = True
            st.rerun()
        st.stop()

    st.caption("Workspace ready. Choose a dataset to begin a new analysis.")

    st.markdown("### 2 · Choose the data and run mode")
    source = st.radio(
        "Data source",
        ["Included call-center sample", "Upload my own CSV"],
        horizontal=True,
        label_visibility="collapsed",
    )

    try:
        if source == "Included call-center sample":
            data = load_csv(SAMPLE_DATA.read_bytes())
            data_label = SAMPLE_DATA.name
        else:
            uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])
            if uploaded_file is None:
                st.info("Choose a CSV to continue.")
                st.stop()
            data = load_csv(uploaded_file.getvalue())
            data_label = uploaded_file.name
    except CSVValidationError as exc:
        st.error(str(exc))
        st.stop()

    candidates = candidate_numeric_columns(data)
    if not candidates:
        st.error("No column contains numeric values that can be analyzed.")
        st.stop()

    if st.session_state.get("duration_column") not in candidates:
        # A new file: start from the column that looks like a duration, never an ID column.
        st.session_state.duration_column = (
            "handle_seconds"
            if "handle_seconds" in candidates
            else default_duration_column(data, candidates)
        )
        named_unit = unit_from_name(st.session_state.duration_column)
        if st.session_state.duration_column in data.attrs.get("clock_columns", []):
            named_unit = "seconds"  # clock text is converted to seconds, whatever the name says
        if named_unit in UNITS:
            st.session_state.duration_unit = named_unit
    control_left, control_middle, control_right = st.columns([2, 1, 1])
    column = control_left.selectbox("Duration column", candidates, key="duration_column")
    unit = control_middle.selectbox("Unit", UNITS, key="duration_unit")
    if column in data.attrs.get("clock_columns", []):
        st.info(
            f"'{column}' holds clock-style durations (such as 00:02:53); they were converted to "
            "seconds. Keep the unit as seconds."
        )
    available_modes = ["Offline"] + (["OpenAI"] if settings.openai_api_key else [])
    mode = control_right.selectbox("Pipeline mode", available_modes)
    if mode == "OpenAI":
        render_column_review(data, data_label, candidates, column, unit)

    preset_column, rate_column, resource_column = st.columns([1.2, 1, 1])
    preset_column.selectbox(
        "Quick fill",
        [CHOOSE_PRESET, *INPUT_PRESETS],
        key="input_preset",
        on_change=apply_input_preset,
        help=(
            "Fills both fields with example values for testing. A report built on example "
            "values stays at needs information; type your own values to reach ready."
        ),
    )
    arrival_rate = rate_column.number_input(
        "Arrival rate (per hour, optional)",
        min_value=0.0,
        step=1.0,
        key="arrival_rate_input",
        on_change=mark_input_entered,
        args=("arrival_rate",),
        help="Average number of new jobs per hour. Leave blank if unknown.",
    )
    resource_count = resource_column.number_input(
        "Number of resources (optional)",
        min_value=1,
        max_value=10_000,
        step=1,
        key="resource_count_input",
        on_change=mark_input_entered,
        args=("resource_count",),
        help="People or machines working in parallel. Leave blank if unknown.",
    )
    operational_inputs = current_operational_inputs(arrival_rate, resource_count)
    st.caption(
        "Both inputs are needed for a report that is ready for simulation input. They are taken "
        "as given and are not checked against the data."
    )

    with st.expander(f"Preview · {data_label} · {len(data):,} rows", expanded=False):
        st.dataframe(data.head(25), width="stretch", hide_index=True)

    if mode == "OpenAI":
        st.caption(
            "Run analysis makes two bounded calls: the Interpreter (AI 2) and the Critic (AI 3). "
            "With the column review (AI 1) from step 1, the run uses three calls, the limit."
        )
    else:
        st.caption("Offline mode runs the full deterministic pipeline without API credits.")

    cost_estimate = None
    try:
        cost_estimate = estimate_pipeline_cost(
            data, column, unit, settings, inputs=operational_inputs
        )
    except (AnalysisError, ValueError):
        st.caption("A cost estimate is unavailable until the selected column has valid durations.")
    if cost_estimate is not None:
        render_cost_estimate(cost_estimate, live=mode == "OpenAI")

    exclusions_confirmed = render_exclusion_confirmation(data, data_label, column, unit)
    run_approved = exclusions_confirmed
    column_review = current_column_review(data, data_label) if mode == "OpenAI" else None
    if mode == "OpenAI":
        if column_review is None:
            skip_review = st.checkbox(
                "Run without the AI column review (AI 2 and AI 3 only)",
                key=f"skip_review_{hash((data_label, len(data)))}_{st.session_state.live_runs_started}",
                help="Step 1 is the standard first AI step; skip it only when the setup is already right.",
            )
            run_approved = run_approved and skip_review
        else:
            spent = column_review["usage"]
            st.caption(
                f"AI 1 already used {sum(r.total_tokens for r in spent):,} tokens "
                f"(about {format_usd(usage_cost_usd(spent, settings))}) for this run."
            )
        # Both boxes always render; the run needs both ticked.
        tokens_approved = cost_estimate is not None and confirm_token_allowance(
            cost_estimate,
            (data_label, len(data), column, unit, arrival_rate, resource_count),
        )
        run_approved = run_approved and tokens_approved

    if st.button("Run analysis", type="primary", width="stretch", disabled=not run_approved):
        messages = []
        st.session_state.pipeline_result = None
        st.session_state.chat_transcript = []
        st.session_state.active_section = None
        ai_client = None
        try:
            with st.spinner("Validating data, fitting distributions, and preparing the report..."):
                review_client = st.session_state.run_client
                if mode != "OpenAI":
                    ai_client = None
                elif column_review is not None and review_client is not None:
                    ai_client = review_client  # one client, one limit of three calls, per run
                else:
                    ai_client = OpenAIClient(settings)
                st.session_state.pipeline_result = run_pipeline(
                    data,
                    column,
                    unit,
                    ai_client=ai_client,
                    inputs=operational_inputs,
                    exclusions_confirmed=exclusions_confirmed,
                    column_review=column_review["review"] if column_review else None,
                )
            result_now = st.session_state.pipeline_result
            if result_now.ai_fallback:
                withheld = (
                    f"AI text was withheld ({result_now.ai_fallback}). The report shows the "
                    "explanation written by code; status, statistics, and fit are unaffected."
                )
                messages.append(("warning", withheld))
            if result_now.usage:
                used = sum(record.total_tokens for record in result_now.usage)
                spent = format_usd(usage_cost_usd(result_now.usage, settings))
                messages.append(
                    ("info", f"Tokens used: {used:,} in {len(result_now.usage)} call(s), about {spent}.")
                )
        except (AnalysisError, OpenAIError, RuntimeError, ValueError) as exc:
            messages.append(("error", f"Analysis failed: {exc}"))
            if ai_client is not None and ai_client.usage_records:
                used = sum(record.total_tokens for record in ai_client.usage_records)
                spent = format_usd(usage_cost_usd(ai_client.usage_records, settings))
                calls = len(ai_client.usage_records)
                note = f"Tokens used before stopping: {used:,} in {calls} call(s), about {spent}."
                messages.append(("info", note))
        finally:
            if ai_client is not None and cost_estimate is not None:
                try:
                    finished = st.session_state.pipeline_result
                    record_pipeline_usage(
                        cost_estimate,
                        ai_client.usage_records,
                        settings,
                        completed=finished is not None and finished.ai_completed,
                    )
                except OSError as exc:
                    messages.append(
                        ("warning", f"Token usage could not be saved to the local history: {exc}")
                    )
        st.session_state.run_messages = messages
        if mode == "OpenAI":
            # A new approval key unticks the allowance box, so each live run needs a fresh approval.
            st.session_state.live_runs_started += 1
            # The review and its client belong to the run that used them; the next run starts again.
            st.session_state.column_review = None
            st.session_state.run_client = None
            st.rerun()

    for level, text in st.session_state.run_messages:
        getattr(st, level)(text)

result = st.session_state.pipeline_result
if result is None:
    st.stop()

evidence = result.evidence
report = result.final_report
blocked = not report.grounding.passed
status_class = "status-blocked" if blocked else "status-ready"
status_title = "Review required" if blocked else "Analysis complete"
st.markdown("### 3 · Review the result")
st.markdown(
    f'<div class="{status_class}"><b>{status_title}</b><br>'
    f"{escape(report.grounding.summary)}</div>",
    unsafe_allow_html=True,
)

first, second, third, fourth, fifth = st.columns(5)
first.metric("Input rows", f"{evidence.row_count_original:,}")
second.metric("Valid rows", f"{evidence.row_count_valid:,}")
third.metric("Excluded", f"{evidence.exclusions.total:,}")
fourth.metric("Median", f"{evidence.statistics.median:.2f}")
fifth.metric("Mean", f"{evidence.statistics.mean:.2f}")

section = st.session_state.active_section
st.markdown("### Your report at a glance")
st.caption("Hover for a full-size preview here. Click to open, scroll, and explore the category.")
row_one = st.columns(3)
row_two = st.columns(3)
with row_one[0]:
    preview_card("executive", "Executive view",
                 "Review required" if blocked else "Needs more information"
                 if report.missing_information else "Ready for simulation input",
                 report.grounding.summary if blocked else report.executive_summary[:180],
                 "Read the conclusion, required inputs, and recommended next actions.", result)
with row_one[1]:
    preview_card("distribution", "Distribution fit",
                 evidence.distribution_fits[0].label if evidence.distribution_fits else "No ranked fit",
                 f"{len(evidence.distribution_fits)} candidate distributions compared.",
                 "Explore observed durations, density curves, cumulative fit, and rankings.", result,
                 chart=lambda: render_distribution_chart(result, compact=True))
with row_one[2]:
    leader_input = evidence.simulation_inputs[0] if evidence.simulation_inputs else None
    preview_card("simulation", "Simulation input",
                 leader_input.arena if leader_input else "No fitted input",
                 "Not ready: see missing information." if report.missing_information
                 else "Ready to paste into a simulation model.",
                 "Copy Arena or Python expressions, with the fitted mean and spread.", result)
with row_two[0]:
    preview_card("quality", "Data quality", f"{evidence.row_count_valid:,} valid rows",
                 f"{evidence.exclusions.total:,} excluded from {evidence.row_count_original:,} inputs.",
                 f"Median {evidence.statistics.median:.2f} {evidence.unit}. "
                 "Inspect exclusions, spread, and potential outliers.", result,
                 chart=lambda: render_data_quality_chart(evidence))
with row_two[1]:
    preview_card("agents", "Agent review", "Review required" if blocked else "Reports available",
                 "Analyst → Interpreter → Critic",
                 "Read each stage's findings and limitations.", result)
with row_two[2]:
    preview_card("technical", "Technical details", f"Schema {report.schema_version}",
                 f"{sum(item.total_tokens for item in result.usage):,} product API tokens recorded.",
                 "Inspect versioned contracts, source evidence, and API usage.", result)
show_section_styles(section)

with st.container(key="detail_executive", border=True):
    section_header("executive", "Executive view")
    left, right = st.columns([1.15, 1])
    with left, st.container(border=True):
        st.markdown("#### What the evidence supports")
        st.write(report.executive_summary)
        if evidence.distribution_fits:
            best = evidence.distribution_fits[0]
            st.markdown(
                f"**Leading candidate:** {best.label} · KS distance `{best.ks_statistic:.4f}` "
                f"· ΔAIC `{best.delta_aic:.2f}`"
            )
        else:
            st.warning("No reliable candidate distribution ranking is available.")
    with right, st.container(border=True):
        st.markdown("#### Before making an operational claim")
        for missing in report.missing_information:
            st.markdown(f"- {missing.capitalize()}")
        supplied = evidence.operational_inputs
        if evidence.offered_utilization is not None:
            st.metric("Offered utilization", f"{evidence.offered_utilization:.1%}")
            st.caption(
                f"From your inputs: {supplied.arrival_rate_per_hour:g} arrivals per hour and "
                f"{supplied.resource_count} resource(s). At or above 100%, the queue grows "
                "without limit."
            )
        else:
            st.caption("Service times alone do not establish a bottleneck or resource requirement.")
    if report.recommendations:
        st.markdown("#### Recommended next actions")
        for recommendation in report.recommendations:
            with st.container(border=True):
                st.markdown(
                    f"**{recommendation.priority.value.capitalize()} priority · "
                    f"{recommendation.action}**"
                )
                st.caption(recommendation.rationale)
    st.markdown("#### Record quality")
    render_data_quality_chart(evidence)

with st.container(key="detail_distribution", border=True):
    section_header("distribution", "Distribution fit")
    st.markdown("#### Observed shape and candidate density curves")
    st.markdown(
        '<div class="section-note">Curves are calculated by SciPy from validated durations. '
        "A leading candidate is not proof of the true process distribution.</div>",
        unsafe_allow_html=True,
    )
    render_distribution_chart(result)
    comparison_left, comparison_right = st.columns([1.2, 1])
    with comparison_left:
        st.markdown("#### Cumulative fit")
        render_ecdf_chart(result)
    with comparison_right:
        st.markdown("#### Candidate ranking")
        render_fit_comparison(evidence)
        if evidence.distribution_fits:
            fit_table = pd.DataFrame(
                {
                    "Rank": [fit.rank for fit in evidence.distribution_fits],
                    "Candidate": [fit.label for fit in evidence.distribution_fits],
                    "KS distance": [fit.ks_statistic for fit in evidence.distribution_fits],
                    "ΔAIC": [fit.delta_aic for fit in evidence.distribution_fits],
                }
            )
            st.dataframe(
                fit_table,
                hide_index=True,
                width="stretch",
                column_config={
                    "KS distance": st.column_config.NumberColumn(format="%.4f"),
                    "ΔAIC": st.column_config.NumberColumn(format="%.2f"),
                },
            )

with st.container(key="detail_simulation", border=True):
    section_header("simulation", "Simulation input")
    render_simulation_inputs(evidence, report)

with st.container(key="detail_quality", border=True):
    section_header("quality", "Data quality")
    st.caption(report.data_quality.summary)
    st.markdown("#### Validation outcome")
    render_data_quality_chart(evidence)
    stat_left, stat_right = st.columns([1.25, 1])
    with stat_left:
        st.markdown("#### Spread and potential outliers")
        render_box_summary(result)
    with stat_right:
        st.markdown("#### Descriptive statistics")
        stats = evidence.statistics
        st.dataframe(
            pd.DataFrame(
                {
                    "Metric": ["Count", "Mean", "Median", "Std. deviation", "Minimum", "Maximum"],
                    "Value": [
                        stats.count,
                        stats.mean,
                        stats.median,
                        stats.standard_deviation,
                        stats.minimum,
                        stats.maximum,
                    ],
                }
            ),
            hide_index=True,
            width="stretch",
            column_config={"Value": st.column_config.NumberColumn(format="%.3f")},
        )

with st.container(key="detail_agents", border=True):
    section_header("agents", "Agent review")
    for stage in (result.analyst, result.interpreter, result.critic):
        with st.container(border=True):
            heading_left, heading_right = st.columns([4, 1])
            heading_left.markdown(f"#### {stage.stage}")
            heading_right.markdown("**Blocked**" if stage.blocking else "**Passed**")
            st.write(stage.summary)
            for warning in stage.warnings:
                st.warning(warning)
    if result.critic_review is not None:
        with st.container(border=True):
            st.markdown(f"#### Critic (AI 3) verdict: {result.critic_review.verdict}")
            for issue in result.critic_review.issues:
                st.markdown(f"- **{issue.fix}** `{issue.target_id}`: {issue.problem}")
            if not result.critic_review.issues:
                st.caption("The Critic found nothing to remove or qualify.")

with st.container(key="chat_dock"):
    st.markdown("**✦ Report assistant**")
    topic = conversation_topic(st.session_state.chat_transcript)
    st.markdown(f'<div class="chat-topic">{escape(topic)}</div>', unsafe_allow_html=True)
    st.toggle("Keep open", key="chat_pinned")
    if st.session_state.chat_pinned:
        st.markdown('<span class="chat-pinned"></span>', unsafe_allow_html=True)
    with st.container(key="chat_body"):
        st.markdown("#### Ask about this completed report")
        st.caption(
            "The local chatbot can explain only the current validated report. It cannot rerun agents, "
            "change results, or make unsupported operational claims."
        )
        if not settings.local_ai_enabled:
            st.info(
                "Local chat is disabled. Complete the Docker Model Runner setup in the README, then "
                "set `LOCAL_AI_ENABLED=true` in `.env` and restart Streamlit."
            )
        else:
            local_client = DockerModelRunnerClient(
                base_url=settings.local_ai_base_url,
                model=settings.local_ai_model,
                timeout_seconds=settings.local_ai_timeout_seconds,
                max_output_tokens=settings.local_ai_max_output_tokens,
            )
            if st.button("Check local model connection"):
                try:
                    with st.spinner("Checking Docker Model Runner..."):
                        local_client.health_check()
                    st.success(f"Connected to local model `{settings.local_ai_model}`.")
                except (OpenAIError, RuntimeError) as exc:
                    st.error(f"Local model is unavailable: {exc}")

            for message in st.session_state.chat_transcript:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
                    for citation in message.get("citations", []):
                        st.caption(
                            f"Source: `{citation['source']}.{citation['field_path']}` — "
                            f"{citation['explanation']}"
                        )
                    for limitation in message.get("limitations", []):
                        st.warning(limitation)

            question = st.chat_input(
                "Ask a question about this report",
                max_chars=settings.local_ai_max_question_characters,
            )
            if question:
                history = [
                    ChatMessage(role=message["role"], content=message["content"])
                    for message in st.session_state.chat_transcript
                ]
                st.session_state.chat_transcript.append({"role": "user", "content": question})
                try:
                    service = ReportChatService(
                        local_client,
                        max_input_characters=settings.local_ai_max_input_characters,
                        max_history_messages=settings.local_ai_max_history_messages,
                        max_question_characters=settings.local_ai_max_question_characters,
                    )
                    with st.spinner("Asking the local report assistant..."):
                        answer = service.ask(result, question, history)
                    st.session_state.chat_transcript.append(
                        {
                            "role": "assistant",
                            "content": answer.answer,
                            "citations": [item.model_dump() for item in answer.citations],
                            "limitations": answer.limitations,
                        }
                    )
                    st.rerun()
                except (OpenAIError, RuntimeError, ValueError) as exc:
                    st.session_state.chat_transcript.append(
                        {
                            "role": "assistant",
                            "content": f"The local assistant could not answer safely: {exc}",
                        }
                    )
                    st.rerun()

with st.container(key="detail_technical", border=True):
    section_header("technical", "Technical details")
    technical_left, technical_right = st.columns([1.4, 1])
    with technical_left:
        st.markdown("#### Final report contract")
        st.caption(f"Schema version {report.schema_version}")
        st.json(report.model_dump())
        with st.expander("Source evidence package"):
            st.json(evidence.model_dump())
        with st.expander("AnalystReportV1"):
            st.json(result.analyst_report.model_dump())
        with st.expander("InterpreterReportV1"):
            st.json(result.interpreter_report.model_dump())
        if result.critic_review is not None:
            with st.expander("CriticReviewV1"):
                st.json(result.critic_review.model_dump())
    with technical_right:
        st.markdown("#### API usage")
        if result.usage:
            st.dataframe(
                pd.DataFrame(record.model_dump() for record in result.usage),
                hide_index=True,
                width="stretch",
            )
            st.metric("Total tokens", sum(record.total_tokens for record in result.usage))
            st.caption(
                f"About ${usage_cost_usd(result.usage, settings):.4f} at the configured prices."
            )
        else:
            st.info("Offline mode used no product API tokens.")

report_json = json.dumps(result.model_dump(), indent=2)
st.download_button(
    "Download complete JSON report",
    data=report_json,
    file_name="operations_ai_analysis_report.json",
    mime="application/json",
    width="stretch",
)
