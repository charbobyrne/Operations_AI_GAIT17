# Project assessment: the industrial engineer's view (2026-12-07)

This assessment steps back from fine-tuning. It asks four questions:
- what the software is for;
- whether an industrial engineer (IE) would find it useful;
- what the engineer still has to do;
- whether the project needs more features or only refinement.

Sources:
- the revised proposal (`sources/GAIT_Team_17_Project_Proposal_Revised.pdf`);
- the course proposal brief and GA1 brief (`sources/`);
- the TA feedback (`sources/Feedback_From_TA.txt`);
- the code on `main` at `14e379d`.

## 1. What the software is for

**It turns a column of observed process times into a defensible service-time input for a simulation or capacity study, and it says plainly what is still missing before that input can be trusted.**

In simulation terms, this is *input modeling*: the step before building a model in Arena, Simio, AnyLogic or SimPy. It is the same job as Arena's Input Analyzer, ExpertFit or Stat::Fit. The difference is the approach:
- the app checks the data;
- it explains the result in plain language;
- it refuses to claim more than the evidence supports (bottlenecks, staffing, confirmed fits).

## 2. Where it sits in an IE's workflow

| Step in a simulation study | Who does it now |
|---|---|
| 1. Define the question and the system | Engineer |
| 2. Collect time-stamped observations | Engineer |
| 3. Clean the data (blanks, text, negatives, units, outliers) | **App** (validation, unit checks, outlier count) |
| 4. Fit and compare service-time distributions | **App** (4 candidates, AIC rank, KS test, ECDF and density charts) |
| 5. Estimate arrivals and resources | **App, partly:** an average rate and a count of distinct IDs, both with caveats. No interarrival distribution and no time-of-day pattern. |
| 6. Quick capacity check | **App:** offered utilization, and overload above 100% |
| 7. Build the simulation model | Engineer |
| 8. Verify and validate the model | Engineer |
| 9. Run experiments and compare scenarios | Engineer |
| 10. Decide and act | Engineer (the app never acts) |

**It is not a one-stop shop, and it should not try to be.** The proposal lists full simulation, optimization, Excel input and process discovery as optional extensions. The app covers steps 3 to 6, which is about the first third of a study and the part most often done badly. The engineer still:
- builds the model;
- supplies or checks the arrival process;
- validates the model against reality;
- runs the experiments.

## 3. Is it useful to an IE? Yes, with one gap that matters

**What an IE gets today that a spreadsheet or Input Analyzer does not:**
- Validation with reasons: blank, non-numeric, non-positive and infinite values, a 20% exclusion limit, and units that look wrong (for example milliseconds read as seconds).
- An honest fit verdict. The goodness-of-fit check, the sample size and close AIC rivals all lower the stated support, and the AI cannot overstate it.
- A readiness gate that says exactly what is missing (rows, a fit, units, real inputs) instead of producing a number anyway.
- Utilization and overload stated without invented staffing or waiting-time claims.
- A plain-language explanation for a manager, and grounded follow-up chat.

**The gap: the "simulation input" is not yet usable as one.** The proposal promises "a possible simulation input". Today the report names the leading candidate (for example "Weibull, moderate support"), but:
- **The fitted parameters are never shown in the app.** They appear only in the downloaded JSON, in SciPy form (`shape`, `loc`, `scale`). An IE cannot paste `{'shape': 6.08, 'scale': 48.46}` into Arena. Arena expects `WEIB(48.46, 6.08)`; SimPy code expects a NumPy call.
- **There are only four candidates, all with a minimum fixed at 0.** Real handle times usually have a minimum (no call takes 0 seconds). There is no normal, triangular or uniform distribution, and no shifted versions.
- **There is no fallback when nothing fits.** For the bimodal warehouse data, an IE would use an empirical distribution (Arena `CONT`, or resampling). The app correctly says no candidate fits, but offers no usable alternative.
- **Arrivals are a single average rate.** Simulation needs an interarrival distribution (are arrivals Poisson?), and often a rate by hour. The timestamp column needed for this is already found.

Of these, the first is the one that matters for the proposal. The others are improvements an IE would value.

## 4. Proposal against what is built

| Proposal commitment | Status |
|---|---|
| Upload one CSV, one numeric variable | Done (also semicolon and tab exports, and decimal commas) |
| Flag bad values; user confirms units and exclusions | **Partly.** Flags and unit checks are done. Exclusions are automatic and the user is not asked to approve them before the run. |
| Fit plausible service-time distributions with SciPy | Done (4 candidates, AIC, KS, support levels) |
| Explain what arrival or resource data are needed before claiming a bottleneck | Done (missing information, readiness gate, overload caveat, no bottleneck claims) |
| AI 1 Data analyst: columns, quality flags, questions | Done, but **optional and separately approved**. A default OpenAI run makes only 2 calls. |
| AI 2 Interpreter: explanation and a possible simulation input, with assumptions | Explanation done; the **simulation input is a name, not usable parameters** |
| AI 3 Critic: corrections, cautions, removals | Done, with deterministic grounding behind it |
| Dashboard with calculations; grounded follow-up chat | Done (cards, charts, local chat through a second model and provider) |
| Feasibility test: 100 packing times, 2 blanks, 1 negative, 97 analyzed, AI explains without inventing | **Not run as written.** Similar unit tests exist, but not the stated test with a documented result. |
| Measure per-call cost and latency | Done (estimates, usage history, per-run tokens and latency) |
| Responsible use: show uncertainty, human confirms, no automatic action | Done |

## 5. Course and TA requirements

| Requirement | Status |
|---|---|
| At least 3 meaningful AI integrations; different models or providers encouraged | **Met, with a demo risk.** AI 1, AI 2, AI 3 and the local chat (a different model and provider) make 4. But AI 1 is optional, so a demo that skips it shows 2 OpenAI stages. |
| TA: "test out different AI models … wanted output vs the price" | **Not done.** Every live run used gpt-4.1-mini. This was item 3 in the Dec 3 checkpoint and is still open. |
| Written report and video demonstration | To do |
| Records of experiments, design choices, individual contributions, lessons learned | Mostly present: development log, AI log, audit, live checks. Individual contributions need writing up for the report. |

## 6. Verdict: the architecture is complete; finish the deliverable, then fine-tune

The architecture needs no new layers:
- deterministic analysis;
- bounded AI stages with strict contracts;
- code-built reports with grounding;
- a readiness gate;
- an offline mode and cost controls;
- the dashboard and chat.

Adding a simulation engine, queueing formulas or n8n now would add risk without serving the proposal.

But four items are **not** fine-tuning. They are promised deliverables or explicit asks that are still open, and they should come before more prompt tuning:

| Priority | Item | Why | Size |
|---|---|---|---|
| 1 | **Simulation-input card:** the fitted parameters in plain terms (mean, standard deviation, minimum), plus copy-ready expressions for Arena (`WEIB`, `GAMM`, `LOGN`, `EXPO`) and Python/NumPy, each checked by a test that samples match the fit | Makes "a possible simulation input" real; the single biggest gain in usefulness for an IE | medium |
| 2 | **Model comparison** (TA feedback): run the saved evaluation cases on gpt-4.1-mini and one cheaper or newer model, and record quality, grounding failures, latency and cost | Explicit TA ask; open since Dec 3. It needs paid runs, which are small and bounded. | small code, a few cents |
| 3 | **Make AI 1 part of the standard OpenAI flow**, or at least the demo path | The three-stage story in the proposal and the demo | small |
| 4 | **Run the proposal's feasibility test exactly as written** and record the result | The proposal says "no test results are claimed yet"; the report needs one | small |

Worth doing if time allows (high value for an IE, moderate size):
- an empirical-distribution fallback when no candidate passes the fit check;
- an interarrival-time fit from the timestamp column (it reuses the same fitting code);
- an explicit "confirm exclusions" step before the run, to match the proposal's wording.

Defer or drop:
- discrete-event simulation;
- M/M/c or waiting-time formulas;
- Excel upload;
- n8n;
- more prompt tuning beyond what the evaluation set shows.

After items 1 to 4, the remaining work is fine-tuning, the written report and the video.

## 7. Completion plan

The order matters. Product changes come first, because they change the screenshots, the report and the video. The model comparison uses the final prompts. A full regression run then freezes the product before the write-up.

### Phase 1: finish what the proposal promised (product)

| # | Item | Source of the requirement | Done when | Size |
|---|---|---|---|---|
| P1 | **Simulation-input card** | Proposal: "a possible simulation input" | The leading fit and runner-up show plain parameters (mean, standard deviation, minimum) and copy-ready Arena and NumPy expressions. A test checks that samples from each expression match the fit. The AI may cite the card but never writes numbers into it. | medium |
| P2 | **Confirm exclusions before the run** | Proposal: "asks the user to confirm units and exclusions"; "analyze 97 valid values after user approval" | Before the run, the user sees the exclusion counts and the unit, and must tick a confirmation. The report records that the user confirmed. | small |
| P3 | **AI 1 in the standard OpenAI flow** | Proposal workflow diagram (AI 1, then human review); course: 3 meaningful integrations | An OpenAI run starts with the column review, followed by human review, then AI 2 and AI 3. The cost estimate and approval cover all three calls, within the limit of 3 calls per run. | small |
| P4 | **The proposal's feasibility test, as written** | Proposal: "No test results are claimed yet" | A 100-row packing-time CSV with 2 blanks and 1 negative is added. A test checks that 97 are analyzed. One live run is recorded, with a pass or fail verdict against the proposal's criteria. | small |

### Phase 2: answer the TA

| # | Item | Done when | Size |
|---|---|---|---|
| T1 | **Model comparison** ("test out different AI models … wanted output vs the price") | The saved evaluation cases and 3 to 4 test scenarios run on gpt-4.1-mini and one other model, and the results are recorded: grounding failures, evaluation score, removed claims, latency, tokens and cost. The chosen configuration is justified in a doc. The paid runs are bounded and started by hand, for a few cents. | small code, ~$0.05 |

### Phase 3: optional value for an IE (only if time allows)

| # | Item | Why |
|---|---|---|
| O1 | Empirical-distribution fallback when no candidate passes the fit check | Bimodal data (warehouse) then still gets a usable simulation input |
| O2 | Interarrival-time fit from the timestamp column | Simulation needs an arrival distribution, not only a rate; it reuses the fitting code |
| O3 | More candidates (normal, triangular) or shifted fits | Real durations have a minimum above zero |

### Phase 4: freeze and verify

| # | Item | Done when |
|---|---|---|
| V1 | Full regression | `pytest`, `ruff`, the offline evaluation set, one live run per scenario, and a browser walkthrough of the whole flow all pass |
| V2 | Fresh-clone rehearsal | Skipped on 2026-12-08 by the developer's decision: not needed for the deliverables |
| V3 | Docs current | README steps and screenshots match the final UI, and the architecture and stage docs match the code |

### Phase 5: course deliverables

The final-project instructions arrived on 2026-12-08 (`GAIT-Final-Project_F26.pdf`). They add
format and deadlines to the proposal, which stays the specification of the product. Three AI
integrations are required; connected stages on the same model qualify, and other models or
providers are encouraged (AI 1 to AI 3 on OpenAI, plus the local report chat on Docker Model Runner).

| # | Item | Due | Requirements from the instructions |
|---|---|---|---|
| D1 | **Final instructions** | done | Received 2026-12-08; summarized here |
| D3 | **Video pitch** (MP4, 16:9) | **Sun 12/13, 11:59pm** | 4 to 5 minutes, never over 5. Pitch it like a product: (1) the problem, (2) what it does, recorded as it happens (voiceover helps), (3) briefly how it works and how the AI integrations fit together. It is also the group's final presentation |
| D5 | **Final showcase** | **Tue 12/15, 8-10pm, 1505 SC** | The videos play back to back; every member must attend (it counts as the final exam). The TA check-in is not in the instructions |
| D2 | **Written report** (PDF) | **Fri 12/18, 4:59pm** | One ICON submission with the code ZIP. No template or page minimum; "tell a story". Must cover: project name and members; background and motivation; system or workflow diagram; the AI tools and models used and why; the development workflow, including AI coding agents; the "glue"; member contributions; issues and lessons; changes since the proposal and TA check-ins; ethics and the human landscape; how the pace of GAIT progress affects the project and what would differ in 1 to 3 years |
| D4 | **Code ZIP** | **Fri 12/18, 4:59pm** | One ZIP with a short README: what the project does, setup, which AI services and keys it needs, and the start command. No API keys, `.env`, `.venv`, or large generated outputs. Build it from tracked files (`git archive`) and leave out `sources/` (course PDFs, ~38 MB) |

Gaps found against these requirements:

- The README opens with setup and never says what the project does.
- Member contributions are not written up; the git history shows one committer.
- The report needs a system diagram; the docs have none in image form.
- The T1 model comparison (gpt-4.1-mini shuts down 2027-01-14) is direct material for the
  "pace of progress" question.

### Not planned (state this in the report)

- full discrete-event simulation;
- queueing or waiting-time formulas;
- Excel upload;
- process discovery;
- optimization;
- n8n orchestration.

All are listed as optional extensions in the proposal. Persistence beyond the session is covered by the JSON report download.

## 8. The proposal as the rubric

The syllabus (Fall 2026) weights the Class Project at 30%, "developed through proposals, checkpoints, and a final showcase". The individual Digital Lab Notebook is a separate 20%. No project rubric has been published, and the approved proposal is the only written specification. The team therefore treats every commitment in the revised proposal as a rubric line. The export zip contained only the GA1 and proposal briefs, which are already in `sources/`.

| Proposal sentence (paraphrased) | Plan item | Status |
|---|---|---|
| Web app for students and operations teams exploring process data | — | Done (Streamlit) |
| Flags bad values | — | Done |
| Asks the user to confirm units and exclusions; analyze the valid values "after user approval" | P2 | Done: the user ticks a confirmation of the unit and the excluded rows before any run, and the report records it |
| Fits plausible service-time distributions (Python, SciPy) | — | Done |
| Explains what arrival or resource data are needed before claiming a bottleneck | — | Done |
| Dashboard shows the calculations and supports grounded follow-up questions | — | Done |
| AI 1: column meanings, quality flags, questions for the user | P3 | Done: step 1 of every OpenAI run; skipping it must be chosen explicitly |
| AI 2: plain-language explanation and a possible simulation input, with assumptions labeled | P1 | Done: explanation, plus the code-built simulation-input card (Arena and NumPy expressions) |
| AI 3: corrections, cautions, unsupported claims removed before display | — | Done |
| Model selection considers answer quality, cost and response time | T1 | Done: 7 models compared; gpt-6.2-sol chosen (T1 doc and chart) |
| Direct API calls first; consider n8n if it justifies its setup | D2 | Report the decision: direct calls kept, with the reasons (bounded calls, tests, no extra service) |
| Retain user choices and computed results for grounded chat | — | Done (session state, read-only chat over the report) |
| Feasibility test: 100 packing times, 2 blanks, 1 negative, 97 analyzed after approval; AI 2 invents no arrivals or bottlenecks; AI 3 catches unsupported claims; **the team checks the numbers independently**; disagreement or an unsupported final claim means failure | P4 | Done: C1-C7 pass on every run, on gpt-4.1-mini and gpt-6.2-sol; independent recomputation 11/11 (`scripts/check_feasibility_numbers.py`) |
| Measure per-call cost and latency; limit the data sent; send computed summaries, not the raw CSV | — | Done |
| Semester core: one CSV and one numeric variable, quality flags, statistics, distribution comparison, three AI stages, a simulation-input suggestion, a dashboard, grounded chat | P1, P3 | Done |
| Plots, user review | P2 | Done |
| Test edge cases | V1 | Done: 13 scenarios and the evaluation set, offline and live (V1 doc) |
| Document contributions | D4 | Open |
| Use TA feedback to refine scope | T1 | Done (the model comparison answers it); show it at D5 |
| Prepare the demonstration | D3 | Open: a **final showcase** (syllabus) plus the written report and video (proposal brief) |
| Show evidence and uncertainty; a person confirms; no automatic changes | P2 | Done |
| Start with synthetic or permissioned data; check provider data terms before using operational records | D2 | Synthetic data only (sources recorded). State the provider data-terms check in the report. |
| Optional: full simulation, Excel upload, process discovery, optimization | — | Not planned; say so in the report |

**Status on 2026-12-08:** every product line above is done (P1 to P4, T1, V1, V3). V2 skipped by decision. Open: the video (due 12/13), the showcase (12/15), the report and code ZIP (12/18), and the optional O1 to O3.

With this framing, P1 to P4 and T1 are the only product work the rubric requires. O1 to O3 are optional. Everything else is verification and the deliverables (V1 to V3, D1 to D5). D3 is now the final showcase, with the report and video.
