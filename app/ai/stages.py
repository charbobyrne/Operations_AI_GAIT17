from pydantic import BaseModel

from app.ai.client import AIClient
from app.core.lineage import validate_stage_lineage
from app.core.models import AIStageResult, EvidencePackage
from app.core.report_models import (
    CandidateFitConclusion,
    DataQualityConclusion,
    EvidenceReference,
    FinalReportV1,
    GraphCaption,
    GroundingDecision,
    RecommendationPriority,
    ReportRecommendation,
    RunStatus,
    SupportedFinding,
)
from app.core.stage_models import (
    AnalysisStatus,
    AnalystDistributionAssessment,
    AnalystObservation,
    AnalystReportV1,
    InterpretationStatus,
    InterpreterConclusion,
    InterpreterNextAction,
    InterpreterReportV1,
)


class InterpretationContext(BaseModel):
    evidence: EvidencePackage
    analyst: AnalystReportV1


class CritiqueContext(BaseModel):
    evidence: EvidencePackage
    analyst: AnalystReportV1
    interpreter: InterpreterReportV1


COMMON_RULES = """
Use only the supplied JSON evidence. Never invent statistics, arrivals, staffing, capacity,
bottlenecks, causal explanations, or business context. State missing inputs plainly. Keep the
summary under 140 words. Warnings should be short and actionable. Set blocking true only when
the proposed interpretation is unsafe or materially unsupported. Keep the report compact so it
fits the output limit: at most four items in any list, one short sentence per statement, at most
two evidence references per item, and a few words in each "supports" field.
Never calculate new numbers such as percentages or ratios; quote only values present in the
evidence, such as excluded_percent. Call the top-ranked distribution the leading tested candidate.
A KS p-value from parameters fitted to the same sample cannot confirm a fit, so never describe a
fit as strong, confirmed, or proven, and never set evidence_strength above
evidence.leading_fit_support.
operational_inputs are supplied by the user, not measured; say so when you use them. Quote
offered_utilization as given and do not derive waiting times or queue lengths from it.
""".strip()


ANALYST_INSTRUCTIONS = (
    "You are the Data Analyst Agent. Produce AnalystReportV1. Every observation must "
    "reference exact deterministic evidence fields and state whether it is safe for the "
    "Interpreter to use. Assess data quality and candidate-fit diagnostics, but do not "
    "diagnose bottlenecks or make operational recommendations. Use schema_version 1.0. "
    + COMMON_RULES
)

INTERPRETER_INSTRUCTIONS = (
    "You are the Interpreter and Simulation Input Agent. Produce InterpreterReportV1. "
    "Every conclusion must cite one or more analyst observation IDs marked safe for "
    "interpretation. Identify required operational inputs and unsupported questions. "
    "Recommendations may collect missing inputs or prepare a supported next step, but "
    "must not invent capacity, staffing, causality, or bottlenecks. Use schema_version 1.0. "
    "Set interpretation_status to needs_more_information whenever "
    "required_operational_inputs is not empty; use ready only when it is empty. "
    + COMMON_RULES
)

OUTPUT_INSTRUCTIONS = (
    "You are the Output and Grounding Agent. Produce the FinalReportV1 contract. Check "
    "every claim against an exact supplied field and attach EvidenceReference objects. "
    "Recommendations must request supported next actions or missing inputs; do not invent "
    "operational prescriptions. Remove unsupported claims and record them in grounding. "
    "Use schema_version 1.0. Set run_status to blocked when grounding fails, otherwise use "
    "needs_more_information whenever required inputs remain. Use ready_for_simulation_input "
    "only when missing_information is empty. If grounding.passed is false, run_status must be "
    "blocked, and a blocked report must have grounding.passed false. A candidate fit is not proof. "
    "Graph captions must describe what each graph shows: data_quality compares valid and "
    "excluded rows; distribution_density overlays candidate densities on the histogram; "
    "cumulative_fit compares the empirical and candidate cumulative curves; box_plot shows "
    "spread and outliers. Use the same wording for the same statistic throughout the report. "
    + COMMON_RULES
)


MAX_WARNINGS = 20


def _add_warning(data: dict, text: str) -> None:
    warnings = data.setdefault("warnings", [])
    if isinstance(warnings, list) and len(warnings) < MAX_WARNINGS:
        warnings.append(text)


def make_interpreter_status_consistent(data: dict) -> dict:
    """Downgrade a 'ready' Interpreter status that lists required inputs, and record it.

    Only ever makes the status more cautious; the change is visible in the report warnings.
    """

    if data.get("interpretation_status") == "ready" and data.get("required_operational_inputs"):
        data["interpretation_status"] = "needs_more_information"
        _add_warning(
            data,
            "Status corrected from ready to needs_more_information because required "
            "operational inputs are listed.",
        )
    return data


def make_final_status_consistent(data: dict) -> dict:
    """Make the final status agree with grounding and missing inputs, always toward caution."""

    grounding = data.get("grounding")
    if isinstance(grounding, dict):
        failed = grounding.get("passed") is False
        blocked = data.get("run_status") == "blocked"
        if failed != blocked:
            data["run_status"] = "blocked"
            grounding["passed"] = False
            issues = grounding.setdefault("blocking_issues", [])
            if isinstance(issues, list) and len(issues) < MAX_WARNINGS:
                issues.append("Run status and grounding decision disagreed; the report was blocked.")
    if data.get("run_status") == "ready_for_simulation_input" and data.get("missing_information"):
        data["run_status"] = "needs_more_information"
        _add_warning(
            data,
            "Status corrected from ready_for_simulation_input to needs_more_information "
            "because missing information is listed.",
        )
    return data


def run_ai_stages(
    evidence: EvidencePackage, client: AIClient
) -> tuple[AnalystReportV1, InterpreterReportV1, FinalReportV1]:
    analyst = client.generate(
        task="data_analyst",
        instructions=ANALYST_INSTRUCTIONS,
        evidence=evidence,
        response_type=AnalystReportV1,
    )
    interpreter = client.generate(
        task="interpreter",
        instructions=INTERPRETER_INSTRUCTIONS,
        evidence=InterpretationContext(evidence=evidence, analyst=analyst),
        response_type=InterpreterReportV1,
        prepare=make_interpreter_status_consistent,
    )
    validate_stage_lineage(analyst, interpreter)
    final_report = client.generate(
        task="output_grounding",
        instructions=OUTPUT_INSTRUCTIONS,
        evidence=CritiqueContext(evidence=evidence, analyst=analyst, interpreter=interpreter),
        response_type=FinalReportV1,
        critic=True,
        prepare=make_final_status_consistent,
    )
    return analyst, interpreter, final_report


def build_legacy_stage_views(
    analyst: AnalystReportV1,
    interpreter: InterpreterReportV1,
) -> tuple[AIStageResult, AIStageResult]:
    """Compatibility views for consumers migrating to versioned upstream contracts."""

    analyst_view = AIStageResult(
        stage="Data analyst",
        summary=analyst.data_quality_summary,
        warnings=analyst.warnings + analyst.limitations,
        blocking=analyst.analysis_status == AnalysisStatus.BLOCKED,
    )
    interpreter_view = AIStageResult(
        stage="Interpreter",
        summary=interpreter.summary,
        warnings=interpreter.warnings,
        blocking=interpreter.interpretation_status == InterpretationStatus.BLOCKED,
    )
    return analyst_view, interpreter_view


def build_legacy_critic(final_report: FinalReportV1) -> AIStageResult:
    """Compatibility view for consumers migrating from the former critic result."""

    return AIStageResult(
        stage="Output and grounding",
        summary=final_report.grounding.summary,
        warnings=final_report.warnings + final_report.grounding.blocking_issues,
        blocking=not final_report.grounding.passed,
    )


def run_placeholder_stages(
    evidence: EvidencePackage,
) -> tuple[AnalystReportV1, InterpreterReportV1, FinalReportV1]:
    """Return transparent local results while API prompts are under development."""

    statistics_ref = EvidenceReference(
        source="evidence",
        field_path="statistics",
        supports="The descriptive statistics are calculated from validated durations.",
    )
    row_quality_ref = EvidenceReference(
        source="evidence",
        field_path="row_count_valid",
        supports="The valid-row count supports the data-quality conclusion.",
    )
    missing_ref = EvidenceReference(
        source="evidence",
        field_path="missing_information",
        supports="These inputs are required before simulation or capacity conclusions.",
    )
    fit = evidence.distribution_fits[0] if evidence.distribution_fits else None
    fit_ref = EvidenceReference(
        source="evidence",
        field_path="distribution_fits[0]",
        supports="The leading candidate is ranked by deterministic fit diagnostics.",
    )
    missing = list(evidence.missing_information)
    if missing:
        inputs_ref = missing_ref
        inputs_observation = AnalystObservation(
            observation_id="operational_inputs_missing",
            category="limitation",
            statement="Service durations alone do not establish capacity or bottlenecks.",
            qualification="Arrival rate and resource count are required.",
            evidence=[missing_ref],
        )
        inputs_summary = "No bottleneck conclusion can be made from service times alone."
        conclusion_id = "capacity_not_determined"
        conclusion_statement = "Capacity and bottlenecks cannot be determined from service times alone."
        action_id = "collect_operational_inputs"
        action_text = "Collect the missing arrival-rate and resource-count inputs."
        action_rationale = "They are required before simulation or capacity conclusions are supported."
    else:
        inputs_ref = EvidenceReference(
            source="evidence",
            field_path="offered_utilization",
            supports="Computed from user-supplied arrival rate and resources.",
        )
        utilization = evidence.offered_utilization or 0.0
        inputs_observation = AnalystObservation(
            observation_id="offered_utilization",
            category="descriptive",
            statement=f"Offered utilization is {utilization:.1%} with the supplied inputs.",
            qualification="Arrival rate and resource count are user-supplied, not measured.",
            evidence=[inputs_ref],
        )
        inputs_summary = (
            "With the supplied inputs, demand meets or exceeds capacity, so the queue would grow."
            if utilization >= 1
            else "The supplied arrival rate and resources are below full utilization."
        )
        conclusion_id = "utilization_from_supplied_inputs"
        conclusion_statement = f"Offered utilization is {utilization:.1%} under the user-supplied inputs."
        action_id = "confirm_simulation_inputs"
        action_text = "Confirm the supplied arrival rate and resource count before simulation."
        action_rationale = "They are user-supplied and drive every capacity result."

    analyst = AnalystReportV1(
        analysis_status=AnalysisStatus.READY,
        data_quality_summary=(
            f"Validated {evidence.row_count_valid} of {evidence.row_count_original} rows "
            f"from '{evidence.column}'."
        ),
        supported_observations=[
            AnalystObservation(
                observation_id="duration_summary",
                category="descriptive",
                statement=(
                    f"The observed mean duration is {evidence.statistics.mean:.2f} "
                    f"{evidence.unit}."
                ),
                evidence=[statistics_ref],
            ),
            inputs_observation,
        ],
        distribution_assessment=AnalystDistributionAssessment(
            selected_candidate=fit.label if fit else None,
            evidence_strength=evidence.leading_fit_support,
            qualification=(
                "This is the leading tested candidate, not proof of the process distribution."
                if fit
                else "No reliable distribution ranking was produced for this sample."
            ),
            evidence=[fit_ref] if fit else [],
        ),
        limitations=[
            "Operational conclusions require arrival and resource information."
            if missing
            else "Arrival rate and resource count are user-supplied, not measured."
        ],
        missing_fields=evidence.missing_information,
        warnings=["Offline mode used deterministic analyst composition."],
    )
    fit_summary = (
        f" The leading candidate is {fit.label}, but the fit remains qualified."
        if fit
        else " No reliable distribution ranking was produced for this sample."
    )
    interpreter = InterpreterReportV1(
        interpretation_status=(
            InterpretationStatus.NEEDS_MORE_INFORMATION if missing else InterpretationStatus.READY
        ),
        summary=(
            f"The mean observed duration is {evidence.statistics.mean:.2f} "
            f"{evidence.unit}.{fit_summary} {inputs_summary}"
        ),
        conclusions=[
            InterpreterConclusion(
                conclusion_id=conclusion_id,
                statement=conclusion_statement,
                source_observation_ids=[inputs_observation.observation_id],
                required_inputs=missing,
                evidence=[inputs_ref],
            )
        ],
        required_operational_inputs=missing,
        unsupported_questions=[
            "Where is the bottleneck?",
            "How many resources are required?",
        ],
        recommended_next_actions=[
            InterpreterNextAction(
                action_id=action_id,
                priority=RecommendationPriority.HIGH,
                action=action_text,
                rationale=action_rationale,
                source_conclusion_ids=[conclusion_id],
            )
        ],
        warnings=["Offline mode used deterministic interpreter composition."],
    )
    validate_stage_lineage(analyst, interpreter)
    final_report = FinalReportV1(
        run_status=(
            RunStatus.NEEDS_MORE_INFORMATION if missing else RunStatus.READY_FOR_SIMULATION_INPUT
        ),
        executive_summary=interpreter.summary,
        data_quality=DataQualityConclusion(
            usable_for_descriptive_analysis=evidence.row_count_valid > 0,
            summary=(
                f"{evidence.row_count_valid} of {evidence.row_count_original} rows were valid "
                "for descriptive analysis."
            ),
            evidence=[row_quality_ref],
        ),
        key_findings=[
            SupportedFinding(
                finding_id="duration_summary",
                statement=(
                    f"The observed mean duration is {evidence.statistics.mean:.2f} "
                    f"{evidence.unit}."
                ),
                evidence=[statistics_ref],
            )
        ],
        candidate_fit=CandidateFitConclusion(
            selected_candidate=fit.label if fit else None,
            evidence_strength=evidence.leading_fit_support,
            qualification=(
                "This is the leading tested candidate, not proof of the process distribution."
                if fit
                else "No reliable distribution ranking was produced for this sample."
            ),
            evidence=[fit_ref] if fit else [],
        ),
        missing_information=evidence.missing_information,
        warnings=["Offline mode used deterministic report composition; no model critique ran."],
        recommendations=[
            ReportRecommendation(
                recommendation_id=action_id,
                priority=RecommendationPriority.HIGH,
                action=action_text,
                rationale=action_rationale,
                evidence=[inputs_ref],
            )
        ],
        graph_captions=[
            GraphCaption(
                graph_id="distribution_density",
                caption="Observed durations are compared with deterministic candidate density curves.",
                evidence=[fit_ref] if fit else [statistics_ref],
            ),
            GraphCaption(
                graph_id="data_quality",
                caption="Valid and excluded rows show how much input data supports the analysis.",
                evidence=[row_quality_ref],
            ),
        ],
        grounding=GroundingDecision(
            passed=True,
            summary="The displayed statements are supported by the computed evidence.",
        ),
    )
    return analyst, interpreter, final_report
