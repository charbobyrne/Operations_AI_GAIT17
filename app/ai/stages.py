"""The three bounded AI stages, as described in the project proposal.

- AI 1, Data Analyst (step 1 of an OpenAI run, before analysis): reads column names and a few sample rows and
  suggests column meanings, quality flags, and questions for the user.
- AI 2, Interpreter: explains the computed evidence in plain language, with assumptions labeled.
- AI 3, Critic: lists corrections, cautions, and unsupported claims to remove before display.

Each stage writes a small contract from `app.core.ai_contracts`. Code builds the reports.
"""

from pydantic import BaseModel

from app.ai.client import AIClient
from app.ai.output_budget import describe_limits
from app.core.ai_contracts import (
    ColumnContext,
    ColumnReviewV1,
    CriticReviewV1,
    InterpreterDraftV1,
)
from app.core.models import AIStageResult, EvidencePackage
from app.core.report_models import FinalReportV1
from app.core.stage_models import (
    AnalysisStatus,
    AnalystReportV1,
    InterpretationStatus,
    InterpreterReportV1,
)

COMMON_RULES = """
Use only the supplied JSON. Never invent statistics, arrivals, staffing, capacity, bottlenecks,
causes, or business context. Never calculate new numbers; quote only values present in the input.
Call the top-ranked distribution the leading tested candidate; never describe a fit as strong,
confirmed, or proven, and never say the data fit, follow, or are described by a distribution or
that one fits best: say it ranks first among the tested candidates. operational_inputs are not measured: describe each by its recorded
arrival_rate_source and resource_count_source (entered by the user, an example value, or derived
from the file's columns), never as user-supplied unless the source is entered. Quote
offered_utilization as given; do not derive waiting times or queue lengths. If
missing_information asks to confirm the duration unit, treat utilization as unreliable and do not
describe it as a capacity problem. Quote counts as given; never subtract or add them.
Be brief: every length and item limit in the schema is a hard maximum.
""".strip()

COLUMN_REVIEW_INSTRUCTIONS = (
    "You are AI 1, the Data Analyst. From the column profiles and sample rows, suggest which "
    "column holds process durations and its unit, and, if present, a column of arrival or start "
    "timestamps and a column identifying the resource (agent, machine, station) that did the "
    "work. Use null when no column fits; never guess a unit you cannot support, use unknown. "
    "Give short meanings for the most relevant columns, flag data-quality concerns visible in "
    "the profiles, and ask the user at most two questions they must confirm. "
    + COMMON_RULES
    + " "
    + describe_limits(ColumnReviewV1)
)

INTERPRETER_INSTRUCTIONS = (
    "You are AI 2, the Interpreter. Write InterpreterDraftV1: a plain-language explanation of "
    "the computed evidence for an operations manager, and what it supports as a simulation "
    "input. summary: at most three sentences. Each conclusion must cite one or two "
    "observation_id values from analyst.supported_observations. Each next action must cite "
    "conclusion_id values. List any assumption you rely on. If evidence.missing_information is "
    "not empty, say what is still needed and do not present the data as ready for simulation. "
    "The simulation_input observation holds code-built expressions for simulation tools: you "
    "may name it as the possible simulation input and quote its expression exactly, never with "
    "changed numbers, and only as ready when missing_information is empty. Its caution is a "
    "code-written warning: repeat it if relevant, but never call the risk acceptable, "
    "negligible or not a concern; only the engineer can accept it. "
    + COMMON_RULES
    + " "
    + describe_limits(InterpreterDraftV1)
)

CRITIC_INSTRUCTIONS = (
    "You are AI 3, the Critic. Check the interpreter report against the evidence; do not "
    "rewrite it. For each claim that is unsupported, uses a number not in the evidence, "
    "overstates the distribution fit, or claims bottlenecks or capacity without the required "
    "inputs, add an issue whose target_id is the conclusion_id, the action_id, or 'summary'. "
    "Use fix 'remove' for unsupported claims and 'caution' for supported claims that need a "
    "caveat. verdict: pass when there are no issues, revise when there are, and block only "
    "when the whole explanation is unsafe. Add a caution only for a caveat the report does "
    "not already carry: the report always states that the leading fit is a tested candidate, "
    "not confirmation, that the arrival rate and resources are not measured and where they "
    "came from, and, when offered utilization is at or above 100%, that demand exceeds the "
    "supplied resources. Never use a caution to praise the report; leave cautions empty when "
    "nothing is missing. Each caution is one short sentence. "
    + COMMON_RULES
    + " "
    + describe_limits(CriticReviewV1)
)


class InterpretationContext(BaseModel):
    evidence: EvidencePackage
    analyst: AnalystReportV1


class CritiqueContext(BaseModel):
    evidence: EvidencePackage
    interpreter: InterpreterReportV1


def run_column_review(context: ColumnContext, client: AIClient) -> ColumnReviewV1:
    return client.generate(
        task="data_analyst",
        instructions=COLUMN_REVIEW_INSTRUCTIONS,
        evidence=context,
        response_type=ColumnReviewV1,
    )


def run_interpreter(
    evidence: EvidencePackage, analyst: AnalystReportV1, client: AIClient
) -> InterpreterDraftV1:
    return client.generate(
        task="interpreter",
        instructions=INTERPRETER_INSTRUCTIONS,
        evidence=InterpretationContext(evidence=evidence, analyst=analyst),
        response_type=InterpreterDraftV1,
    )


def run_critic(
    evidence: EvidencePackage, interpreter: InterpreterReportV1, client: AIClient
) -> CriticReviewV1:
    return client.generate(
        task="critic",
        instructions=CRITIC_INSTRUCTIONS,
        evidence=CritiqueContext(evidence=evidence, interpreter=interpreter),
        response_type=CriticReviewV1,
        critic=True,
    )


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
        stage="Critic and grounding",
        summary=final_report.grounding.summary,
        warnings=final_report.warnings + final_report.grounding.blocking_issues,
        blocking=not final_report.grounding.passed,
    )
