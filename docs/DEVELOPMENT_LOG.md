# Operations AI development log

Add one entry for every meaningful repository change. Keep entries concise and never include API keys or other secrets.

## 2026-11-17 - Repository opening, simulation, and skeleton

### Added

- Created a modular Python application with separate data, deterministic analysis, AI, orchestration, API, and Streamlit UI layers.
- Added CSV parsing, positive-duration validation, exclusion reporting, descriptive statistics, and typed Pydantic evidence models.
- Added a three-stage OpenAI workflow: data analyst, interpreter, and grounding critic.
- Added structured OpenAI Responses API output parsing and token-usage reporting.
- Added a guided Streamlit test console with disabled future modules, environment readiness checks, included/uploaded data selection, offline/OpenAI modes, result tabs, and JSON download.
- Added an 800-row CC0 synthetic call-center dataset and verified its published SHA-256 checksum.
- Added a command-line end-to-end demo and offline execution mode.
- Added unit, orchestration, safety, and Streamlit interaction tests.
- Added hard API safeguards: three calls maximum per run, no SDK retries, finite timeout, bounded input size, and bounded output tokens.
- Added setup documentation, architecture notes, repository rules, screenshots, and an agent-focused handoff.

### Validation

- `python -m pytest`
- `python -m ruff check .`
- `python -m compileall -q app ui scripts`
- Offline end-to-end run using `handle_seconds`
- Streamlit Test -> Start environment -> Offline run interaction test

### Next work

- Add candidate distribution fitting and fit diagnostics.
- Create versioned evaluation cases for model quality, grounding, latency, and cost.
- Add persistent sessions and grounded follow-up questions.
- Decide whether the optional FastAPI boundary is needed for deployment.

## 2026-11-24 - Three-developer execution plan

### Added

- Added `docs/TEAM_EXECUTION_PLAN.md` to coordinate three agent owners while requiring shared review and cross-agent contributions.
- Assigned primary ownership for the Data Analyst, Interpreter and Simulation Input, and Output and Grounding agents.
- Defined recommendations for deterministic distribution fitting, model-quality and cost evaluation, final report structure, graph visualizations, shared schemas, pull-request review, and scope control.
- Added a three-sprint schedule, evaluation scorecard, and core definition of done.

### Validation

- Confirmed local `main` matches `origin/main` before authoring.
- Reviewed the current schemas, orchestration, analysis, UI, tests, proposal, project requirements, TA feedback, checkpoint guidance, and project-design lecture.
- `python -m pytest`
- `python -m ruff check .`

### Next work

- Team reviews and assigns names to each agent-owner role.
- Agree on stage-specific Pydantic schemas before beginning parallel implementation.
- Start Sprint 1 with deterministic distribution fitting, chart data, and offline final-report output.

## 2026-11-30 - AI assistance log and documentation consolidation

### Added

- Added `docs/AI_LOG.md` to record material AI-assisted development, decisions influenced, affected files, verification, human follow-up, and product API usage.
- Backfilled concise entries for the repository skeleton, team execution plan, and logging consolidation without inventing unavailable token or cost data.
- Updated `AGENTS.md` so future agents must read and maintain both the development and AI logs.
- Clarified that development-assistant usage and paid product OpenAI API calls must be recorded separately.

### Removed

- Removed the redundant untracked `Documentation/AI_Logs` placeholder after verifying that it contained no files.

### Validation

- Verified the redundant directory resolved inside the repository and contained only one empty subdirectory.
- `python -m pytest`
- `python -m ruff check .`

### Next work

- Add an AI log entry in the same change whenever an assistant materially contributes to project work.
- Record live product API usage only when a developer manually initiates a bounded run.

## 2026-11-30 - Deterministic distribution analysis and GUI redesign

### Added

- Added deterministic exponential, gamma, lognormal, and Weibull fitting with AIC ranking, delta AIC, and Kolmogorov-Smirnov diagnostics in `app/analysis`.
- Added typed histogram, density, cumulative distribution, empirical cumulative distribution, and box-plot data to the pipeline result.
- Added an Altair-based visualization workspace with executive, distribution-fit, data-quality, agent-review, and technical-detail views.
- Added clearer evidence qualification, missing-input callouts, responsive metric cards, chart descriptions, and an offline-first workflow.
- Added distribution-analysis tests and refreshed the documented GUI screenshots.

### Validation

- `python -m pytest` (11 passed)
- `python -m ruff check .`
- `python -m compileall -q app ui scripts`
- `python scripts\\run_e2e_demo.py --offline`
- Headless Streamlit walkthrough and screenshot inspection

### Next work

- Define stage-specific versioned response schemas and evaluation fixtures.
- Add a repeatable model-quality, latency, token, and cost scorecard.
- Add prioritized recommendations to the output agent while preserving evidence traceability.

## 2026-11-30 - Versioned final report contract

### Added

- Added strict, modular `FinalReportV1` models for status, data quality, findings, candidate fit, recommendations, graph captions, evidence references, and grounding decisions.
- Made the third bounded AI call the Output and Grounding Agent and retained a derived legacy critic view during consumer migration.
- Added an Offline report composer that produces the same schema without an API key or product API usage.
- Updated the GUI and JSON export to consume the canonical final report and show prioritized next actions.
- Added `docs/FINAL_REPORT_CONTRACT.md` with team ownership, evidence-reference, versioning, review, and compatibility rules.
- Added validation tests for strict fields and contradictory status/grounding combinations.

### Validation

- `python -m pytest` (14 passed during implementation)
- Confirmed the pipeline still performs at most three AI calls per live run.
- Confirmed Offline mode produces `schema_version: 1.0`.

### Next work

- Define versioned analyst and interpreter schemas with evidence references.
- Add saved final-report evaluation fixtures for ready, needs-information, and blocked cases.
- Remove the legacy critic compatibility field after all consumers migrate to `final_report`.

## 2026-11-30 - Versioned analyst and interpreter reports

### Added

- Added strict `AnalystReportV1` and `InterpreterReportV1` contracts with explicit status, observations, conclusions, limitations, missing inputs, unsupported questions, and next actions.
- Added unique observation and conclusion identifiers so downstream claims have traceable lineage.
- Added deterministic validation that rejects Interpreter conclusions referencing unknown or Analyst-unsafe observations and actions referencing unknown conclusions.
- Updated all three live-compatible stages and the Offline pipeline to produce the same versioned contract shapes while preserving the three-call ceiling.
- Added canonical upstream reports to `PipelineResult`, with temporary `AIStageResult` compatibility views for existing consumers.
- Added technical GUI inspection of both reports and documented responsibilities, failure ownership, and contract evolution.

### Validation

- Added version, strict-schema, status, unsafe-observation, unknown-observation, and pipeline lineage tests.
- Automated tests, Ruff, compilation, and Offline end-to-end validation are required before handoff.

### Next work

- Add reusable evaluation fixtures for ready, limited, needs-information, and blocked cases.
- Resolve evidence field paths against the actual serialized source objects.
- Quarantine AI-generated conclusions and recommendations when final grounding is blocked.

## 2026-12-01 - Local grounded report chatbot

### Added

- Added a read-only **Ask report** interface backed by Docker Model Runner's loopback-only OpenAI-compatible endpoint.
- Added bounded local-chat configuration for timeout, context, question, history, output tokens, model, and endpoint.
- Added structured `ChatAnswer` responses with required citations and deterministic citation-path resolution against evidence and all three versioned reports.
- Added a one-call chat service with SDK retries disabled and no ability to rerun agents or access raw CSV rows.
- Added fake-client safety tests, a manual one-call smoke-test script, setup documentation, `.env.example` settings, and repository rules.
- Enabled Docker Model Runner locally on `127.0.0.1:12434`, installed `ai/qwen3`, and enabled the chatbot in the untracked local `.env`.

### Validation

- Local endpoint verified as listening only on `127.0.0.1`.
- Final manual smoke test returned a schema-valid answer with three resolvable citations.
- Earlier manual attempts failed closed on a finite timeout and an invalid response schema; neither was automatically retried.
- Automated tests use a fake local client and make no model or paid API calls.

### Next work

- Monitor local latency and memory use with the active CUDA-backed llama.cpp runner.
- Add evaluation fixtures for refusal behavior, blocked reports, invalid citations, and prompt-injection attempts.
- Add authenticated private-network access only if the application later needs to run from a different machine.
