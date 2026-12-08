"""Presentation helpers for the report overview and floating conversation dock."""

from collections.abc import Callable
from html import escape

import streamlit as st

from app.core.models import PipelineResult


def select_section(section: str | None) -> None:
    st.session_state.active_section = section


def conversation_topic(transcript: list[dict]) -> str:
    questions = [item["content"] for item in transcript if item["role"] == "user"]
    if not questions:
        return "Ask about your report"
    topic = " ".join(questions[-1].split())
    return topic if len(topic) <= 72 else topic[:69].rstrip() + "..."


def render_section_preview(section: str, result: PipelineResult) -> None:
    """Render the main conclusions from the current report, without inference."""
    report = result.final_report
    if section == "executive":
        if not report.grounding.passed:
            st.write("Review required")
            for issue in report.grounding.blocking_issues[:2]:
                st.write(issue)
        else:
            st.markdown("**Key finding**")
            st.write(report.key_findings[0].statement if report.key_findings
                     else report.executive_summary)
            if report.recommendations:
                action = report.recommendations[0]
                st.markdown(f"**Next action · {action.priority.value} priority**")
                st.write(action.action)
        if report.missing_information:
            st.caption("Missing inputs: " + ", ".join(report.missing_information))
    elif section == "simulation":
        inputs = result.evidence.simulation_inputs
        if not inputs:
            st.write("No candidate distribution was fitted.")
        for spec in inputs:
            st.markdown(f"**{spec.label}** · Arena `{spec.arena}`")
            st.caption(spec.caution)
        if report.missing_information:
            st.caption("Not ready yet: " + ", ".join(report.missing_information))
    elif section == "agents":
        for stage in (result.analyst, result.interpreter, result.critic):
            st.markdown(f"**{stage.stage}** · {'Review required' if stage.blocking else 'Completed'}")
            st.caption(stage.summary)
    elif section == "technical":
        st.markdown("**Grounding check**")
        st.write("Passed" if report.grounding.passed else "Review required")
        st.markdown("**Run status**")
        st.write(report.run_status.value.replace("_", " ").capitalize())
        for record in result.usage[:3]:
            st.caption(f"{record.task}: {record.model} · {record.total_tokens:,} tokens")
        if not result.usage:
            st.caption("Offline analysis · no product API tokens used")


def preview_card(
    section: str, title: str, metric: str, preview: str, detail: str, result: PipelineResult,
    chart: Callable[[], None] | None = None,
) -> None:
    with st.container(key=f"preview_{section}", border=True):
        st.markdown(
            f'<div class="preview-copy"><div class="eyebrow">{escape(title)}</div>'
            f'<div class="preview-metric">{escape(metric)}</div>'
            f'<p>{escape(preview)}</p>'
            f'<div class="preview-more">{escape(detail)}</div>'
            '<div class="preview-action">Explore details ↗</div></div>',
            unsafe_allow_html=True,
        )
        with st.container(key=f"peek_{section}"):
            if chart:
                chart()
            else:
                render_section_preview(section, result)
        st.caption("Hover for 1 second to preview · Click to explore")
        st.button(
            f"Open {title}", key=f"open_{section}", width="stretch",
            on_click=select_section, args=(section,),
        )


def show_section_styles(selected: str | None) -> None:
    """Preview the same detail DOM over the viewport; click enables interaction."""
    keys = ["executive", "distribution", "simulation", "quality", "agents", "technical"]
    rules = ['[class*="st-key-detail_"] {display:none;}']
    if selected in keys:
        rules.append(
            f".st-key-detail_{selected} {{display:block; background:#101519;"
            "pointer-events:auto; overflow-y:auto;}"
        )
        st.markdown("<style>" + "\n".join(rules) + "</style>", unsafe_allow_html=True)
        return
    root = '[data-testid="stMain"]'
    for trigger in [':has([class*="st-key-preview_"] button:focus-visible)',
                    ':has([class*="st-key-preview_"]:hover)']:
        rules.append(f'{root}{trigger} [class*="st-key-detail_"] {{display:none !important;}}')
    for key in keys:
        rules.append(
            f'{root}:has(.st-key-preview_{key} button:focus-visible) .st-key-detail_{key}'
            '{display:block !important;}'
        )
    # Pointer selection wins over a previously focused keyboard control.
    for key in keys:
        rules.append(
            f'{root}:has([class*="st-key-preview_"]:hover) .st-key-detail_{key}'
            '{display:none !important;}'
        )
    for key in keys:
        rules.append(
            f'{root}:has(.st-key-preview_{key}:hover) .st-key-detail_{key}'
            '{display:block !important; animation:category-hover-reveal 0s 1s both;}'
        )
    st.markdown("<style>" + "\n".join(rules) + "</style>", unsafe_allow_html=True)


def section_header(section: str, title: str) -> None:
    """Keep the category title and explicit close control inside the overlay."""
    with st.container(key=f"section_header_{section}"):
        heading, action = st.columns([4, 1])
        heading.subheader(title)
        if st.session_state.active_section == section:
            action.button("Close category", key=f"close_{section}",
                          on_click=select_section, args=(None,))
        else:
            action.caption("Preview · Click the card to explore")


def load_workspace_styles() -> None:
    from pathlib import Path

    st.markdown(
        "<style>" + Path(__file__).with_name("workspace.css").read_text(encoding="utf-8")
        + "</style>", unsafe_allow_html=True,
    )
