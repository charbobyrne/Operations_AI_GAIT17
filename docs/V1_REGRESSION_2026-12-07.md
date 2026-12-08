# V1 full regression, 2026-12-07

Freeze check V1: the whole product, run end to end on the final code and default model
(gpt-6.2-sol). V2 (fresh-clone rehearsal) is deferred; V3 (docs current) follows this check.

## What was run

| Check | How | Result |
| --- | --- | --- |
| Unit and GUI tests | `python -m pytest` (offline, fake clients) | 291 passed |
| Lint | `python -m ruff check .` | clean |
| Evaluation set, offline | `scripts/run_evaluation_case.py --case ID` for each case | 8 of 8 pass |
| 13 scenarios, offline | `scripts/run_e2e_demo.py ... --offline --confirm-exclusions` | all complete |
| 13 scenarios, live | the same arguments plus `--column-review`; one run per command | 13 of 13 pass |
| Browser walkthrough | the Streamlit UI, OpenAI mode, included call-center sample | pass after one fix |

The scenarios are the included call-center sample and the 12 files in
`sample_data/test_scenarios/`, with each scenario's arrival rate and resource count.

## Live scenario runs (AI 1, AI 2 and AI 3 on one client)

A run passes when all of these hold:

- its status and its statistics match the offline run exactly;
- the evaluation scorecard passes;
- grounding passes;
- no AI text is withheld;
- it makes exactly three calls (`data_analyst`, `interpreter`, `critic`);
- there are no grounding flags.

| Scenario | Status | Critic | AI 1 duration column |
| --- | --- | --- | --- |
| call-center sample | needs more information | revise (1) | kept |
| call log, clock text | ready for simulation input | pass | column right; unit "unknown", set to seconds |
| changeover minimum | ready | pass | kept |
| clinic milliseconds | ready | pass | kept |
| drive-thru overloaded | ready | pass | kept |
| ER triage | ready | pass | kept |
| European semicolon | needs more information | pass | kept |
| IT tickets messy | needs more information | revise (1) | kept |
| kitchen lunch peak | ready | revise (1) | kept |
| loan review hours | needs more information | pass | kept |
| machine cycle seconds | ready | pass | kept |
| teller whole minutes | ready | pass | kept |
| warehouse bimodal | needs more information | pass | kept |

- All 13 pass. No run removed text or raised a grounding flag.
- Total: 84,992 input and 10,166 output tokens, **$0.27**.

### Findings

- **AI 1 got the duration column right in 13 of 13 runs** and the unit in 12 of 13.
  - For durations written as HH:MM:SS text, it reported the unit as "unknown". That is reasonable: the unit is a conversion choice, and the user set it.
  - The report records both what AI 1 suggested and what the user kept.
- **ER triage:** AI 1 did not suggest `triage_nurse` as the resource column. The scenario supplies the resource count, so the run was not affected.
- **The three Critic cautions are valid,** and each was added to the report as a caution:
  - call center: the minimum handle time;
  - IT tickets: queue growth assumes a ticket occupies a resource for its whole resolution time;
  - kitchen: what the noon percentage means.

## Browser walkthrough

Steps, in the real UI in OpenAI mode on the included sample:

1. Start the workspace.
2. Approve and run the AI 1 review.
3. Apply its suggestions (arrival rate 1.28 per hour, 30 resources).
4. Confirm the unit and the exclusions.
5. Approve the token allowance.
6. Run.

Results:

- **Run:** three calls on gpt-6.2-sol, 8,499 tokens, about $0.023.
  - Every stage completed and grounding passed.
  - The run was ready for simulation input, with the simulation input `LOGN(217.2, 102.1)`.
  - The approval box for the column review cleared itself after the review, so a second review needs a new approval.
- **Defect found and fixed:**
  - The review panel says "The report records what AI 1 suggested and what you kept", but the page never showed the data-quality summary that carries that note. It was visible only in the JSON download.
  - The Data quality view now shows the summary above the validation chart. The P3 UI test asserts that the page shows it.

## Product API usage

- 13 live scenario runs: about $0.27.
- One UI run: about $0.023.
- All on gpt-6.2-sol, three calls per run, no retries.
