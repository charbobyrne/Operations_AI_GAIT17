# Operations AI assisted development log

This log records material AI assistance used to develop the repository. It complements `DEVELOPMENT_LOG.md`:

- `DEVELOPMENT_LOG.md` records what changed in the project.
- `AI_LOG.md` records how AI assisted, which decisions it influenced, how the work was checked, and whether the product's OpenAI API was called.

Do not include API keys, secrets, sensitive data, verbatim private prompts, or hidden reasoning. Summarize the useful context and outcome instead. Development-assistant usage is not the same as running the project's paid OpenAI pipeline.

## Entry template

```text
## YYYY-MM-DD - Short task title

- Assistant or tool:
- Objective:
- AI contribution:
- Decisions influenced:
- Files affected:
- Verification:
- Product OpenAI API usage:
- Human follow-up:
```

## 2026-11-17 - Repository skeleton and test environment

- **Assistant or tool:** OpenAI Codex development agent; web research for public sample data and official OpenAI structured-output guidance.
- **Objective:** Establish a scalable Python foundation, guided Streamlit test interface, sample dataset, and bounded three-stage AI pipeline.
- **AI contribution:** Reviewed project sources; proposed the modular architecture; implemented data, analysis, AI, orchestration, API, UI, test, documentation, and sample-data components; generated and verified interface screenshots.
- **Decisions influenced:** Separate deterministic calculations from AI interpretation; use typed evidence and structured outputs; retain analyst, interpreter, and critic stages; provide offline testing; cap API calls and disable automatic retries.
- **Files affected:** Initial `app/`, `ui/`, `tests/`, `scripts/`, `sample_data/`, README, architecture, handoff, screenshots, and repository rules.
- **Verification:** Unit tests, Ruff, compilation, Streamlit interaction testing, checksum verification, and an offline end-to-end run.
- **Product OpenAI API usage:** None during automated development or validation. The project client was implemented, but tests and demonstrations used offline or fake clients.
- **Human follow-up:** Each developer must supply a private local API key and manually initiate any live smoke test.

## 2026-11-24 - Team execution and agent ownership plan

- **Assistant or tool:** OpenAI Codex development agent; local PDF and text review of the proposal, project requirements, lecture material, checkpoint guidance, and TA feedback.
- **Objective:** Create a practical plan for three developers who each manage an agent while contributing across the full pipeline.
- **AI contribution:** Compared the current implementation with project requirements and drafted agent responsibilities, shared contracts, visualization recommendations, evaluation criteria, review rotation, sprint schedule, and definition of done.
- **Decisions influenced:** Charles owns the Output and Grounding Agent; deterministic distribution fitting and graphs precede prompt changes; model comparisons use a repeatable quality, latency, token, and cost rubric; optional simulation work remains deferred until the core passes.
- **Files affected:** `docs/TEAM_EXECUTION_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_LOG.md`, and README links.
- **Verification:** Nine tests, Ruff, Git diff checks, and validation of documentation link targets.
- **Product OpenAI API usage:** None. Source review and repository authoring did not run the product pipeline.
- **Human follow-up:** Assign the remaining named owners and approve the shared Pydantic contracts before parallel implementation.

## 2026-11-30 - Logging consolidation

- **Assistant or tool:** OpenAI Codex development agent.
- **Objective:** Clarify the empty `Documentation/AI_Logs` folder and establish a tracked AI-assistance log alongside the development log.
- **AI contribution:** Inspected both documentation trees and Git tracking; identified that the empty folder was an untracked legacy placeholder; defined separate purposes and mandatory fields for the development and AI logs.
- **Decisions influenced:** Store both active logs under the tracked `docs/` directory; require future agents to update both logs when AI materially assists work; explicitly distinguish development assistance from paid product API calls.
- **Files affected:** `AGENTS.md`, `docs/AI_LOG.md`, and `docs/DEVELOPMENT_LOG.md`.
- **Verification:** Confirmed the redundant directory contained only one empty subdirectory; documentation review and repository checks.
- **Product OpenAI API usage:** None.
- **Human follow-up:** Future entries should be added during the same change that used AI assistance.

## 2026-11-30 - Visualization and analysis workspace upgrade

- **Assistant or tool:** OpenAI Codex development agent; Selenium used only for local visual verification.
- **Objective:** Improve the GUI and add useful, statistically grounded visualizations without delegating calculations to an LLM.
- **AI contribution:** Implemented deterministic distribution fitting and chart-data builders; redesigned the Streamlit workflow and result hierarchy; added Altair charts, typed result models, tests, documentation, and refreshed screenshots.
- **Decisions influenced:** Keep one chart library in the interface; default to Offline mode; present conclusions before diagnostics; qualify fit rankings as candidates rather than proof; keep all statistics in `app/analysis` and expose chart-ready values through orchestration.
- **Files affected:** `app/analysis/distributions.py`, `app/core/models.py`, `app/orchestration/pipeline.py`, `app/ai/stages.py`, `ui/streamlit_app.py`, tests, `pyproject.toml`, README, architecture notes, logs, and screenshots.
- **Verification:** Eleven automated tests, Ruff, compilation, offline end-to-end execution, local Streamlit walkthrough, and screenshot inspection.
- **Product OpenAI API usage:** None. Automated and visual validation used Offline mode and did not spend API credits.
- **Human follow-up:** Review the candidate-fit presentation with the team and define the output agent's prioritized recommendation schema.

## 2026-11-30 - Versioned Output and Grounding contract

- **Assistant or tool:** OpenAI Codex development agent.
- **Objective:** Give all three developers a modular, flexible, and enforceable target for final pipeline output.
- **AI contribution:** Designed and implemented `FinalReportV1`, evidence-reference models, status invariants, prioritized recommendations, graph captions, Offline composition, the third-stage structured-output prompt, compatibility adaptation, UI consumption, tests, and team documentation.
- **Decisions influenced:** Preserve the three-call limit by combining output composition and grounding in the third stage; keep `EvidencePackage` authoritative; require evidence references for material sections; version serialized contracts explicitly; retain a temporary critic adapter for incremental migration.
- **Files affected:** Core report and pipeline models, AI stages, orchestration, Streamlit UI, end-to-end script, tests, README, architecture, contract documentation, and project logs.
- **Verification:** Fourteen tests during implementation, strict-schema rejection tests, status-invariant tests, and Offline pipeline validation.
- **Product OpenAI API usage:** None. All implementation and tests used local or fake clients.
- **Human follow-up:** Team review of field names and status meanings; then define versioned analyst and interpreter contracts and add evaluation fixtures.

## 2026-11-30 - Versioned upstream agent reports

- **Assistant or tool:** OpenAI Codex development agent.
- **Objective:** Distribute grounding responsibility upstream so the Output Agent receives interpretable, traceable Analyst and Interpreter results instead of repairing generic summaries.
- **AI contribution:** Designed and implemented `AnalystReportV1`, `InterpreterReportV1`, observation and conclusion IDs, deterministic lineage validation, live-compatible prompts, Offline composition, compatibility views, tests, UI inspection, and team documentation.
- **Decisions influenced:** Make the Analyst own safe-for-interpretation observations; require the Interpreter to cite those observation IDs; require next actions to cite Interpreter conclusions; validate lineage before the Output Agent call; preserve the three-call safety ceiling and incremental consumer migration.
- **Files affected:** Stage models, lineage validator, AI stages, pipeline models and orchestration, GUI, tests, architecture, README, stage-contract documentation, and project logs.
- **Verification:** Automated schema, lineage, pipeline, lint, compilation, and Offline end-to-end checks; no live model calls.
- **Product OpenAI API usage:** None. Tests use deterministic Offline output or a fake client.
- **Human follow-up:** The Analyst and Interpreter owners should review field names, statuses, and lineage rules before extending prompts or evaluation fixtures.

## 2026-12-01 - Local report chatbot

- **Assistant or tool:** OpenAI Codex development agent; Docker Desktop Model Runner with local `ai/qwen3` for manual verification.
- **Objective:** Add a private, no-per-token-cost chatbot that explains completed reports without rerunning agents or weakening grounding controls.
- **AI contribution:** Designed and implemented the local provider, bounded chat service, structured answer and citation contracts, deterministic citation resolver, Streamlit chat interface, fake-client tests, manual smoke test, Docker setup, configuration, safety rules, and documentation.
- **Decisions influenced:** Keep chat read-only; use typed reports rather than raw CSV rows; require at least one resolvable citation; perform one explicit local call with no retries; bind Model Runner to loopback only; keep local chat separate from the three paid pipeline agents.
- **Files affected:** `app/chat/`, runtime settings, `.env.example`, Streamlit UI, tests, smoke-test script, README, architecture, local-chat documentation, repository rules, and project logs.
- **Verification:** Twenty-two automated tests during implementation; Docker endpoint and model installation checks; three manually initiated local attempts (one finite timeout, one schema rejection, one successful grounded answer). The failures did not trigger automatic retries.
- **Product OpenAI API usage:** None. The successful smoke test and two failed attempts used only the locally installed Qwen model.
- **Human follow-up:** Monitor local latency and memory use; keep port 12434 private and never add public port forwarding.
