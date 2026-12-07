from pydantic import BaseModel

from app.ai.client import AIClient
from app.core.lineage import validate_stage_lineage
from app.core.models import AIStageResult, EvidencePackage
from app.core.report_models import (
    CandidateFitConclusion,
    DataQualityConclusion,
    EvidenceReference,
    EvidenceStrength,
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
    + COMMON_RULES
)

OUTPUT_INSTRUCTIONS = (
    "You are the Output and Grounding Agent. Produce the FinalReportV1 contract. Check "
    "every claim against an exact supplied field and attach EvidenceReference objects. "
    "Recommendations must request supported next actions or missing inputs; do not invent "
    "operational prescriptions. Remove unsupported claims and record them in grounding. "
    "Use schema_version 1.0. Set run_status to blocked when grounding fails, otherwise use "
    "needs_more_information whenever required inputs remain. A candidate fit is not proof. "
    + COMMON_RULES
)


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
    )
    validate_stage_lineage(analyst, interpreter)
    final_report = client.generate(
        task="output_grounding",
        instructions=OUTPUT_INSTRUCTIONS,
        evidence=CritiqueContext(evidence=evidence, analyst=analyst, interpreter=interpreter),
        response_type=FinalReportV1,
        critic=True,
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
            AnalystObservation(
                observation_id="operational_inputs_missing",
                category="limitation",
                statement="Service durations alone do not establish capacity or bottlenecks.",
                qualification="Arrival rate and resource count are required.",
                evidence=[missing_ref],
            ),
        ],
        distribution_assessment=AnalystDistributionAssessment(
            selected_candidate=fit.label if fit else None,
            evidence_strength=EvidenceStrength.MODERATE if fit else EvidenceStrength.NOT_ASSESSED,
            qualification=(
                "This is the leading tested candidate, not proof of the process distribution."
                if fit
                else "No reliable distribution ranking was produced for this sample."
            ),
            evidence=[fit_ref] if fit else [],
        ),
        limitations=["Operational conclusions require arrival and resource information."],
        missing_fields=evidence.missing_information,
        warnings=["Offline mode used deterministic analyst composition."],
    )
    fit_summary = (
        f" The leading candidate is {fit.label}, but the fit remains qualified."
        if fit
        else " No reliable distribution ranking was produced for this sample."
    )
    interpreter = InterpreterReportV1(
        interpretation_status=InterpretationStatus.NEEDS_MORE_INFORMATION,
        summary=(
            f"The mean observed duration is {evidence.statistics.mean:.2f} "
            f"{evidence.unit}.{fit_summary} no bottleneck conclusion can be made from service "
            "times alone."
        ),
        conclusions=[
            InterpreterConclusion(
                conclusion_id="capacity_not_determined",
                statement="Capacity and bottlenecks cannot be determined from service times alone.",
                source_observation_ids=["operational_inputs_missing"],
                required_inputs=evidence.missing_information,
                evidence=[missing_ref],
            )
        ],
        required_operational_inputs=evidence.missing_information,
        unsupported_questions=[
            "Where is the bottleneck?",
            "How many resources are required?",
        ],
        recommended_next_actions=[
            InterpreterNextAction(
                action_id="collect_operational_inputs",
                priority=RecommendationPriority.HIGH,
                action="Collect arrival-rate and resource-count inputs.",
                rationale="These inputs are required before capacity conclusions are supported.",
                source_conclusion_ids=["capacity_not_determined"],
            )
        ],
        warnings=["Offline mode used deterministic interpreter composition."],
    )
    validate_stage_lineage(analyst, interpreter)
    final_report = FinalReportV1(
        run_status=RunStatus.NEEDS_MORE_INFORMATION,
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
            evidence_strength=EvidenceStrength.MODERATE if fit else EvidenceStrength.NOT_ASSESSED,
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
                recommendation_id="collect_operational_inputs",
                priority=RecommendationPriority.HIGH,
                action="Collect the missing arrival-rate and resource-count inputs.",
                rationale="They are required before simulation or capacity conclusions are supported.",
                evidence=[missing_ref],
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
