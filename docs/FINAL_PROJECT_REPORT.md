# Operations AI: Final Project Report

Generative AI Tools (ECE:5230), Fall 2026 · Team 17 · Charles O'Byrne

> **Copy of the course report.** The working draft is the claude.ai doc
> [Operations AI: Final Project Report](https://claude.ai/artifact/PTGMsKXd8opAt9RTfNgXcW); this
> Markdown copy was taken from it on 2026-12-09. If the two differ, the doc is newer. The two
> charts in the doc are linked to their sources below.

## Project and team

**Operations AI** (proposed as the *AI Operations and Simulation Assistant*) turns a CSV of observed process times into a checked, ready-to-paste input for a simulation model. It also says plainly what is still missing before that input can be trusted.

**Team 17:** Charles O'Byrne.

The user uploads a CSV of, for example, call handle times or packing times. Python validates the rows, computes the statistics and fits four candidate distributions. Three connected AI stages then help:

1. **AI 1, Data Analyst:** reads the columns and suggests the duration column, its unit, and where arrival rates and staff counts can be found.
2. **AI 2, Interpreter:** explains the computed results in plain language.
3. **AI 3, Critic:** removes or qualifies anything the evidence does not support.

A person confirms the setup before any analysis runs. The final report is built by code, so the AI can explain the numbers but never invent them. A local model answers follow-up questions about the finished report.

## Background and motivation

Every simulation study of a call center, clinic or warehouse starts with *input modeling*: turning observed task times into a probability distribution the model can sample. It is the step most often done badly, and it is where a bad number quietly spreads into every result downstream.

The raw data is rarely clean. Exports contain blanks, text, negative values, clock strings such as 00:04:31, and durations in milliseconds read as seconds. Tools like Arena's Input Analyzer fit distributions but do not explain them. A manager who reads "Weibull, p = 0.08" learns nothing.

A general chatbot looks like the obvious fix, and it is the wrong one. Asked to analyze a CSV, an LLM will happily compute a mean, invent a bottleneck, or recommend hiring staff from data that says nothing about arrivals. In operations, that error has a cost: a wrong staffing decision, or a simulation built on a distribution nobody checked.

Our design rule follows from this: **code calculates, AI explains, a person confirms.** Python does every calculation. The AI stages do what code cannot do well: read messy column names, explain results to a non-specialist, and check that explanation against the evidence. The user approves the unit, the excluded rows and every paid AI call before anything runs.

## System and workflow

A run passes through three lanes: the person approves, code calculates, and the AI models explain and check. Every number in the final report comes from the code lane.

*Figure: Operations AI workflow · 3 OpenAI calls per run, 1 local chat model. See the diagram in the
report doc, and [ARCHITECTURE.md](ARCHITECTURE.md) and [AI_STAGES.md](AI_STAGES.md) in this repo.*

AI 1, AI 2 and AI 3 share one OpenAI client whose hard limit is three calls per run. If any AI stage fails, the run still finishes: the report shows the explanation written by code, with a warning naming the reason.

## AI tools and models

All three AI stages run on OpenAI's **gpt-6.2-sol**, chosen from seven models. It was the cheapest model that completed every run without its Critic deleting correct text.

*Figure: T1 model comparison, 7 Dec 2026 · 105 runs, $1.53 in total. Source:
[T1_MODEL_COMPARISON_2026-12-07.md](T1_MODEL_COMPARISON_2026-12-07.md), chart in
[T1_MODEL_COMPARISON_CHART.html](T1_MODEL_COMPARISON_CHART.html).*

- **Comparison:** four OpenAI and three Anthropic models ran the same prompts, schemas and limits on five datasets, three rounds each. We wrote the decision rule before the runs.
- **Choice:** the rule picked gpt-6.1-terra as the cheapest qualifier, but its Critic deleted correct text in 3 runs, so we took the next cheapest, gpt-6.2-sol. Claude Opus 5.5 was equally reliable at over three times the price.
- **Settings:** sol runs at reasoning effort "low" through the Responses API, with strict JSON output that matches each stage's schema. One model for all three stages means one client, one call budget and one structured-output behavior to test.
- **Local chat:** Qwen3 (`ai/qwen3`) on Docker Model Runner. It runs on the user's own machine, costs nothing per question, and only reads the finished report.
- **Building the app:** OpenAI Codex and Claude Code (see Development workflow).

## Development workflow

We built the app with AI coding agents working under written rules, and logged every AI-assisted step. The repository holds over 60 entries in each of its two logs: the development log and the AI log.

- **Coding agents:** OpenAI Codex did the early work, from the repository skeleton on 17 November to the local report chat on 1 December. Claude Code (Claude Opus 5.5) did most of the later work: the grounding rules, the evaluation set, cost estimates, the proposal items P1 to P4, the model comparison, the final regression and the recorded demo for the video.
- **Rules first:** `AGENTS.md` sets the rules every developer and agent must follow:
  - calculations stay in `app/analysis`;
  - provider calls stay in `app/ai`;
  - every behavior change needs a test;
  - `pytest` and `ruff` run before each commit;
  - every change gets a development-log entry, and AI help gets an AI-log entry.
- **Cost safety, written as hard limits:** API keys stay in an untracked `.env`. Each run allows at most three calls, 20,000 input characters, 1,000 output tokens and a 60-second timeout, with SDK retries off. Loops, background polling and fan-out around API calls are forbidden.
- **Tests never spend credits:** all 297 automated tests use offline mode or fake clients. Every live run was started by hand, one run per command.
- **Plan, build, verify:** each step was planned against the proposal, built with tests, then checked with a bounded live run before the next step. The project assessment of 7 December turned the proposal into a numbered completion plan (P1 to P4, T1, V1 to V3), and we worked through it in order.

The logs separate what the coding agent did from what the product's own API calls cost. For example, the 13-scenario regression on 7 December cost $0.27 in product API credits.

## The glue

Plain Python ties the AI stages together. Typed contracts carry data between them, and checks in code decide what reaches the user. We used no workflow tool.

| Layer | Tool | What it does |
| --- | --- | --- |
| Interface | Streamlit, Altair | The workspace, the report cards, the charts and the chat dock |
| Orchestration | Python (`app/orchestration/pipeline.py`) | Runs validation, statistics, the three AI stages and report building in a fixed order |
| Calculations | pandas, SciPy | Reads the CSV, validates rows, computes statistics, fits and ranks four distributions, computes utilization |
| Contracts | Pydantic | A strict schema for every AI reply and every report; a reply that fails validation is rejected, never patched |
| Model calls | OpenAI Responses API | Strict JSON output that matches each stage's schema; a shared client caps each run at three calls |
| Report building | Python (`app/core/report_builder.py`) | Builds the final report from computed evidence plus the AI text that survived the Critic |
| Grounding | Python (`app/core/grounding.py`) | Flags numbers not in the evidence, overclaims such as "confirmed distribution", and invented bottlenecks |
| Local chat | Docker Model Runner (`ai/qwen3`) | Answers questions about the finished report through a local, OpenAI-compatible endpoint; every citation is checked before display |
| Cost control | Python (`app/ai/cost.py`) | Estimates each run before approval, then calibrates later estimates from recorded usage |

The proposal left n8n open as an option. We kept direct calls for three reasons:

- **Hard limits in one place:** the three-call limit, token caps and no-retry rule live in one client that tests can check.
- **Testable offline:** a fake client stands in for the model, so 297 tests run without credits.
- **No extra service:** nothing else to host, secure or explain to a user.

## Evaluation and results

The final product passes the proposal's own feasibility test and every regression check on the chosen model, gpt-6.2-sol. A full run with all three AI stages costs about $0.023.

| Check | What it tests | Result |
| --- | --- | --- |
| Feasibility test from the proposal | 100 packing times with 2 blanks and 1 negative; 97 analyzed after approval; no invented arrivals or bottlenecks; the Critic catches planted claims; numbers rechecked outside the app | Passed every criterion on every run. On gpt-4.1-mini it failed the first attempt and passed the second; on gpt-6.2-sol it passed the first attempt. The independent recomputation matched 11 of 11 values |
| Evaluation set | 8 synthetic cases: clean, mixed, all-invalid, constant, sparse, skewed, outlier-heavy | 8 of 8 pass on gpt-6.2-sol |
| 13 test scenarios, live | Messy exports, clock-text durations, milliseconds, semicolon CSVs, an overloaded drive-thru, a bimodal warehouse | 13 of 13 pass: status and statistics identical to the offline run, three calls each, no rejected text; $0.27 in total |
| Model comparison | 7 models from OpenAI and Anthropic, 15 runs each | gpt-6.2-sol chosen (see AI tools and models) |
| Browser walkthrough | The whole OpenAI flow in the real interface | Passed; found and fixed one display gap |
| Automated tests | Offline, with fake model clients | 297 pass |

Two results matter more than the pass counts.

- **The first feasibility attempt failed, and the failure was useful.** Two reports on gpt-4.1-mini described a weakly supported Gamma fit as if it were confirmed: "fitting a Gamma distribution best", and "described by a Gamma distribution". Neither the code's wording check nor the Critic caught it. We extended the check, kept the criteria unchanged, and reran. The failure stays on record.
- **AI 1 picked the right duration column in all 13 scenarios** and the right unit in 12. For clock strings such as 00:04:31, it reported the unit as unknown rather than guessing, and the user set it.

## Group member contributions

Charles O'Byrne designed, built, tested and documented the project, working with AI coding agents. All 44 commits in the repository are his.

- **Product:** the repository and test environment, data validation, statistics and fitting, the three AI stages, the final report and grounding checks, the interface and charts, the simulation-input card, and the local report chat.
- **Safety and cost:** the API limits, the pre-run cost estimate and approval, and usage records.
- **Evaluation:** the proposal's feasibility test, the evaluation set, the 13 test scenarios, the comparison of seven models, and the final regression test.
- **Documentation:** the architecture and stage docs, the development and AI logs, this report, the pitch deck and the video.

## Issues and lessons learned

The hardest problems were not in the statistics. They were in getting a model to say exactly as much as the evidence supports, within a fixed budget.

| Issue | What we did | Lesson |
| --- | --- | --- |
| Live runs kept failing in new ways: cut-off JSON, a timeout, a status that contradicted the data | An audit found the cause: the schemas allowed replies 15 to 20 times longer than the 1,000-token cap. We redesigned so each stage writes a small contract whose largest valid reply fits the cap, and code builds the reports | Bound the output in the schema, not the prompt. A request for "at most four items" is advice; a schema limit is a rule |
| The models overstated a weak fit ("described by a Gamma distribution"), and the Critic let it through | Extended the code's wording check, using the exact failed sentences as tests, and added a shared prompt rule | The final check on wording must be code. An AI Critic catches a lot, not everything |
| One model's Critic deleted correct text, such as a mean of 90.47 because the evidence held 90.4698 | Counted wrong removals as failures in the model comparison | An over-strict checker is a failure too. It hides correct information |
| The grounding check flagged "rather than a confirmed distribution" as an overclaim | Taught the negation check "rather than" and "instead of" | Regex checks need tests built from real model sentences |
| Two providers failed in ways tied to their integration: replies split into two JSON parts (gpt-6-luna), and length limits not enforced (Claude Haiku and Sonnet) | Recorded the causes instead of patching around them, and chose a model that needs no workaround | Switching providers is not free. Each SDK handles structured output differently |
| The AI 1 review note reached only the JSON download, though the interface said the report records it | Found in the final browser walkthrough and fixed the same day | Automated tests check data. Only a walkthrough shows what a user actually sees |
| Recording the demo, the local chat failed with "Invalid JSON": Qwen3 spent about half of its 600-token budget on hidden reasoning and its answer was cut off | Turned Qwen3's reasoning off with its /no_think switch, still in one bounded call, with a test. Answers now take about 7 seconds instead of 16 | A reasoning model's thinking counts against the output cap. Budget for it, or turn it off |

The main lesson: **AI makes a system more useful only when code bounds what it can say and checks what it did say.** Every fix above moved a guarantee out of a prompt and into code.

## Changes since the proposal and TA check-ins

The three AI roles and the workflow are the ones we proposed. What changed is how much each AI stage is trusted to write.

| Area | Proposal | Final product | Why |
| --- | --- | --- | --- |
| AI 1, Data Analyst | Column meanings, quality flags, questions | The same, plus the columns that hold arrival timestamps and staff IDs, from which code computes an arrival rate and a resource count | Simulation needs those two inputs, and the data often contains them |
| AI 2, Interpreter | Explanation and a possible simulation input | Explanation only. The simulation input is a card built by code, with copy-ready Arena and NumPy expressions | A model must never write the numbers an engineer pastes into a simulation |
| AI 3, Critic | Corrections, cautions, removals | The same, applied to a report built by code: it marks items to remove or qualify, and never rewrites the report | Rewriting the whole report overran the output limit (Issues and lessons) |
| Model | One text model; weigh quality, cost and speed | gpt-6.2-sol, chosen from 7 models | The TA asked us to test models for output against price, and our first model, gpt-4.1-mini, shuts down on 14 January 2027 |
| Chat | Grounded follow-up questions | A read-only chat on a local model (Docker Model Runner), whose citations are checked in code | Questions cost no API credits, and the report data stays on the user's machine |
| Human approval | A person confirms units and exclusions | The same, plus approval of each paid AI call against a cost estimate shown before the run | Personal API keys make every call real money |
| Orchestration | Direct calls first, n8n considered | Direct calls only | Reasons in The glue |

The TA's feedback at check-in was one sentence: test different AI models to get the wanted output for the price. It became the model comparison, which turned out to be required anyway: OpenAI is retiring our original model a month after the course ends.

## Ethics and the human role

The people at risk are not the app's users but the workers their decisions affect. An invented bottleneck or a confident fit on bad data can justify cutting staff, speeding up a line, or blaming a team for delays the data never showed.

The design answers this in four ways:

- **The AI may not claim what the data cannot show.** Bottlenecks, staffing changes, causes and capacity verdicts are banned from AI text unless the evidence supports them. Code removes violations before display.
- **A person decides.** The user confirms the unit, the excluded rows and each paid AI call. The app recommends; it never changes operations.
- **Uncertainty is visible.** Each report states the fit's strength, the inputs still missing, and the reason it is or is not ready for simulation.
- **Data stays minimal.** The models receive computed summaries and at most five sample rows, cut to 40 characters a cell, never the raw file. All test data is synthetic. Before real operational records were used, the provider's data terms would need checking against the employer's policies.

This project reflects a wider shift in technical work. AI does not replace the engineer here; it handles the tedious parts, such as reading messy columns and writing a plain explanation for a manager. The judgment stays with a person: whether a fit is good enough, what to simulate, and what to change. The risk is over-trust. A fluent, confident paragraph reads as correct, so the tool has to make its limits as visible as its answers.

## The pace of AI progress

We felt the pace of change inside a single semester. The model we started with, gpt-4.1-mini, will be shut down on 14 January 2027, less than a month after this report is due. Replacing it was not optional.

The comparison also showed that newer does not mean better for a given job:

- The cheapest new model, gpt-6-luna, failed a third of its runs on an integration detail: replies split into two JSON parts.
- A mid-tier model, gpt-6.1-terra, had an over-strict Critic that deleted correct text.
- The model we chose costs about six times more per run than the old one ($0.015 against $0.0026), because it reasons before it answers.

The parts that will last are the ones that do not depend on a model: the code that calculates, the schemas that bound each reply, the checks that reject unsupported text, and the test set that scores any model the same way. Swapping in a new model is a one-line setting followed by a rerun of the same tests. That design choice matters more than the choice of model.

If we built this again in one to three years:

- **Smaller and local:** a local model could likely run all three stages, removing API cost and keeping data on site. The local chat already points that way.
- **Fewer workarounds:** providers are converging on strict structured output. The length-limit and two-part-reply issues we hit may disappear.
- **More of the study:** an agent could go beyond the input to draft the simulation model itself in SimPy or Arena, under the same rule: code calculates, a person confirms.
- **Still needed:** grounding checks and human approval. As models get more fluent, a confident wrong answer becomes harder to spot, not easier.

## Limitations and conclusion

The app covers the first third of a simulation study (clean, fit, check readiness) and stops there by design.

Known limits:

- **Four candidate distributions, all starting at zero.** Real task times usually have a minimum; the app warns how much of each fit falls below the shortest observed time, but offers no shifted fits.
- **No fallback when nothing fits.** For bimodal data, such as the warehouse scenario, the app correctly says no candidate fits, but offers no empirical distribution to use instead.
- **Arrivals are one average rate.** It does not fit the time between arrivals or a rate by hour, and a count of distinct staff IDs is not the number who worked at once. The report says both.
- **Evidence is synthetic.** Every test dataset is generated or public; the app has not been tried on a real operation's records.

Out of scope, as the proposal allowed: full simulation, queueing formulas, Excel upload, process discovery, optimization and n8n.

**Conclusion.** Operations AI delivers what the proposal promised: three connected AI stages, a person confirming the setup, statistics and fits computed in code, a simulation input an engineer can paste, and grounded follow-up chat. It passes the proposal's own feasibility test, a 13-scenario regression and 297 automated tests, at about two cents per full run. The lesson we take from it reaches beyond this app: generative AI is most useful when code decides what is true and the AI explains it.
