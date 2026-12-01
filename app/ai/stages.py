from pydantic import BaseModel

from app.ai.client import AIClient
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


class InterpretationContext(BaseModel):
    evidence: EvidencePackage
    analyst: AIStageResult


class CritiqueContext(BaseModel):
    evidence: EvidencePackage
    analyst: AIStageResult
    interpreter: AIStageResult


COMMON_RULES = """
Use only the supplied JSON evidence. Never invent statistics, arrivals, staffing, capacity,
bottlenecks, causal explanations, or business context. State missing inputs plainly. Keep the
summary under 140 words. Warnings should be short and actionable. Set blocking true only when
the proposed interpretation is unsafe or materially unsupported.
""".strip()


def run_ai_stages(
    evidence: EvidencePackage, client: AIClient
) -> tuple[AIStageResult, AIStageResult, FinalReportV1]:
    analyst = client.generate(
        task="data_analyst",
        instructions=(
            "You are the data analyst stage. Describe data quality, exclusions, and what the "
            "computed statistics and distribution-fit diagnostics establish. A ranked fit is a "
            "candidate, not proof of the true distribution. Do not diagnose a bottleneck. "
            + COMMON_RULES
        ),
        evidence=evidence,
        response_type=AIStageResult,
    )
    analyst = analyst.model_copy(update={"stage": "Data analyst"})
    interpreter = client.generate(
        task="interpreter",
        instructions=(
            "You are the operations interpreter stage. Explain the computed evidence in plain "
            "language, describe the best supported candidate fit with its uncertainty, and "
            "identify what additional data is required for operational conclusions. "
            + COMMON_RULES
        ),
        evidence=InterpretationContext(evidence=evidence, analyst=analyst),
        response_type=AIStageResult,
    )
    interpreter = interpreter.model_copy(update={"stage": "Interpreter"})
    final_report = client.generate(
        task="output_grounding",
        instructions=(
            "You are the Output and Grounding Agent. Produce the FinalReportV1 contract. Check "
            "every claim against an exact supplied field and attach EvidenceReference objects. "
            "Recommendations must request supported next actions or missing inputs; do not invent "
            "operational prescriptions. Remove unsupported claims and record them in grounding. "
            "Use schema_version 1.0. Set run_status to blocked when grounding fails, otherwise use "
            "needs_more_information whenever required inputs remain. A candidate fit is not proof. "
            + COMMON_RULES
        ),
        evidence=CritiqueContext(evidence=evidence, analyst=analyst, interpreter=interpreter),
        response_type=FinalReportV1,
        critic=True,
    )
    return analyst, interpreter, final_report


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
) -> tuple[AIStageResult, AIStageResult, FinalReportV1]:
    """Return transparent local results while API prompts are under development."""

    analyst = AIStageResult(
        stage="Data analyst",
        summary=(
            f"Validated {evidence.row_count_valid} of {evidence.row_count_original} rows "
            f"from '{evidence.column}'."
        ),
        warnings=["AI analysis has not been enabled; this is a deterministic placeholder."],
    )
    fit_summary = (
        f" The leading candidate is {evidence.distribution_fits[0].label}, but the fit should "
        "remain qualified until diagnostics and alternatives are reviewed."
        if evidence.distribution_fits
        else " No reliable distribution ranking was produced for this sample."
    )
    interpreter = AIStageResult(
        stage="Interpreter",
        summary=(
            f"The mean observed duration is {evidence.statistics.mean:.2f} "
            f"{evidence.unit}.{fit_summary} no bottleneck conclusion can be made from service "
            "times alone."
        ),
        warnings=[f"Missing: {item}." for item in evidence.missing_information],
    )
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
