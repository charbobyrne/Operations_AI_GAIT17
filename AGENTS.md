# Operations AI repository rules

These rules apply to every developer and coding agent working in this repository.

## Required workflow

1. Read `docs/ARCHITECTURE.md` and the latest entries in `docs/DEVELOPMENT_LOG.md` and `docs/AI_LOG.md` before changing code.
2. Keep deterministic calculations in `app/analysis`; do not ask an LLM to calculate statistics.
3. Keep provider calls inside `app/ai`; UI code must call the orchestration layer.
4. Add or update tests for every behavior change.
5. Run `python -m pytest` and `python -m ruff check .` before committing.
6. Add a concise entry to `docs/DEVELOPMENT_LOG.md` for every meaningful code, architecture, dependency, data, or documentation change. Include the date, summary, tests run, and next work. Never record secrets.
7. Add an entry to `docs/AI_LOG.md` whenever AI materially assists planning, implementation, debugging, review, research, testing, or documentation. Record the assistant or tool, objective, decisions influenced, files affected, verification, and whether the product's OpenAI API was called. Summarize prompts; never record secrets, sensitive data, hidden reasoning, or API keys.

## API key and cost safety

- This project uses personal OpenAI API keys. Keys belong only in the untracked `.env` file.
- Never print, log, commit, transmit, screenshot, or place an API key in a test fixture.
- API mistakes can create substantial monetary loss. Never add an unbounded loop, recursion, automatic retry loop, background poller, or batch fan-out around an API call.
- Keep SDK retries disabled and preserve the hard limits in `app/core/config.py`: at most three calls per run, bounded input size, bounded output tokens, and a finite timeout.
- Do not raise a cost-safety limit without explicit team review and a development-log entry explaining why.
- Unit and GUI tests must use offline mode, mocks, or fake clients. Tests must never spend API credits.
- A live API smoke test must be manually initiated by a developer and must remain a single bounded pipeline run.
- Local report chat must remain read-only and make exactly one bounded local-model call per explicit
  user question. Keep retries disabled; never add automatic agent reruns, recursive chat, background
  polling, or batch fan-out. Automated tests must use a fake local client.
- AI log entries must distinguish development-assistant usage from product OpenAI API calls. If no product API credits were used, state that explicitly.

## Versions and tags

- Version 1 is closed and tagged `v1.0-final`. Its remaining work is the course report, video and
  documentation only; do not change version 1 code for anything else.
- Only developer Charlie may create, move or delete `v1` tags (`v1.0-final` and any `v1.*`).
  Every other developer or agent must not touch them. GitHub enforces this with the
  "Protect v1 tags" ruleset (`refs/tags/v1*`: creation, update and deletion blocked; repository
  admins bypass). Do not edit or remove that ruleset.
- Anyone else joining the project works on a separate portion of it, on their own branch, and
  starts tagging at `v2` and up.
- Never force-push, move or re-create a tag that has been pushed; release a changed version under a
  new tag instead.

## Repository hygiene

- Preserve `.env.example` as the safe template and keep `.env` ignored.
- Do not commit generated reports from `output/`.
- Record the source and license for added datasets.
- Keep changes small enough for another developer to review and understand.
