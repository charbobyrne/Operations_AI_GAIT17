"""Deterministic use of user-supplied queue inputs.

The arrival rate and resource count come from the user, not from the duration data. With both,
offered utilization is arrival rate x mean service time / resources: the average share of
resource time the work would demand. No model is called here.
"""

from app.analysis.statistics import AnalysisError
from app.core.models import EvidencePackage, OperationalInputs

UNITS_PER_HOUR = {"seconds": 3600.0, "minutes": 60.0, "hours": 1.0}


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
    return round(inputs.arrival_rate_per_hour * mean_hours / inputs.resource_count, 4)


def apply_operational_inputs(
    evidence: EvidencePackage, inputs: OperationalInputs | None
) -> EvidencePackage:
    """Record supplied inputs, the inputs still missing, and offered utilization."""

    inputs = inputs or OperationalInputs()
    utilization = offered_utilization(evidence.statistics.mean, evidence.unit, inputs)
    facts = list(evidence.known_facts)
    if inputs.arrival_rate_per_hour is not None:
        facts.append(
            f"The user supplied an arrival rate of {inputs.arrival_rate_per_hour:g} per hour; "
            "it is not derived from the duration data."
        )
    if inputs.resource_count is not None:
        facts.append(f"The user supplied {inputs.resource_count} parallel resource(s).")
    if utilization is not None:
        facts.append(
            f"Offered utilization is {utilization:.1%} (arrival rate x mean duration / resources)."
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
