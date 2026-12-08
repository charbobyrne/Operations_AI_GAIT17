"""Deterministic grounding enforcement for the final report.

Every evidence reference produced by an AI stage is resolved against the actual typed objects.
Unsupported optional content is removed and recorded; unsupported required content or upstream
mistakes block the report, and blocked reports are quarantined so AI-written conclusions never
reach the user-facing summary. No model is called here.
"""

import re
from typing import Any

from app.core.evidence_paths import EvidencePathError, resolve_field_path
from app.core.models import EvidencePackage
from app.core.report_models import (
    CandidateFitConclusion,
    DataQualityConclusion,
    EvidenceReference,
    EvidenceStrength,
    FinalReportV1,
    GroundingDecision,
    RunStatus,
)
from app.core.stage_models import AnalystReportV1, InterpreterReportV1

MAX_LIST_ITEMS = 20

STRENGTH_ORDER = [
    EvidenceStrength.NOT_ASSESSED,
    EvidenceStrength.WEAK,
    EvidenceStrength.MODERATE,
    EvidenceStrength.STRONG,
]

# Wording that presents a candidate distribution as confirmed, strongly supported, or as fitting
# well. A phrase is skipped when a negation ("no", "not", "never", "without", "n't", or the
# contrasts "rather than" and "instead of", which deny what follows them) appears in
# the few words before it within the same clause, so qualifications such as "no strong evidence
# against" or "do not follow a confirmed distribution" are not flagged.
AMONG_TESTED = r"(?!\s+(?:\w+\s+){0,2}among\s+(?:the\s+)?(?:\w+\s+)?(?:tested|candidates?|fits)\b)"
FIT_OVERCLAIM_PATTERNS = [
    r"\bstrong(?:ly)?\s+(?:\w+\s+)?(?:fit|fits|support|evidence)\b",
    (
        r"\b(?:confirm(?:s|ed)?|prove[sn]?|proven)\s+(?:that\s+)?(?:a|an|the)?\s*(?:\w+\s+)?"
        r"(?:fit|distribution)\b"
    ),
    # "mostly fits", "fits well", "closely fitted": a ranking does not show how well data fit.
    r"\b(?:mostly|closely|clearly|well|nicely|perfectly)\s+fit(?:s|ted|ting)?\b",
    r"\bfit(?:s|ted)?\s+(?:the\s+data\s+)?(?:very\s+)?(?:well|closely)\b",
    # "the data fit a lognormal distribution", "durations follow a gamma distribution".
    r"\b(?:fits?|follows?|followed)\s+(?:a|an|the)\s+(?:\w+\s+)?distribution\b" + AMONG_TESTED,
    r"\bis\s+(?:\w+\s+)?distributed\b",
    # "best fitting", "the best fit": the leading candidate is only the best of those tested.
    # "Best ... among the tested candidates" states only the ranking, so it is not matched.
    r"\bbest[\s-]+fit(?:s|ted|ting)?\b" + AMONG_TESTED,
    # "fitting a Gamma distribution best", "fits the data best" (P4 run 1).
    r"\bfit(?:s|ted|ting)?\s+(?:(?:a|an|the)\s+)?(?:\w+\s+){0,2}best\b" + AMONG_TESTED,
    # "durations are described by a Gamma distribution" (P4 run 3). "Could be modeled by" is a
    # suggestion and is not matched; "are described by" asserts the process distribution.
    (
        r"\b(?:is|are|was|were)\s+(?:best\s+|well\s+)?(?:described|modell?ed|characteri[sz]ed|"
        r"explained)\s+by\s+(?:a|an|the)\s+(?:\w+\s+)?distribution\b"
    ),
]
NEGATION = re.compile(
    r"\b(?:no|not|never|without|rather\s+than|instead\s+of)\b|n't\b", re.IGNORECASE
)
NEGATION_WINDOW_WORDS = 4


def _is_negated(text: str, start: int) -> bool:
    """True when a negation sits in the few words before `start`, in the same clause."""

    clause = re.split(r"[.;:,!?]", text[:start])[-1]
    return bool(NEGATION.search(" ".join(clause.split()[-NEGATION_WINDOW_WORDS:])))


def find_unnegated(texts: list[str], patterns: list[str]) -> list[str]:
    """The first non-negated match of each pattern in each text, ignoring case."""

    hits = []
    for text in texts:
        for pattern in patterns:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                if not _is_negated(text, match.start()):
                    hits.append(match.group(0))
                    break
    return hits


# Wording that waves away a code-written warning, such as a fit "acceptable despite generating
# values below the observed minimum". Code warnings state a risk; only the engineer can accept it.
DISMISSAL_PATTERNS = [
    r"\b(?:acceptable|adequate|tolerable|negligible|insignificant|fine)\s+despite\b",
    r"\bdespite\b[^.;]*\b(?:is|are|remains?|still)\s+(?:acceptable|adequate|tolerable|negligible|fine)\b",
    r"\b(?:can|may|could)\s+(?:safely\s+)?be\s+(?:ignored|disregarded|overlooked)\b",
    r"\bsafe\s+to\s+ignore\b",
    r"\bnot\s+(?:a\s+)?(?:significant\s+|real\s+|major\s+)?(?:concern|problem|issue)\b",
]

# Prefixes of warnings written by this module; they quote model text and are not model claims.
GROUNDING_WARNING_PREFIXES = ("Fit wording overstates", "Deterministic grounding", "AI wording dismisses")

QUARANTINE_SUMMARY = (
    "The AI-written report was withheld because it did not pass deterministic grounding checks. "
    "Review the listed issues before relying on any conclusion from this run."
)
QUARANTINE_WARNING = (
    "AI-generated findings, recommendations, and captions were withheld by deterministic grounding."
)


def _cap(items: list[str]) -> list[str]:
    if len(items) <= MAX_LIST_ITEMS:
        return items
    hidden = len(items) - (MAX_LIST_ITEMS - 1)
    return items[: MAX_LIST_ITEMS - 1] + [f"...and {hidden} more."]


def _unresolved(references: list[EvidenceReference], sources: dict[str, Any]) -> list[str]:
    problems = []
    for reference in references:
        try:
            resolve_field_path(sources[reference.source], reference.field_path)
        except EvidencePathError:
            problems.append(f"{reference.source}.{reference.field_path}")
    return problems


def find_upstream_grounding_issues(
    evidence: EvidencePackage,
    analyst: AnalystReportV1,
    interpreter: InterpreterReportV1,
) -> list[str]:
    """Return blocking issues for Analyst or Interpreter references that do not resolve."""

    sources = {"evidence": evidence, "analyst": analyst}
    issues = []
    for observation in analyst.supported_observations:
        for path in _unresolved(observation.evidence, sources):
            issues.append(
                f"Analyst observation '{observation.observation_id}' cites a missing field: {path}."
            )
    for path in _unresolved(analyst.distribution_assessment.evidence, sources):
        issues.append(f"Analyst distribution assessment cites a missing field: {path}.")
    for conclusion in interpreter.conclusions:
        for path in _unresolved(conclusion.evidence, sources):
            issues.append(
                f"Interpreter conclusion '{conclusion.conclusion_id}' cites a missing field: {path}."
            )
    return issues


def find_fit_overclaims(report: FinalReportV1) -> list[str]:
    """Phrases in user-facing text that overstate distribution-fit support."""

    texts = [report.executive_summary, report.candidate_fit.qualification]
    texts += [finding.statement for finding in report.key_findings]
    texts += [caption.caption for caption in report.graph_captions]
    texts += [f"{item.action} {item.rationale}" for item in report.recommendations]
    return find_unnegated(texts, FIT_OVERCLAIM_PATTERNS)


def find_dismissals(report: FinalReportV1) -> list[str]:
    """Phrases in user-facing text, assumptions included, that wave away a code warning."""

    texts = [report.executive_summary, report.candidate_fit.qualification, *report.assumptions]
    texts += [finding.statement for finding in report.key_findings]
    texts += [f"{item.action} {item.rationale}" for item in report.recommendations]
    return [
        match.group(0)
        for text in texts
        for pattern in DISMISSAL_PATTERNS
        for match in [re.search(pattern, text, flags=re.IGNORECASE)]
        if match
    ]


def _candidate_is_known(candidate: str, evidence: EvidencePackage) -> bool:
    wanted = candidate.strip().casefold()
    return any(wanted in {fit.label.casefold(), fit.name.casefold()} for fit in evidence.distribution_fits)


def quarantine_report(
    evidence: EvidencePackage,
    blocking_issues: list[str],
    removed_claims: list[str],
) -> FinalReportV1:
    """Replace AI-written content with a deterministic blocked report."""

    return FinalReportV1(
        run_status=RunStatus.BLOCKED,
        executive_summary=QUARANTINE_SUMMARY,
        data_quality=DataQualityConclusion(
            usable_for_descriptive_analysis=evidence.row_count_valid > 0,
            summary=(
                f"{evidence.row_count_valid} of {evidence.row_count_original} rows were valid "
                "for descriptive analysis."
            ),
            evidence=[
                EvidenceReference(
                    source="evidence",
                    field_path="row_count_valid",
                    supports="Deterministic valid-row count.",
                )
            ],
        ),
        candidate_fit=CandidateFitConclusion(
            qualification="The candidate-fit conclusion is withheld until grounding issues are resolved."
        ),
        missing_information=_cap(list(evidence.missing_information)),
        warnings=[QUARANTINE_WARNING],
        grounding=GroundingDecision(
            passed=False,
            summary=f"Grounding failed with {len(blocking_issues)} blocking issue(s).",
            removed_unsupported_claims=_cap(removed_claims),
            blocking_issues=_cap(blocking_issues),
        ),
    )


def enforce_final_report_grounding(
    report: FinalReportV1,
    evidence: EvidencePackage,
    analyst: AnalystReportV1,
    interpreter: InterpreterReportV1,
) -> FinalReportV1:
    """Resolve every final-report reference and remove, block, or quarantine unsupported content."""

    sources = {"evidence": evidence, "analyst": analyst, "interpreter": interpreter}
    blocking = list(report.grounding.blocking_issues)
    blocking += find_upstream_grounding_issues(evidence, analyst, interpreter)
    removed = list(report.grounding.removed_unsupported_claims)
    data = report.model_dump(mode="json")

    for path in _unresolved(report.data_quality.evidence, sources):
        blocking.append(f"Data-quality conclusion cites a missing field: {path}.")
    if report.data_quality.usable_for_descriptive_analysis and evidence.row_count_valid == 0:
        blocking.append("Data quality is marked usable, but no rows were valid.")

    kept_findings = []
    for finding in report.key_findings:
        missing = _unresolved(finding.evidence, sources)
        if missing:
            removed.append(f"Finding '{finding.finding_id}' cited missing field(s): {', '.join(missing)}.")
        else:
            kept_findings.append(finding.model_dump(mode="json"))
    data["key_findings"] = kept_findings

    kept_recommendations = []
    for item in report.recommendations:
        missing = _unresolved(item.evidence, sources)
        if missing:
            removed.append(
                f"Recommendation '{item.recommendation_id}' cited missing field(s): {', '.join(missing)}."
            )
        else:
            kept_recommendations.append(item.model_dump(mode="json"))
    data["recommendations"] = kept_recommendations

    kept_captions = []
    for caption in report.graph_captions:
        missing = _unresolved(caption.evidence, sources)
        if missing:
            removed.append(f"Caption '{caption.graph_id}' cited missing field(s): {', '.join(missing)}.")
        else:
            kept_captions.append(caption.model_dump(mode="json"))
    data["graph_captions"] = kept_captions

    fit = report.candidate_fit
    fit_problems = _unresolved(fit.evidence, sources)
    if fit.selected_candidate and not _candidate_is_known(fit.selected_candidate, evidence):
        fit_problems.append(f"'{fit.selected_candidate}' is not a computed candidate")
    if fit.selected_candidate and not fit.evidence:
        fit_problems.append("no evidence reference")
    if fit_problems:
        removed.append(f"Candidate-fit conclusion was unsupported: {', '.join(fit_problems)}.")
        data["candidate_fit"] = CandidateFitConclusion(
            selected_candidate=None,
            evidence_strength=EvidenceStrength.NOT_ASSESSED,
            qualification="The candidate-fit conclusion was removed because its evidence did not resolve.",
        ).model_dump(mode="json")

    strength = EvidenceStrength(data["candidate_fit"]["evidence_strength"])
    allowed = evidence.leading_fit_support
    if STRENGTH_ORDER.index(strength) > STRENGTH_ORDER.index(allowed):
        data["candidate_fit"]["evidence_strength"] = allowed.value
        removed.append(
            f"Candidate-fit strength lowered from {strength.value} to {allowed.value}: "
            f"{evidence.leading_fit_support_reason}"
        )

    overclaims = find_fit_overclaims(report)
    fit_warning = None
    if overclaims and evidence.distribution_fits:
        quoted = ", ".join(f'"{phrase}"' for phrase in dict.fromkeys(overclaims))
        fit_warning = (
            f"Fit wording overstates the evidence ({quoted}). Treat "
            f"{evidence.distribution_fits[0].label} as the leading tested candidate, not a "
            "confirmed distribution."
        )

    dismissals = find_dismissals(report)
    dismissal_warning = None
    if dismissals:
        quoted = ", ".join(f'"{phrase}"' for phrase in dict.fromkeys(dismissals))
        dismissal_warning = (
            f"AI wording dismisses a risk ({quoted}). The code-written warnings stand; only the "
            "engineer can decide that a risk is acceptable."
        )

    if not report.grounding.passed or blocking:
        if not blocking:
            blocking.append("The Output and Grounding Agent marked the report as blocked.")
        return quarantine_report(evidence, blocking, removed)

    if report.run_status == RunStatus.READY_FOR_SIMULATION_INPUT and evidence.missing_information:
        removed.append("Ready-for-simulation status was unsupported because required inputs are missing.")
        data["run_status"] = RunStatus.NEEDS_MORE_INFORMATION.value
        data["missing_information"] = _cap(list(evidence.missing_information))

    new_removals = len(removed) - len(report.grounding.removed_unsupported_claims)
    added_warnings = [warning for warning in (fit_warning, dismissal_warning) if warning]
    if new_removals:
        added_warnings.append(
            f"Deterministic grounding removed or corrected {new_removals} unsupported item(s)."
        )
    if added_warnings:
        data["warnings"] = _cap(report.warnings + added_warnings)
    data["grounding"]["removed_unsupported_claims"] = _cap(removed)
    return FinalReportV1.model_validate(data)
