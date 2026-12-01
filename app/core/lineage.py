from app.core.stage_models import AnalystReportV1, InterpreterReportV1


def validate_stage_lineage(
    analyst: AnalystReportV1,
    interpreter: InterpreterReportV1,
) -> None:
    """Reject interpreter claims that are not linked to safe analyst observations."""

    safe_observations = {
        observation.observation_id
        for observation in analyst.supported_observations
        if observation.safe_for_interpretation
    }
    for conclusion in interpreter.conclusions:
        unknown = set(conclusion.source_observation_ids) - safe_observations
        if unknown:
            joined = ", ".join(sorted(unknown))
            raise ValueError(
                f"Interpreter conclusion '{conclusion.conclusion_id}' references unavailable or "
                f"unsafe analyst observations: {joined}."
            )
        if any(reference.source not in {"evidence", "analyst"} for reference in conclusion.evidence):
            raise ValueError(
                f"Interpreter conclusion '{conclusion.conclusion_id}' has an invalid evidence source."
            )

    conclusion_ids = {conclusion.conclusion_id for conclusion in interpreter.conclusions}
    for action in interpreter.recommended_next_actions:
        unknown = set(action.source_conclusion_ids) - conclusion_ids
        if unknown:
            joined = ", ".join(sorted(unknown))
            raise ValueError(
                f"Interpreter action '{action.action_id}' references unknown conclusions: {joined}."
            )
