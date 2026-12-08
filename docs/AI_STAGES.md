# AI stages (realigned with the proposal on 2026-12-07)

The three AI stages now match the revised project proposal. Each stage does work that code cannot
do, and each writes a small contract whose largest valid reply fits the 1,000-token output cap. Code
builds every versioned report. See [AUDIT_2026-12-07.md](AUDIT_2026-12-07.md) for why.

| Stage | When | Input sent | Model writes | Code then |
| --- | --- | --- | --- | --- |
| AI 1 Data Analyst | Step 1 of an OpenAI run, before analysis, approved on its own (skipping it must be chosen explicitly) | Column profiles and the first five rows, each cell cut to 40 characters, plus an optional note | `ColumnReviewV1`: duration column and unit, timestamp and resource-ID columns, meanings, quality flags, up to two questions | Drops column names that are not in the file. Computes an arrival rate from the timestamps and a resource count from distinct IDs. Fills the setup fields only when the user clicks **Apply suggestions** |
| AI 2 Interpreter | Each live run | Evidence package and the code-built `AnalystReportV1` | `InterpreterDraftV1`: a summary of at most 400 characters, up to three conclusions citing observation IDs, up to two next actions, up to two assumptions | Removes items that cite unknown observations. Builds `InterpreterReportV1`. Decides the status |
| AI 3 Critic | Each live run | Evidence package and the Interpreter report | `CriticReviewV1`: a verdict, up to four issues (`remove` or `caution`), up to two cautions | Removes flagged items and any actions that depend on them, turns cautions into warnings, and withholds the AI text when the verdict is `block` |

A live analysis makes three calls: AI 1, then (after the user checks the setup) AI 2 and AI 3, all
on one client whose limit is three calls. Without the column review it makes two. Every call is
approved before it is made. The report's data-quality summary records what AI 1 suggested and
what the user kept or changed.

## What code decides

`app/core/report_builder.py` builds:

- `AnalystReportV1` observations;
- the run status;
- data quality and the candidate-fit conclusion;
- missing information and graph captions;
- the grounding record.

`app/analysis/operations.py` decides readiness for simulation input. Each of these blocks the
`ready_for_simulation_input` status:

- missing arrival rate or resources;
- fewer than 30 valid durations;
- no fitted distribution;
- more than 20% of rows excluded;
- offered utilization above 300%, which suggests a wrong unit or wrong inputs.

Deterministic grounding (`app/core/grounding.py`) still runs last, on the AI-written summary,
findings, and recommendations.

## Failure handling

A failed, cut-off, invalid, or blocked AI stage never ends the run. The report shows the
code-written explanation with a warning naming the reason, and `PipelineResult.ai_fallback` records
it. Tokens already used are still recorded. Only runs in which every AI stage succeeded calibrate
the cost estimate.

## Size guarantee

`app/ai/output_budget.py` computes the worst-case reply size of a contract from its JSON schema.
`tests/test_output_budget.py` fails if any AI contract could exceed the output cap, or if a string
or list in it has no limit. The OpenAI API may not enforce every length limit, so the fallback
covers a reply that is cut off anyway.

## Model and cost

The default model for every stage is `gpt-6.2-sol` (reasoning effort "low"), chosen in the T1
comparison ([T1_MODEL_COMPARISON_2026-12-07.md](T1_MODEL_COMPARISON_2026-12-07.md)). On the
call-center sample at $2.00 / $10.00 per million tokens:

| Configuration | Calls | Expected | At most |
| --- | --- | --- | --- |
| Interpreter and Critic | 2 | ~$0.016 | ~$0.046 |
| Plus the column review | 3 | ~$0.023 | ~$0.070 |
| Measured in the UI (V1, 2026-12-07) | 3 | $0.023 (8,499 tokens) | |

The former default, gpt-4.1-mini, cost about $0.004 for the same three calls; it shuts down on
2027-01-14.
