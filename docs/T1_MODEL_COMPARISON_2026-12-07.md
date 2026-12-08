# T1: model comparison (criteria written before the runs)

Date: 2026-12-07. Status: complete. 3 rounds, 105 runs, $1.53 in total. Chart: `docs/T1_MODEL_COMPARISON_CHART.html`.

## Why

The app runs the Interpreter (AI 2) and the Critic (AI 3) on gpt-4.1-mini. OpenAI shuts that model
down on 2027-01-14, so the app must move to another model before then. T1 compares the current
model against a cheaper and a stronger tier from OpenAI and from Anthropic, under identical rules.

## Models

| Provider | Model | Tier | Input / output USD per 1M tokens | Reasoning setting |
|---|---|---|---|---|
| OpenAI | gpt-4.1-mini | current baseline | 0.40 / 1.60 | none (no reasoning) |
| OpenAI | gpt-6-luna | low cost, named replacement | 0.10 / 0.50 | effort none |
| OpenAI | gpt-6.1-terra | middle | 1.00 / 5.00 | effort none |
| OpenAI | gpt-6.2-sol | higher | 2.00 / 10.00 | effort low (none is not allowed) |
| Anthropic | claude-haiku-5-5 | low cost | 0.10 / 0.50 | thinking disabled |
| Anthropic | claude-sonnet-5-5 | higher | 2.00 / 10.00 | thinking between_tools (off) |
| Anthropic | claude-opus-5-5 | highest | 4.00 / 20.00 | thinking cannot be disabled; effort low |

The catalog is `app/ai/catalog.py`. Claude calls go through `app/ai/anthropic_client.py`.

## Fixed conditions

- Same prompts, schemas, evidence, grounding code and report builder for every model.
- Same limits for every model: at most 3 calls per run (2 are used), 20,000 input characters,
  1,000 output tokens, 60-second timeout, no retries, no server-side fallback model.
- The 1,000-token cap is not raised for reasoning models. If gpt-6.2-sol or Opus hits it, the
  run stops and that is recorded as a result.
- One manually started run per model per dataset (7 x 5 = 35 runs), each its own command.
- Comparison runs are not added to the cost-calibration history.

## Datasets

| Case | File | Inputs given |
|---|---|---|
| packing | evaluation/datasets/packing_times_feasibility.csv (pack_minutes) | none; exclusions confirmed |
| teller | sample_data/test_scenarios/teller_whole_minutes.csv (service_min) | 28.622/h, 4 resources, derived |
| kitchen | sample_data/test_scenarios/kitchen_lunch_peak.csv (prep_min) | 5.867/h, 3 resources, derived, peak 12:00 at 59/h |
| warehouse | sample_data/test_scenarios/warehouse_picks_bimodal.csv (pick_seconds) | 47.3/h, 6 resources, entered |
| changeover | sample_data/test_scenarios/changeover_minimum_minutes.csv (changeover_min) | 1.4815/h, 3 resources, derived |

## Scoring (code only, `scripts/summarize_model_comparison.py`)

Per run:

1. Completed: both stages returned a valid report (no fallback, no truncation, no refusal).
2. Checks: evidence references resolve, no prohibited claim in model-written text, fit strength
   within what the evidence allows.
3. Flagged wording: grounding warnings the code added about the model's wording (overclaims,
   dismissals, unsupported numbers). Lower is better.
4. Report status and grounding result, compared with the gpt-4.1-mini run on the same dataset.
5. Output tokens, latency and actual cost at the model's list price.

## Decision rule

A model qualifies as the replacement if, across the 5 datasets, it completes all 5 runs, passes
all checks on all 5, has no more flagged wording than gpt-4.1-mini, and gives the same report
status as gpt-4.1-mini on each dataset (or a stricter one that the evidence supports). Among the
models that qualify, the cheapest wins. A tie on cost goes to the model with fewer flagged wordings.

Limits of this test: one run per model per dataset, so it shows failures but cannot estimate
how often they occur; the readable quality of the prose is reviewed by eye and noted, not scored.

## Round 1 results (35 runs, 2026-12-07)

| Model | Completed | All checks pass | Flagged wording | Status matches baseline | Cost for 5 runs | Cost per run |
|---|---|---|---|---|---|---|
| gpt-4.1-mini | 5/5 | 5/5 | 0 | baseline | $0.0128 | $0.0026 |
| gpt-6-luna | 2/5 | 5/5 | 0 | 5/5 | $0.0033 | $0.0007 |
| gpt-6.1-terra | 5/5 | 5/5 | 0 | 5/5 | $0.0331 | $0.0066 |
| gpt-6.2-sol | 5/5 | 5/5 | 0 | 5/5 | $0.0772 | $0.0154 |
| claude-haiku-5-5 | 3/5 | 5/5 | 0 | 5/5 | $0.0066 | $0.0013 |
| claude-sonnet-5-5 | 3/5 | 5/5 | 0 | 5/5 | $0.1076 | $0.0215 |
| claude-opus-5-5 | 5/5 | 5/5 | 0 | 5/5 | $0.2578 | $0.0516 |

"All checks pass" covers the report the user sees. When a stage failed, that report is the
code-built one, so a failed run still passes the checks; "Completed" is the column that separates
the models. Full per-run table: `python scripts/summarize_model_comparison.py` (runs saved in the
untracked `output/t1/`).

### Under the decision rule

Four models qualify: gpt-4.1-mini (the baseline, which is being retired), gpt-6.1-terra,
gpt-6.2-sol and claude-opus-5-5. The rule picks the cheapest, **gpt-6.1-terra**. The review by
eye counts against terra (below): its Critic removed correct statements in 2 of 5 runs. The
recommendation is therefore **gpt-6.2-sol**: the next cheapest qualifier, about 6 times the
current cost per run (about $0.015 instead of $0.0026). Its Critic removed nothing, and its two
cautions (peak demand over the assumed resources; empirical sampling still possible) were valid. Choosing it
over terra departs from the rule as written, and this note records why. The team decides.

### OpenAI notes

- gpt-6-luna returned a reply that did not parse as JSON in 3 of 5 runs (Critic on kitchen and
  warehouse, Interpreter on changeover), each far below the 1,000-token cap (as few as 71 output
  tokens), so not truncation. The app stopped each run safely and showed the code-built report.
  Under the decision rule luna does not qualify. Strict structured output should prevent invalid
  JSON, so the cause may instead be the SDK joining several text parts into one string. The
  clients now report where parsing stopped and how many text parts there were, without quoting
  the reply; one diagnostic luna run would tell the two causes apart.
- gpt-6.1-terra's Critic raised issues on 3 of 5 datasets (1-3 claims removed) where
  gpt-4.1-mini's raised none; gpt-6.2-sol's on 2 of 5. Read by eye, terra's removals were wrong:
  on packing it removed three correct statements that the data are not yet ready for simulation
  (arrival rate and resources are missing), and on warehouse it removed a mean quoted as 90.47
  because the evidence holds 90.4698. Its kitchen caution (peak utilization above 100%) was valid.
  An over-strict Critic deletes correct text, so this counts against terra even though the code
  checks pass.
- gpt-6.2-sol ran at low reasoning effort and finished within the 1,000-token cap on every run
  (at most 633 output tokens across both stages).
- OpenAI total: $0.1264 for 20 runs.

### Claude notes

- Claude Haiku and Sonnet each failed 2 of 5 runs on a length limit: a Critic problem over 160
  characters (Haiku, kitchen and changeover) or an Interpreter conclusion over 200 characters
  (Sonnet, teller and changeover). Pydantic validation caught each overrun and stopped the run.
  The cause is in how the schema reaches the model. OpenAI's strict schema keeps `maxLength` and
  enforces it. The Anthropic SDK's `transform_schema` moves `maxLength` into the field description,
  so for Claude a length limit is advice, not a rule. A Claude adapter for this app would need its
  own length handling. That is a code change and was not attempted inside T1.
- Opus 5.5 cannot switch thinking off. At low effort it stayed under the 1,000-token cap on every
  stage (largest single stage: 694 output tokens), completed 5/5, and its Critic raised no wrong
  removals. It is the most expensive model tested, about 20 times the current cost per run.
- Haiku's Critic added "caution" issues that only praised the report (for example "acceptable, no
  issue required"), which the instructions forbid. They changed no text but add noise.
- Claude runs used about twice as many tokens per run as OpenAI runs (about 9,500 against
  5,000). Most of the gap is input tokens: Claude counts tokens differently, and the schema is
  counted as input. Prices per token alone understate Claude's cost for this app.

### Limits

One run per model per dataset. A model that passed 5 of 5 can still fail later, and gpt-6-luna's
3 failures may come partly from how the SDK joins its text parts (see the OpenAI notes). Before
switching models, the chosen one should go through the full evaluation set and the P4
feasibility test.

## Rounds 2 and 3 (70 more runs, 2026-12-07)

Five runs per model was too few to tell failure rates apart (3/5 has a 95% interval of 23-88%), so
every model ran the same five datasets twice more: 15 runs per model. No client or prompt code
changed between rounds. The only change before round 2 was offline scoring (rounds, rates,
intervals). Rounds 2 and 3 cost $1.04.

| Model | Completed | Rate (95% CI) | Failures | Cost per run | Critic removals |
|---|---|---|---|---|---|
| gpt-4.1-mini | 15/15 | 100% (80-100%) | none | $0.0026 | 1, correct ("four hundred" resources for four) |
| gpt-6-luna | 10/15 | 67% (42-85%) | 5 invalid JSON | $0.0007 | none |
| gpt-6.1-terra | 15/15 | 100% (80-100%) | none | $0.0066 | 5 in 3 runs, all wrong |
| gpt-6.2-sol | 15/15 | 100% (80-100%) | none | $0.0154 | none |
| claude-haiku-5-5 | 11/15 | 73% (48-89%) | 4 length overruns | $0.0012 | 1, debatable |
| claude-sonnet-5-5 | 13/15 | 87% (62-96%) | 2 length overruns | $0.0238 | none |
| claude-opus-5-5 | 15/15 | 100% (80-100%) | none | $0.0520 | none |

What the extra rounds showed:

- **The failures repeat, so they are not noise.** gpt-6-luna failed changeover in all 3 rounds. In
  rounds 2 and 3 it failed twice in 30 runs, against 3 in round 1. Haiku failed 2 runs in each
  round.
- **gpt-6-luna's failures look like an integration issue.** Both failures that carry the new
  diagnostic were replies in two text parts (parsing stopped at character 1,428 of 4,301 and
  1,589 of 3,303). The SDK's `output_text` joins the parts, so two JSON objects become invalid
  JSON. Reading the parts separately might make luna usable. That needs its own test, because
  it is unknown which part the app should keep.
- **terra's wrong removals repeat.** In round 3 it again removed a mean quoted as 90.47 because
  the evidence holds 90.4698.
- **The checker has a gap.** One Haiku teller run was flagged for "confirmed distribution", but
  the sentence said "rather than a confirmed distribution". The negation check knows "not" and
  "never" but not "rather than", so it flagged a correct sentence. The same check runs in the app,
  which showed the user a needless warning.
  Fixed afterwards: "rather than" and "instead of" now count as negations, and the run rescores
  as passing all checks.
- **Recommendation unchanged: gpt-6.2-sol.** It is the only qualifying model below Opus's price
  that completed 15/15 without wrong removals. The four 15/15 models have the same interval
  (80-100%), so these runs cannot rank them on reliability. Cost and Critic behavior decide.

## Decision (2026-12-07)

The developer chose **gpt-6.2-sol** as the app's default for both stages, after reviewing the
results above. It runs at reasoning effort "low" (taken from `app/ai/catalog.py`), inside the
unchanged limits. Default prices in `app/core/config.py` and `.env.example` are $2.00 input and
$10.00 output per million tokens. The cost estimate now calibrates only on runs of the configured
model, so gpt-4.1-mini history no longer adjusts it.

Checks on gpt-6.2-sol after the switch, all passed:

- **Evaluation set:** 8 of 8 cases pass, run with `scripts/run_evaluation_case.py --live`, one case
  per command. `all_invalid` is refused before any AI call, as expected. The 7 paid runs had no
  withheld AI text, no grounding warnings and no Critic removals; cost about $0.094.
- **P4 feasibility test:** C1-C7 pass on all three runs and the planted-claim check, on the first
  attempt; cost about $0.050. See `docs/P4_FEASIBILITY_TEST_2026-12-07.md`.
- **P3 three-call flow:** one live run passed; cost about $0.023.
