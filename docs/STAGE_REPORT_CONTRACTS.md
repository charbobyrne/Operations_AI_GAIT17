# Analyst and interpreter report contracts

> **Updated 2026-12-07:** the stages were realigned with the proposal. Models now write small drafts and code builds these reports. See [AI_STAGES.md](AI_STAGES.md); where this page disagrees, AI_STAGES.md is current.

The Data Analyst and Interpreter agents produce separate versioned contracts before the Output and Grounding Agent creates `FinalReportV1`. These contracts prevent the final agent from repairing incomplete upstream work or inventing missing analysis.

The models are defined in `app/core/stage_models.py`. Deterministic lineage validation is defined in `app/core/lineage.py`.

## Pipeline contract flow

```text
EvidencePackage
    -> AnalystReportV1
    -> deterministic lineage validation
    -> InterpreterReportV1
    -> deterministic lineage validation
    -> FinalReportV1
```

All three agent calls remain bounded to one call each. Offline mode produces the same three schema shapes without using an API key.

## AnalystReportV1

The Data Analyst Agent owns data interpretability and statistically supported observations.

| Field | Purpose |
| --- | --- |
| `schema_version` | Exact contract version; currently `1.0` |
| `analysis_status` | `ready`, `limited`, or `blocked` |
| `data_quality_summary` | Short conclusion about usable input data |
| `supported_observations` | Typed observations with unique IDs and evidence references |
| `distribution_assessment` | Qualified candidate-fit assessment |
| `limitations` | Boundaries on what the data establishes |
| `missing_fields` | Fields needed for a stronger analysis |
| `warnings` | Non-blocking analyst warnings |

Every observation states whether it is `safe_for_interpretation`. Analyst evidence references must point directly to deterministic `EvidencePackage` fields. The Analyst must not reference the Interpreter or final report.

## InterpreterReportV1

The Interpreter and Simulation Input Agent owns operational meaning and input readiness.

| Field | Purpose |
| --- | --- |
| `schema_version` | Exact contract version; currently `1.0` |
| `interpretation_status` | `ready`, `needs_more_information`, or `blocked` |
| `summary` | Plain-language supported interpretation |
| `conclusions` | Conclusions linked to approved Analyst observation IDs |
| `required_operational_inputs` | Inputs still required for operational or simulation claims |
| `assumptions` | Visible assumptions used during interpretation |
| `unsupported_questions` | Questions the available evidence cannot answer |
| `recommended_next_actions` | Actions linked to existing conclusion IDs |
| `warnings` | Non-blocking interpreter warnings |

An Interpreter conclusion cannot use an unknown observation or an observation the Analyst marked unsafe. A recommended action cannot reference an unknown conclusion. A report marked `ready` cannot contain required operational inputs.

## Ownership of failures

| Failure | Responsible component |
| --- | --- |
| Invalid values, exclusions, or statistics | Deterministic backend |
| Unsupported observation or bad evidence reference | Data Analyst Agent |
| Unsafe observation passed downstream | Data Analyst Agent |
| Unknown observation ID in a conclusion | Interpreter Agent |
| Unsupported operational conclusion | Interpreter Agent |
| Missing simulation inputs | Interpreter Agent and user input |
| Contradiction across valid upstream reports | Output and Grounding Agent |
| Invalid final report or display decision | Output and Grounding Agent |

## Compatibility and change rules

`PipelineResult.analyst_report` and `PipelineResult.interpreter_report` are canonical. The older `analyst` and `interpreter` `AIStageResult` fields are derived compatibility views and must not be used by new features.

Use the same version policy as `FinalReportV1`:

- Prompt, wording, and internal validation changes that preserve serialized meaning are patch-compatible.
- Additive optional fields require a new explicit minor contract model.
- Renames, removals, or meaning changes require a new major model and adapter.

Any contract change must update the model, prompt, Offline composer, lineage validation, pipeline consumer, tests, documentation, and both project logs in the same pull request.
