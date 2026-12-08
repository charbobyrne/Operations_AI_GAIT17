# Architecture and team conventions

## Boundaries

- `app/data`: file parsing and column discovery only.
- `app/analysis`: deterministic calculations. It must not import `app/ai`.
- `app/ai`: provider adapters, prompts, and structured AI stages. `catalog.py` lists the models
  compared in T1 with their prices and reasoning settings; the app uses OpenAI (`client.py`,
  default `gpt-6.2-sol`), and `anthropic_client.py` exists only for that comparison.
- `app/orchestration`: coordinates data, analysis, and AI stages.
- `app/api`: stable HTTP entry points for future clients.
- `app/chat`: bounded local-model chat and deterministic citation validation over completed reports.
- `app/evaluation`: deterministic scoring of runs against the shared `evaluation/` cases; never calls a model by itself.
- `ui`: presentation and user interaction. Business logic does not belong here.

## Agent ownership

| Agent | Primary owner | Supporting responsibility |
| --- | --- | --- |
| Data Analyst | Developer 1 | Data quality, deterministic fits, evidence fixtures |
| Interpreter and Simulation Input | Developer 2 | Grounded explanation, model quality/cost evaluation |
| Output and Grounding | Charles | Final schema, critic gate, graphs, readable UI output |

Ownership means coordination responsibility, not exclusive access. All developers may improve all agents. Every agent must receive a review and a test contribution from a developer who is not its owner. See [TEAM_EXECUTION_PLAN.md](TEAM_EXECUTION_PLAN.md) for deliverables, review rotation, and schedule.

## Non-negotiable design rules

1. Deterministic values are calculated in Python and never by an LLM.
2. AI stages accept typed evidence instead of unrestricted raw application state.
3. Every model response must be validated against a Pydantic schema.
4. The final output must identify missing operational inputs and unsupported claims.
5. Model name, prompt version, latency, tokens, and estimated cost will be recorded for evaluations.
6. API keys remain in each developer's untracked `.env` file.
7. Local chat is read-only, uses one explicit call per question, and cannot rerun pipeline agents.

## Local report chat

The optional `app/chat` provider connects to Docker Model Runner through its loopback-only
OpenAI-compatible endpoint. The chat context contains typed reports and evidence, not raw CSV rows.
Responses must validate as `ChatAnswer`, and every citation path is resolved deterministically
before display. See [LOCAL_REPORT_CHAT.md](LOCAL_REPORT_CHAT.md) for setup and safety controls.

## AI stages

The three AI stages follow the revised proposal: AI 1 column review, then human review of the
setup, then AI 2 Interpreter and AI 3 Critic. In the app all three use one client, so its limit of
three calls covers the whole run; the report records what AI 1 suggested and what the user kept. Each writes a small bounded contract
(`app/core/ai_contracts.py`), and code builds every report (`app/core/report_builder.py`). A failed
stage falls back to the code-written explanation. See [AI_STAGES.md](AI_STAGES.md).

## Final output contract

`PipelineResult.final_report` is the canonical consumer-facing output and uses the strict,
versioned `FinalReportV1` schema. Code composes it from computed evidence, the Interpreter's draft,
and the Critic's corrections; deterministic grounding makes the final decision. Offline mode produces the same contract. See [FINAL_REPORT_CONTRACT.md](FINAL_REPORT_CONTRACT.md)
for ownership, evidence-reference, compatibility, and versioning rules.

## Upstream agent contracts

`PipelineResult.analyst_report` and `PipelineResult.interpreter_report` are the canonical versioned
upstream outputs. Interpreter conclusions must reference Analyst observation IDs that are marked
safe for interpretation; deterministic lineage validation runs before final report composition.
See [STAGE_REPORT_CONTRACTS.md](STAGE_REPORT_CONTRACTS.md) for responsibilities and failure ownership.

## Next implementation milestones

The current completion status and owner assignments are tracked in
[CHECKPOINT_2026-12-03.md](CHECKPOINT_2026-12-03.md).

1. Extend the shared `evaluation/` cases as agents change (initial set added 2026-12-04).
2. Repeat the T1 model comparison (`scripts/summarize_model_comparison.py`) before changing the
   default model.
3. Keep `app/core/grounding.py` rules reviewed by a non-owner (added 2026-12-04).
4. Add persistence for user confirmations and grounded follow-up questions.
5. Evaluate whether the optional FastAPI boundary is needed for deployment.
