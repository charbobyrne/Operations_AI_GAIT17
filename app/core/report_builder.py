"""Code-built reports.

Everything that can be decided from computed evidence is decided here:
- the Analyst observations;
- the run status;
- data quality and the candidate-fit conclusion;
- missing inputs and graph captions.

Models only write the small drafts defined in `app.core.ai_contracts`. This module turns a draft
into the versioned reports, removes content that cites unknown items, and applies the Critic's
corrections. No model is called here, and Offline mode uses the same functions with a
computed draft.
"""

import re

from app.analysis.operations import (
    IMPLAUSIBLE_UTILIZATION,
    UNIT_DOUBT_FACT,
    format_percent,
    peak_window,
)
from app.analysis.statistics import format_number
from app.core.ai_contracts import (
    CriticReviewV1,
    DraftAction,
    DraftConclusion,
    InterpreterDraftV1,
)
from app.core.lineage import validate_stage_lineage
from app.core.models import EvidencePackage, OperationalInputs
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

MAX_ITEMS = 20
UNSUPPORTED_QUESTIONS = [
    "Where is the bottleneck?",
    "How many resources are required?",
]


INPUTS_CAVEAT = (
    "Offered utilization uses the user-supplied arrival rate and resource count; neither is "
    "measured from the duration data."
)
EXAMPLE_INPUTS_CAVEAT = (
    "Offered utilization uses example values for the arrival rate and resource count (Quick "
    "fill), not figures for this process."
)
DERIVED_INPUTS_CAVEAT = (
    "Offered utilization uses an arrival rate and resource count derived from the file's "
    "timestamp and resource columns; neither is directly measured, so neither shows the true "
    "service capacity."
)
# Used when the two values come from different places.
RATE_ORIGIN = {
    "entered": "entered by the user",
    "example": "taken from a Quick fill example",
    "derived": "estimated from the file's timestamps",
}
RESOURCE_ORIGIN = {
    "entered": "entered by the user",
    "example": "taken from a Quick fill example",
    "derived": "counted from distinct IDs in the file",
}
OVERLOAD_CAVEAT = (
    "Demand exceeds the supplied resources: offered utilization is at or above 100%, so arrivals "
    "outpace service and a simulated queue would keep growing. Check the inputs, or simulate "
    "this as an overloaded system."
)


def inputs_caveat(inputs: OperationalInputs) -> str:
    """Where the arrival rate and resource count came from, in one sentence."""

    rate, resources = inputs.arrival_rate_source, inputs.resource_count_source
    if rate == resources:
        return {
            "entered": INPUTS_CAVEAT,
            "example": EXAMPLE_INPUTS_CAVEAT,
            "derived": DERIVED_INPUTS_CAVEAT,
        }[rate]
    return (
        f"Offered utilization uses an arrival rate {RATE_ORIGIN[rate]} and a resource count "
        f"{RESOURCE_ORIGIN[resources]}; neither is measured from the duration data."
    )


def peak_caveat(evidence: EvidencePackage) -> str:
    """The rush-hour warning: an average arrival rate hides the busiest hour."""

    inputs = evidence.operational_inputs
    peak = evidence.peak_offered_utilization
    load = "demand exceeds the resources at that hour" if peak >= 1 else "the load is well above average then"
    return (
        f"Arrivals are not steady: in the busiest hour, {peak_window(inputs.peak_hour)}, they "
        f"average {inputs.peak_arrival_rate_per_hour:g} per hour, and offered utilization is "
        f"{format_percent(peak)}, so {load}. The average rate hides this; simulate arrivals by "
        "hour of day rather than one constant rate."
    )


BELOW_MINIMUM_MARKER = "below the shortest observed duration"


def simulation_caveats(evidence: EvidencePackage) -> list[str]:
    """The leading simulation input's below-minimum warning, which must reach the report too."""

    if not evidence.simulation_inputs:
        return []
    spec = evidence.simulation_inputs[0]
    sentence = next(
        (s for s in re.split(r"(?<=\.)\s+", spec.caution) if BELOW_MINIMUM_MARKER in s), None
    )
    return [f"The {spec.label} simulation input {sentence[0].lower()}{sentence[1:]}"] if sentence else []


def standing_caveats(evidence: EvidencePackage, with_notes: bool = True) -> list[str]:
    """Code-written caveats the report always shows for the supplied inputs.

    With `with_notes`, the caveats behind derived values follow, such as an arrival rate that
    averages over quiet hours.
    """

    utilization = evidence.offered_utilization
    if utilization is None:
        return []
    caveats = [inputs_caveat(evidence.operational_inputs)]
    if 1 <= utilization <= IMPLAUSIBLE_UTILIZATION:
        caveats.append(OVERLOAD_CAVEAT)
    if evidence.peak_offered_utilization is not None:
        caveats.append(peak_caveat(evidence))
    if with_notes:
        caveats += evidence.operational_inputs.notes
    return caveats


CRITIC_CAUTION_PREFIXES = ("Critic caution: ", "Critic caution on ")
# A Critic caution is dropped when most of its content words already appear in a caveat the
# report states in code, or across all of them together (a caution often merges two caveats).
# Words are compared by their first six letters.
REPEAT_SHARE = 0.6
MIN_REPEAT_WORDS = 3
STEM_LENGTH = 6
COMMON_WORDS = frozenset(
    {"also", "been", "data", "does", "from", "have", "into", "only", "than", "that", "their"}
    | {"them", "these", "they", "this", "those", "true", "very", "were", "which", "with"}
)


def _content_words(text: str) -> set[str]:
    words = set()
    for word in re.findall(r"[a-z]+", text.lower()):
        if len(word) < 4 or word in COMMON_WORDS:
            continue
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]  # "units" and "unit" are the same word
        words.add(word[:STEM_LENGTH])
    return words


# A general Critic caution is also a repeat when each of its sentences is about a topic the
# report already covers: the Critic rephrases freely, so shared words alone miss these. A topic
# counts as covered when a shown caveat names its subject and its qualifier. Cautions aimed at a
# specific claim ("Critic caution on 'c3'") point at that claim, so only shared words drop them.
REPEAT_TOPICS = {
    "input source": (
        r"\b(?:arrival rate|resources?|resource count|inputs?|utili[sz]ation)\b",
        (r"\b(?:example|placeholder|quick fill|derived|estimated|not (?:directly )?measured|"
        r"user[- ]supplied|entered by the user|supplied by the user)\b"),
    ),
    "fit confirmation": (
        r"\b(?:distribution|candidate|fit)\b",
        r"\b(?:not (?:proof|proven|confirm\w*|definitive)|unconfirmed|tested candidate)\b",
    ),
    "overload": (
        r"\b(?:demand|utili[sz]ation|arrivals|queue)\b",
        r"\b(?:exceed\w*|outpace\w*|overload\w*|(?:at or )?above 100%|over 100%)",
    ),
    "duration unit": (
        r"\bunits?\b",
        r"\b(?:confirm\w*|unconfirmed|uncertain\w*|implausibl\w*)\b",
    ),
    "arrival peak": (
        r"\b(?:peak\w*|busiest|rush\w*|lunch\w*)\b",
        r"\b(?:arriv\w*|utili[sz]ation|demand|overload\w*|hours?)\b",
    ),
    "minimum time": (
        r"\b(?:minimum|shortest|lower bound|below|floor)\b",
        r"\b(?:generat\w*|simulat\w*|values?|durations?|impossible|times?)\b",
    ),
    "sample size": (
        r"\b(?:sample|valid durations|observations|rows)\b",
        r"\b(?:small|few|limited|at least \d+|only \d+|more needed)\b",
    ),
}


def _topics(text: str) -> set[str]:
    return {
        name
        for name, (subject, qualifier) in REPEAT_TOPICS.items()
        if re.search(subject, text, re.IGNORECASE) and re.search(qualifier, text, re.IGNORECASE)
    }


def _shares_words(text: str, caveats: list[str]) -> bool:
    words = _content_words(text)
    if len(words) < MIN_REPEAT_WORDS:
        return False
    caveat_words = [_content_words(caveat) for caveat in caveats]
    return any(
        len(words & shown) >= REPEAT_SHARE * len(words)
        for shown in [*caveat_words, set().union(*caveat_words)]
    )


def repeats_caveat(caution: str, caveats: list[str]) -> bool:
    """True when the caution restates caveats the report already shows."""

    if not caveats:
        return False
    text = caution.split(": ", 1)[-1]
    if _shares_words(text, caveats):
        return True
    if not caution.startswith(CRITIC_CAUTION_PREFIXES[0]):
        return False
    covered = set().union(*(_topics(caveat) for caveat in caveats))
    sentences = [s for s in re.split(r"[.;]\s+|[.;]$", text) if _content_words(s)]
    return bool(sentences) and all(
        _topics(sentence) & covered or _shares_words(sentence, caveats) for sentence in sentences
    )


def _ref(source: str, field_path: str, supports: str) -> EvidenceReference:
    return EvidenceReference(source=source, field_path=field_path, supports=supports)


def _fit_qualification(evidence: EvidencePackage) -> str:
    if not evidence.distribution_fits:
        return "No reliable distribution ranking was produced for this sample."
    return (
        f"{evidence.distribution_fits[0].label} is the leading tested candidate "
        f"({evidence.leading_fit_support.value} support), not proof of the process distribution. "
        f"{evidence.leading_fit_support_reason}"
    )[:500]


def build_analyst_report(evidence: EvidencePackage) -> AnalystReportV1:
    """Observations the Interpreter may cite, all stated from computed evidence."""

    stats = evidence.statistics
    observations = [
        AnalystObservation(
            observation_id="duration_summary",
            category="descriptive",
            statement=(
                f"Mean duration {format_number(stats.mean)} {evidence.unit}, median "
                f"{format_number(stats.median)}, standard deviation "
                f"{format_number(stats.standard_deviation)}."
            ),
            evidence=[_ref("evidence", "statistics", "Computed duration statistics.")],
        ),
        AnalystObservation(
            observation_id="data_quality",
            category="data_quality",
            statement=(
                f"{evidence.row_count_valid} of {evidence.row_count_original} rows were valid; "
                f"{evidence.excluded_percent:g}% were excluded by validation rules."
            ),
            evidence=[
                _ref("evidence", "exclusions", "Exclusion counts by reason."),
                _ref("evidence", "excluded_percent", "Excluded share of rows."),
            ],
        ),
    ]
    if evidence.distribution_fits:
        observations.append(
            AnalystObservation(
                observation_id="leading_candidate",
                category="distribution",
                statement=(
                    f"{evidence.distribution_fits[0].label} ranks first among "
                    f"{len(evidence.distribution_fits)} tested candidates by AIC."
                ),
                qualification=evidence.leading_fit_support_reason[:400],
                evidence=[
                    _ref("evidence", "distribution_fits[0]", "Top-ranked candidate."),
                    _ref("evidence", "leading_fit_support", "Computed support level."),
                ],
            )
        )
    if evidence.simulation_inputs:
        spec = evidence.simulation_inputs[0]
        observations.append(
            AnalystObservation(
                observation_id="simulation_input",
                category="distribution",
                statement=(
                    f"Code-built simulation input for {spec.label} in {spec.unit}: Arena "
                    f"{spec.arena}; Python {spec.numpy}."
                ),
                qualification=spec.caution[:400],
                evidence=[_ref("evidence", "simulation_inputs[0]", "Code-built expressions.")],
            )
        )
    if evidence.outlier_count:
        observations.append(
            AnalystObservation(
                observation_id="outliers",
                category="data_quality",
                statement=(
                    f"{evidence.outlier_count} valid durations lie outside the box-plot fences."
                ),
                qualification="The mean, and anything derived from it, is sensitive to them.",
                evidence=[_ref("evidence", "outlier_count", "Count of outlying durations.")],
            )
        )
    if evidence.offered_utilization is not None:
        observations.append(
            AnalystObservation(
                observation_id="offered_utilization",
                category="descriptive",
                statement=(
                    f"Offered utilization is {format_percent(evidence.offered_utilization)} "
                    "with the supplied inputs."
                ),
                qualification=" ".join(standing_caveats(evidence, with_notes=False))[:400],
                evidence=[_ref("evidence", "offered_utilization", "Computed from supplied inputs.")],
            )
        )
    if evidence.missing_information:
        observations.append(
            AnalystObservation(
                observation_id="simulation_readiness",
                category="limitation",
                statement=(
                    "Not ready for simulation input; still needed: "
                    + "; ".join(evidence.missing_information)
                )[:500],
                qualification="Service durations alone do not establish capacity or bottlenecks.",
                evidence=[_ref("evidence", "missing_information", "Inputs still required.")],
            )
        )
    fit = evidence.distribution_fits[0] if evidence.distribution_fits else None
    return AnalystReportV1(
        analysis_status=AnalysisStatus.READY,
        data_quality_summary=(
            f"Validated {evidence.row_count_valid} of {evidence.row_count_original} rows "
            f"from '{evidence.column}'."
        )[:600],
        supported_observations=observations,
        distribution_assessment=AnalystDistributionAssessment(
            selected_candidate=fit.label if fit else None,
            evidence_strength=evidence.leading_fit_support,
            qualification=_fit_qualification(evidence),
            evidence=[_ref("evidence", "distribution_fits[0]", "Top-ranked candidate.")] if fit else [],
        ),
        limitations=[
            "Operational conclusions require arrival and resource information."
            if evidence.operational_inputs.arrival_rate_per_hour is None
            or evidence.operational_inputs.resource_count is None
            else inputs_caveat(evidence.operational_inputs)
        ],
        missing_fields=list(evidence.missing_information)[:MAX_ITEMS],
        warnings=[],
    )


def computed_summary(evidence: EvidencePackage) -> str:
    """A plain summary written by code; used Offline and whenever AI text is withheld."""

    parts = [f"The mean observed duration is {format_number(evidence.statistics.mean)} {evidence.unit}."]
    if evidence.distribution_fits:
        parts.append(
            f"{evidence.distribution_fits[0].label} is the leading tested candidate, "
            "not a confirmed distribution."
        )
    else:
        parts.append("No reliable distribution ranking was produced for this sample.")
    if evidence.offered_utilization is not None:
        parts.append(
            f"With the supplied inputs, offered utilization is "
            f"{format_percent(evidence.offered_utilization)}"
            + ("; the queue would grow without limit." if evidence.offered_utilization >= 1 else ".")
        )
    if evidence.missing_information:
        parts.append("No bottleneck or capacity conclusion can be made yet.")
    return " ".join(parts)[:400]


def computed_interpreter_draft(evidence: EvidencePackage) -> InterpreterDraftV1:
    """The draft used Offline and as the fallback when an AI stage fails or is withheld."""

    if evidence.missing_information:
        conclusion = DraftConclusion(
            conclusion_id="not_ready_for_simulation",
            statement="Capacity and bottlenecks cannot be determined until the listed items are resolved.",
            source_observation_ids=["simulation_readiness"],
        )
        action = DraftAction(
            action_id="resolve_missing_items",
            priority=RecommendationPriority.HIGH,
            action="Resolve the items listed as still needed before simulation.",
            rationale="They are required before simulation or capacity conclusions are supported.",
            source_conclusion_ids=[conclusion.conclusion_id],
        )
    else:
        conclusion = DraftConclusion(
            conclusion_id="ready_with_supplied_inputs",
            statement=(
                "The computed fit and the supplied inputs are enough to specify a simulation input."
            ),
            source_observation_ids=["offered_utilization"],
        )
        action = DraftAction(
            action_id="confirm_simulation_inputs",
            priority=RecommendationPriority.HIGH,
            action="Confirm the supplied arrival rate and resource count before simulation.",
            rationale="They are user-supplied and drive every capacity result.",
            source_conclusion_ids=[conclusion.conclusion_id],
        )
    return InterpreterDraftV1(
        summary=computed_summary(evidence),
        conclusions=[conclusion],
        next_actions=[action],
    )


def build_interpreter_report(
    evidence: EvidencePackage,
    analyst: AnalystReportV1,
    draft: InterpreterDraftV1,
) -> tuple[InterpreterReportV1, list[str]]:
    """Turn a draft into InterpreterReportV1, removing items that cite unknown sources."""

    positions = {
        observation.observation_id: index
        for index, observation in enumerate(analyst.supported_observations)
        if observation.safe_for_interpretation
    }
    removed: list[str] = []
    conclusions = []
    for item in draft.conclusions:
        unknown = [source for source in item.source_observation_ids if source not in positions]
        if unknown:
            removed.append(
                f"Conclusion '{item.conclusion_id}' cited unknown observation(s): {', '.join(unknown)}."
            )
            continue
        conclusions.append(
            InterpreterConclusion(
                conclusion_id=item.conclusion_id,
                statement=item.statement,
                source_observation_ids=item.source_observation_ids,
                evidence=[
                    _ref(
                        "analyst",
                        f"supported_observations[{positions[source]}]",
                        "Cited analyst observation.",
                    )
                    for source in item.source_observation_ids
                ],
            )
        )
    kept = {conclusion.conclusion_id for conclusion in conclusions}
    actions = []
    for item in draft.next_actions:
        unknown = [source for source in item.source_conclusion_ids if source not in kept]
        if unknown:
            removed.append(
                f"Action '{item.action_id}' cited unknown or removed conclusion(s): {', '.join(unknown)}."
            )
            continue
        actions.append(
            InterpreterNextAction(
                action_id=item.action_id,
                priority=item.priority,
                action=item.action,
                rationale=item.rationale,
                source_conclusion_ids=item.source_conclusion_ids,
            )
        )
    missing = list(evidence.missing_information)[:MAX_ITEMS]
    report = InterpreterReportV1(
        interpretation_status=(
            InterpretationStatus.NEEDS_MORE_INFORMATION if missing else InterpretationStatus.READY
        ),
        summary=draft.summary,
        conclusions=conclusions,
        required_operational_inputs=missing,
        assumptions=list(draft.assumptions),
        unsupported_questions=UNSUPPORTED_QUESTIONS,
        recommended_next_actions=actions,
    )
    validate_stage_lineage(analyst, report)
    return report, removed


def apply_critic_review(
    evidence: EvidencePackage,
    analyst: AnalystReportV1,
    interpreter: InterpreterReportV1,
    review: CriticReviewV1,
) -> tuple[InterpreterReportV1, list[str], list[str]]:
    """Apply the Critic's removals and cautions. Returns the report, removals, and warnings."""

    removals = {issue.target_id for issue in review.issues if issue.fix == "remove"}
    removed = [
        f"Critic removed '{issue.target_id}': {issue.problem}"
        for issue in review.issues
        if issue.fix == "remove"
    ]
    warnings = [
        f"Critic caution on '{issue.target_id}': {issue.problem}"
        for issue in review.issues
        if issue.fix == "caution"
    ] + [f"Critic caution: {caution}" for caution in review.cautions]

    draft = InterpreterDraftV1(
        summary=computed_summary(evidence) if "summary" in removals else interpreter.summary,
        conclusions=[
            DraftConclusion(
                conclusion_id=item.conclusion_id,
                statement=item.statement,
                source_observation_ids=item.source_observation_ids,
            )
            for item in interpreter.conclusions
            if item.conclusion_id not in removals
        ],
        next_actions=[
            DraftAction(
                action_id=item.action_id,
                priority=item.priority,
                action=item.action,
                rationale=item.rationale,
                source_conclusion_ids=item.source_conclusion_ids,
            )
            for item in interpreter.recommended_next_actions
            if item.action_id not in removals
        ],
        assumptions=list(interpreter.assumptions),
    )
    revised, dropped = build_interpreter_report(evidence, analyst, draft)
    return revised, removed + dropped, warnings


def _graph_captions(evidence: EvidencePackage) -> list[GraphCaption]:
    fits_ref = (
        _ref("evidence", "distribution_fits", "Ranked candidate fits.")
        if evidence.distribution_fits
        else _ref("evidence", "statistics", "Computed duration statistics.")
    )
    return [
        GraphCaption(
            graph_id="data_quality",
            caption=(
                f"Valid and excluded rows: {evidence.row_count_valid} of "
                f"{evidence.row_count_original} rows were usable."
            ),
            evidence=[_ref("evidence", "row_count_valid", "Valid-row count.")],
        ),
        GraphCaption(
            graph_id="distribution_density",
            caption="Candidate density curves overlaid on the histogram of observed durations.",
            evidence=[fits_ref],
        ),
        GraphCaption(
            graph_id="cumulative_fit",
            caption="The empirical cumulative curve compared with each candidate's cumulative curve.",
            evidence=[fits_ref],
        ),
        GraphCaption(
            graph_id="box_plot",
            caption=(
                f"Spread of durations; {evidence.outlier_count} value(s) fall outside the fences."
            ),
            evidence=[_ref("evidence", "outlier_count", "Count of outlying durations.")],
        ),
    ]


def build_final_report(
    evidence: EvidencePackage,
    interpreter: InterpreterReportV1,
    removed: list[str],
    warnings: list[str],
) -> FinalReportV1:
    """Assemble FinalReportV1; only the summary, findings, and recommendations are AI-written."""

    conclusion_positions = {
        item.conclusion_id: index for index, item in enumerate(interpreter.conclusions)
    }
    fit = evidence.distribution_fits[0] if evidence.distribution_fits else None
    missing = list(evidence.missing_information)[:MAX_ITEMS]
    standing = standing_caveats(evidence) + simulation_caveats(evidence)
    shown_caveats = [*standing, _fit_qualification(evidence), *missing]
    if UNIT_DOUBT_FACT in evidence.known_facts:
        shown_caveats.append(UNIT_DOUBT_FACT)
    warnings = standing + [
        warning
        for warning in warnings
        if not (warning.startswith(CRITIC_CAUTION_PREFIXES) and repeats_caveat(warning, shown_caveats))
    ]
    return FinalReportV1(
        run_status=RunStatus.NEEDS_MORE_INFORMATION if missing else RunStatus.READY_FOR_SIMULATION_INPUT,
        executive_summary=interpreter.summary,
        data_quality=DataQualityConclusion(
            usable_for_descriptive_analysis=evidence.row_count_valid > 0,
            summary=(
                f"{evidence.row_count_valid} of {evidence.row_count_original} rows were valid "
                f"for descriptive analysis ({evidence.excluded_percent:g}% excluded)."
                + (
                    " The user confirmed the unit and the exclusions before the run."
                    if evidence.exclusions_confirmed
                    else ""
                )
                + (f" {evidence.column_review_note}" if evidence.column_review_note else "")
            ),
            evidence=[_ref("evidence", "row_count_valid", "Valid-row count.")],
        ),
        key_findings=[
            SupportedFinding(
                finding_id=item.conclusion_id,
                statement=item.statement,
                evidence=item.evidence[:8],
            )
            for item in interpreter.conclusions
        ],
        candidate_fit=CandidateFitConclusion(
            selected_candidate=fit.label if fit else None,
            evidence_strength=evidence.leading_fit_support,
            qualification=_fit_qualification(evidence),
            evidence=[_ref("evidence", "distribution_fits[0]", "Top-ranked candidate.")] if fit else [],
        ),
        assumptions=list(interpreter.assumptions)[:MAX_ITEMS],
        missing_information=missing,
        warnings=warnings[:MAX_ITEMS],
        recommendations=[
            ReportRecommendation(
                recommendation_id=item.action_id,
                priority=item.priority,
                action=item.action,
                rationale=item.rationale,
                evidence=[
                    _ref(
                        "interpreter",
                        f"conclusions[{conclusion_positions[source]}]",
                        "Interpreter conclusion behind this action.",
                    )
                    for source in item.source_conclusion_ids
                ][:8],
            )
            for item in interpreter.recommended_next_actions
        ],
        graph_captions=_graph_captions(evidence),
        grounding=GroundingDecision(
            passed=True,
            summary=(
                "Status, data quality, fit, missing inputs, and captions were computed. "
                "AI-written text was checked by the Critic and by deterministic grounding."
            ),
            removed_unsupported_claims=removed[:MAX_ITEMS],
        ),
    )
