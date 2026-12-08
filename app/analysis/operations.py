"""Deterministic use of user-supplied queue inputs and the simulation-readiness rule.

The arrival rate and resource count come from the user, not from the duration data. With both,
offered utilization is arrival rate x mean service time / resources: the average share of
resource time the work would demand. Readiness for simulation input is decided here, by fixed
rules, never by a model.
"""

from app.analysis.distributions import KS_REJECT_PVALUE, MIN_FIT_SAMPLE
from app.analysis.statistics import AnalysisError
from app.core.models import EvidencePackage, OperationalInputs

UNITS_PER_HOUR = {"seconds": 3600.0, "minutes": 60.0, "hours": 1.0}
MAX_READY_EXCLUDED_PERCENT = 20.0
IMPLAUSIBLE_UTILIZATION = 3.0
# A mean above a week, in a column read as seconds or minutes, usually means the unit is wrong
# (for example milliseconds read as seconds). Hours are not checked; multi-day work is normal.
SHORT_UNITS = ("seconds", "minutes")
IMPLAUSIBLE_MEAN_HOURS = 7 * 24.0


def format_percent(value: float) -> str:
    """Percent text that never hides a small non-zero value as 0.0%."""

    if 0 < value < 0.001:
        return "<0.1%"
    return f"{value:.1%}"


def missing_operational_inputs(inputs: OperationalInputs) -> list[str]:
    missing = []
    if inputs.arrival_rate_per_hour is None:
        missing.append("arrival rate")
    if inputs.resource_count is None:
        missing.append("number of resources")
    return missing


def offered_utilization(mean_duration: float, unit: str, inputs: OperationalInputs) -> float | None:
    """Arrival rate x mean service time / resources, or None when an input is missing."""

    if inputs.arrival_rate_per_hour is None or inputs.resource_count is None:
        return None
    if unit not in UNITS_PER_HOUR:
        raise AnalysisError(f"Unit '{unit}' cannot be converted to hours.")
    mean_hours = mean_duration / UNITS_PER_HOUR[unit]
    return round(inputs.arrival_rate_per_hour * mean_hours / inputs.resource_count, 6)


def apply_operational_inputs(
    evidence: EvidencePackage, inputs: OperationalInputs | None
) -> EvidencePackage:
    """Record supplied inputs, the inputs still missing, and offered utilization."""

    inputs = inputs or OperationalInputs()
    utilization = offered_utilization(evidence.statistics.mean, evidence.unit, inputs)
    facts = list(evidence.known_facts)
    if inputs.arrival_rate_per_hour is not None:
        rate = f"{inputs.arrival_rate_per_hour:g}"
        facts.append(
            {
                "entered": f"The user supplied an arrival rate of {rate} per hour; it is not "
                "derived from the duration data.",
                "example": f"An example arrival rate of {rate} per hour (Quick fill) was used; it "
                "does not describe this process.",
                "derived": f"An arrival rate of {rate} per hour was estimated from the file's "
                "timestamps; it is not derived from the duration data.",
            }[inputs.arrival_rate_source]
        )
    if inputs.resource_count is not None:
        count = inputs.resource_count
        facts.append(
            {
                "entered": f"The user supplied {count} parallel resource(s).",
                "example": f"An example of {count} parallel resource(s) (Quick fill) was used.",
                "derived": f"{count} resource(s) were counted as distinct IDs in the file, not as "
                "the number working at the same time.",
            }[inputs.resource_count_source]
        )
    facts += inputs.notes
    if utilization is not None:
        facts.append(
            f"Offered utilization is {format_percent(utilization)} "
            "(arrival rate x mean duration / resources)."
        )
        if utilization >= 1:
            facts.append(
                "Offered utilization is at or above 100%, so at this arrival rate the queue "
                "would grow without limit unless resources increase."
            )
    return evidence.model_copy(
        update={
            "operational_inputs": inputs,
            "missing_information": missing_operational_inputs(inputs),
            "offered_utilization": utilization,
            "known_facts": facts,
        }
    )


def readiness_blockers(evidence: EvidencePackage) -> list[str]:
    """Data conditions that prevent a simulation input, beyond missing operational inputs."""

    blockers = []
    if evidence.row_count_valid < MIN_FIT_SAMPLE:
        blockers.append(
            f"at least {MIN_FIT_SAMPLE} valid durations (only {evidence.row_count_valid} available)"
        )
    elif not evidence.distribution_fits:
        blockers.append("a fitted service-time distribution (none could be fitted)")
    elif evidence.distribution_fits[0].ks_pvalue < KS_REJECT_PVALUE:
        blockers.append(
            f"a service-time distribution that fits the data (the leading candidate, "
            f"{evidence.distribution_fits[0].label}, fails the goodness-of-fit check; the data "
            "may mix more than one process)"
        )
    if evidence.excluded_percent > MAX_READY_EXCLUDED_PERCENT:
        blockers.append(
            f"a review of the {evidence.excluded_percent:g}% of rows excluded by validation"
        )
    mean_hours = (
        evidence.statistics.mean / UNITS_PER_HOUR[evidence.unit]
        if evidence.unit in UNITS_PER_HOUR
        else None
    )
    if (
        evidence.unit in SHORT_UNITS
        and mean_hours is not None
        and mean_hours > IMPLAUSIBLE_MEAN_HOURS
    ):
        blockers.append(
            f"confirmation of the duration unit (a mean of {mean_hours / 24:,.1f} days is "
            f"implausibly long for durations recorded in {evidence.unit})"
        )
    utilization = evidence.offered_utilization
    if utilization is not None and utilization > IMPLAUSIBLE_UTILIZATION:
        blockers.append(
            f"confirmation of the duration unit and inputs (offered utilization of "
            f"{format_percent(utilization)} is implausibly high)"
        )
    return blockers


def assess_readiness(evidence: EvidencePackage) -> EvidencePackage:
    """Add readiness blockers to the missing information; any entry prevents a ready status."""

    blockers = readiness_blockers(evidence)
    if not blockers:
        return evidence
    return evidence.model_copy(
        update={"missing_information": list(evidence.missing_information) + blockers}
    )
