# Architecture and team conventions

## Boundaries

- `app/data`: file parsing and column discovery only.
- `app/analysis`: deterministic calculations. It must not import `app/ai`.
- `app/ai`: provider adapters, prompts, and structured AI stages.
- `app/orchestration`: coordinates data, analysis, and AI stages.
- `app/api`: stable HTTP entry points for future clients.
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

## Next implementation milestones

1. Define versioned response schemas and evaluation cases for each AI stage.
2. Add repeatable quality, latency, token, and cost comparisons for supported models.
3. Extend the output schema with prioritized recommendations that remain traceable to evidence.
4. Add persistence for user confirmations and grounded follow-up questions.
5. Evaluate whether the optional FastAPI boundary is needed for deployment.
