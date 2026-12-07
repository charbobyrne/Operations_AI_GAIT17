# Final report contract

> **Updated 2026-12-07:** the stages were realigned with the proposal. Models now write small drafts and code builds these reports. See [AI_STAGES.md](AI_STAGES.md); where this page disagrees, AI_STAGES.md is current.

`FinalReportV1` is the shared output contract for the Output and Grounding Agent. It is the only report shape the UI, exports, evaluations, and future API clients should treat as canonical.

## Why it is structured this way

- The top-level schema is versioned as `1.0`.
- Small section models can evolve independently and be tested in isolation.
- Every finding, recommendation, and graph caption carries a typed evidence reference.
- Grounding status and run status are validated together.
- Offline and OpenAI modes produce exactly the same report shape.
- Code composes the report. The Critic (AI 3) only lists corrections, and deterministic grounding runs last.

The implementation is in `app/core/report_models.py`. Deterministic evidence remains in `EvidencePackage`; the report references that evidence but never replaces it.

## Producer and consumer responsibilities

### Data Analyst Agent

- Produces `AnalystReportV1` with validated observations about data quality and descriptive evidence.
- Does not write directly to the final report.
- Makes its supported claims available to the Output Agent through its typed stage result.

### Interpreter Agent

- Produces `InterpreterReportV1`, explains supported operational meaning, and identifies missing inputs.
- Does not introduce new statistics or bypass grounding.
- Makes its supported conclusions available to the Output Agent through its typed stage result.
- Links every conclusion to Analyst observation IDs marked safe for interpretation.

### Output and Grounding Agent

- Produces `FinalReportV1` on the third and final bounded model call.
- References exact fields from `evidence`, `analyst`, or `interpreter` for material claims.
- Removes unsupported claims, records removals, and blocks the report when remaining claims are unsafe.
- Recommends only evidence-supported next actions or collection of required missing inputs.

### UI and export consumers

- Read `PipelineResult.final_report` and do not recompute report logic.
- Display `grounding`, `run_status`, and limitations before recommendations.
- May use the temporary `PipelineResult.critic` compatibility view during migration, but new features must use `final_report`.

## `FinalReportV1` sections

| Section | Purpose |
| --- | --- |
| `schema_version` | Exact contract version; currently `1.0` |
| `run_status` | Ready for simulation input, needs more information, or blocked |
| `executive_summary` | Short, user-facing supported conclusion |
| `data_quality` | Whether descriptive analysis is usable and why |
| `key_findings` | Supported claims with evidence references |
| `candidate_fit` | Selected candidate, evidence strength, and qualification |
| `assumptions` | Assumptions that must remain visible |
| `missing_information` | Inputs required for stronger operational conclusions |
| `warnings` | Non-blocking limitations |
| `recommendations` | Prioritized next actions with rationale and evidence |
| `graph_captions` | Grounded explanations for deterministic charts |
| `grounding` | Pass/fail decision, removed claims, and blocking issues |

## Status rules

- `ready_for_simulation_input`: grounding passed and no required information is missing.
- `needs_more_information`: grounding passed, but additional inputs are required.
- `blocked`: grounding failed and blocking issues must be corrected before display as an approved report.

The Pydantic model rejects contradictory combinations, including a blocked report with passing grounding or a ready report with missing information.

## Evidence references

An evidence reference contains:

- `source`: `evidence`, `analyst`, or `interpreter`;
- `field_path`: the exact supporting field, such as `statistics.mean` or `distribution_fits[0]`;
- `supports`: a short description of what that field establishes.

Evidence references are required for findings, recommendations, data-quality conclusions, and graph captions. They are pointers for traceability, not a place to add new claims.

After all stages run, `app/core/grounding.py` resolves every reference against the actual typed objects:

- Findings, recommendations, and graph captions with unresolvable references are removed and listed in `grounding.removed_unsupported_claims`. A candidate fit that names an uncomputed distribution is removed as well.
- An unresolvable data-quality reference, a "usable" claim with zero valid rows, an unresolvable Analyst or Interpreter reference, or an agent-blocked report quarantines the report. The AI-written summary and sections are then replaced with deterministic blocked content, and the issues are listed in `grounding.blocking_issues`.
- A ready status is downgraded to `needs_more_information` while the evidence still lists missing inputs.
- `candidate_fit.evidence_strength` is lowered to `evidence.leading_fit_support` when it is higher. That level is computed in `app/analysis` and is never above `moderate`, because a goodness-of-fit test on parameters fitted to the same sample cannot confirm a distribution. Wording that calls a fit strong, confirmed, or proven adds a visible warning.

## Change policy

The team should classify changes before implementation:

- **Patch-compatible:** wording, prompt, UI, or validation improvements that do not change serialized fields.
- **Minor version:** optional additive fields that existing consumers can safely ignore. Add a new model such as `FinalReportV1_1`; do not silently change the `1.0` literal.
- **Major version:** removed or renamed fields, changed meanings, or incompatible status behavior. Add `FinalReportV2` and an explicit adapter.

Never edit an established contract in a way that makes an existing saved report mean something different. Keep old models available while stored fixtures or consumers still use them.

## Pull-request checklist

Any report-contract change must update all of the following in one pull request:

1. Schema model and validation rules.
2. Output Agent prompt.
3. Offline report composer.
4. Pipeline result and any compatibility adapter.
5. UI or export consumer.
6. Valid, blocked, and invalid contract tests.
7. Evaluation fixture or expected output.
8. Development and AI logs.

A developer other than the contract author should review evidence references and status behavior.
