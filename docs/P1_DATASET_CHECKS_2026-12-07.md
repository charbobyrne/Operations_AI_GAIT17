# Dataset checks after P1 (simulation-input card), 2026-12-07

These are manually requested OpenAI runs (gpt-4.1-mini) after adding the simulation-input card:
- the 8 existing scenarios;
- 4 new scenarios built to differ from them.

Each analysis is one bounded run of two calls (Interpreter and Critic), with no retries. Reports are in the untracked `output/` folder, as `p1_<name>.json`. Inputs are derived from each file's timestamp and resource columns, as the column review would derive them, unless noted.

For each run, the notes check:
- whether the code-built simulation input is right for an industrial engineer;
- whether the AI uses it correctly (quotes it exactly, or not at all);
- anything else that may need to change.

## 1. Warehouse picks (bimodal)

- **Run:** `pick_seconds`, derived 47.27/h and 6 pickers. 4,511 input and 432 output tokens, $0.0025.
- **Result:** needs info, because the leading candidate (Lognormal) fails the KS check (p ≈ 0). Utilization is 19.8%. The Critic passed; both of its cautions were dropped as repeats. The score is clean.
- **Simulation input:** one card, `LOGN(88.66, 73.64)`, with the warning "fails the goodness-of-fit check … an empirical distribution … may describe the data better". The failing runner-up is not offered. This is correct.
- **AI:** quoted no expression. Its second recommendation picked up the card's caution: "Consider using an empirical distribution of observed durations". It did not present the data as ready.
- **May need to change:**
  1. **The AI now recommends an empirical distribution that the app cannot provide.** The card warns and points to it, but there is nothing to paste. This makes O1 (an empirical fallback, such as Arena `CONT` or NumPy resampling of the observed values) worth more than "optional": it is the only usable input for mixed-process data.
  2. One AI assumption says the unit needs "no confirmation". This is harmless here, but it is the AI asserting something not in the evidence. It is minor.
  3. Input tokens rose by about 450 per run (the simulation input in the evidence and its observation), adding about $0.0002 per run. This is acceptable.

## 2. Drive-thru (overloaded)

- **Run:** `service_sec`, derived 54.30/h and 2 lanes. 4,536 input and 403 output tokens, $0.0025.
- **Result:** ready, with the overload warning (111.2%). Gamma leads with weak support; Weibull is 1.7 AIC behind. The Critic passed; both cautions were dropped. The score is clean.
- **Simulation input:** two cards, `GAMM(127.7, 1.154)` and the alternative `WEIB(152.1, 1.082)`. Both shapes are close to 1, which suits the exponential-like service the file was built with.
- **AI:** quoted no expression. Its second recommendation was "Use the gamma distribution expressions to model service times cautiously, considering Weibull as alternative". This refers to the card correctly without copying any numbers.
- **May need to change:**
  1. **The leader's caution is generic when the support is weak.** The leader reads only "Leading tested candidate; a ranking is not proof…". The reason it is weak (Weibull within 4 AIC) appears only on the second card. The leader's caution should use the fit-support reason when support is weak.
  2. **"Increase resources or adjust arrival rates before simulating"** is a capacity action, not just an explanation. It follows from a stated fact (above 100%), and the code warning says "Check the inputs, or simulate this as an overloaded system". The prompt could limit overload advice to those two options. This is minor.

## 3. IT tickets (messy)

- **Run:** `resolution_minutes`, derived 3.91/h and 4 teams. 4,666 input and 385 output tokens, $0.0025.
- **Result:** needs info (27.5% excluded). Lognormal leads with moderate support (KS p = 0.45). Utilization is 151.8%, with the overload warning. The Critic passed; both cautions were dropped. The score is clean.
- **Simulation input:** `LOGN(99.16, 151.9)`, plus the alternative `EXPO(93.24)`, 14.8 AIC behind.
- **AI:** quoted no expression, and did not call the data ready. It correctly put "review the 27.5% excluded" first.
- **May need to change:**
  1. **An alternative 14.8 AIC behind is not a real contender.** It passes KS, so it is offered, but AIC differences above about 10 mean essentially no support. Offer the runner-up only within 10 AIC (or within the 4 already used for "close").
  2. **Fitted moments and the data can differ noticeably in heavy tails.** The fitted lognormal has a mean of 99.16 against a data mean of 93.24 (+6%), and a standard deviation of 151.9. An engineer should see that gap. The card could show the data's mean and standard deviation next to the fitted ones.
  3. "Lognormal distribution is the **best candidate** model" is not flagged; only "best fit" is. It is milder, and the next sentence says "not confirmed". This can stay as it is, but it is a candidate for the wording patterns.

## 4. ER triage

- **Run:** `treat_min`, derived 5.44/h and 8 nurses. 4,489 input and 413 output tokens, $0.0025.
- **Result:** ready, at 49.7% utilization. Gamma leads with moderate support (KS p = 0.47). The Critic passed; both cautions were dropped. The score is clean. This is the best "ready" demonstration case.
- **Simulation input:** `GAMM(16.93, 2.585)` and `rng.gamma(2.585, 16.93)`, plus the alternative `WEIB(49.27, 1.713)` at 10.0 AIC behind.
- **AI:** the summary says "code-ready simulation inputs provided". The first recommendation reads "Use the Gamma distribution with parameters shape 2.585 and scale 16.93 … as provided". The numbers match the card exactly, and the names make the order unambiguous. It restated parameters rather than quoting the expression, which the prompt allows, but this is where a transposition could slip in.
- **May need to change:**
  1. **The AI's simulation numbers are not checked by code.** Grounding resolves references, but it does not compare numbers. A small deterministic check could flag any shape, scale, mean or Arena/NumPy number in AI text that does not appear in `simulation_inputs`. This would protect the one place where the AI handles parameters.
  2. **An assumption says the parameters "provide a suitable simulation approximation".** "Suitable" is a judgement the evidence does not make (moderate support only). This is mild; the fit-wording patterns could include "suitable" or "adequate" next to fit or distribution words.
  3. The alternative sits exactly at 10.0 AIC behind. This supports a 10-AIC cut-off for alternatives (see IT tickets, item 1).

## 5. Machine cycles

- **Run:** `cycle_s`, derived 278.3/h and 4 stations. 4,280 input and 401 output tokens, $0.0024.
- **Result:** ready, at 86.9% utilization. Weibull leads with moderate support (KS p = 0.34). The Critic passed; both cautions were dropped. The score is clean.
- **Simulation input:** one card, `WEIB(48.46, 6.081)` and `48.46 * rng.weibull(6.081)`. The failing Gamma runner-up is correctly not offered. The fitted mean (44.99 s) matches the data mean (44.97 s).
- **AI:** "Use the provided Weibull simulation input code cautiously". This refers to the card without restating its numbers.
- **May need to change:**
  1. Nothing in P1. A shape of 6.08 is an almost-symmetric cycle time. Some engineers would prefer a normal or triangular input here, which the app does not test (O3, optional).
  2. An assumption says the inputs are "accurately derived". That asserts an accuracy the evidence does not claim; the code caveat says the opposite ("neither is directly measured"). This is minor wording.
  3. The 12 zero readings are excluded and reported in data quality, but the AI does not mention them. At 1.2% this is acceptable, as before.

## 6. Loan reviews (24 rows)

- **Run:** `review_hours`, derived 0.66/h and 3 underwriters. 4,698 input and 318 output tokens, $0.0024.
- **Result:** needs info: "at least 30 valid durations (only 24 available; 6 more needed)". Utilization is 141.9%, with the overload warning. Lognormal leads with weak support. The Critic passed, with one caution kept. The score is clean.
- **Simulation input:** `LOGN(6.448, 3.333)` and the alternative `GAMM(1.473, 4.379)` (1.0 AIC behind). Both are marked "Fitted on only 24 values; treat as provisional." This is correct.
- **AI:** "Collect … at least 6 more duration observations". The number now comes from the blocker, confirming fix C live. It quoted no expression.
- **May need to change:**
  1. **Both AI stages invented doubt about the unit.** An assumption and a Critic caution say the hours unit is "assumed … utilization is provisional until confirmed". Nothing in the evidence questions the unit: a 6.4-hour mean is plausible for loan reviews, and no unit blocker fired. The shared rule could say: "Do not question the duration unit unless missing_information asks to confirm it."
  2. There was only one recommendation, which is fine for a needs-info case.

## 7. Clinic visits, now read as milliseconds

The two earlier clinic runs read the data as seconds on purpose. Milliseconds is now a supported unit, so this run uses the correct one.

- **Run:** `duration_ms` in milliseconds, derived 8.45/h and 3 rooms. 4,525 input and 427 output tokens, $0.0025.
- **Result:** ready, at 77.3% utilization. Lognormal leads with moderate support (KS p = 0.90). The Critic passed; both cautions were dropped. The score is clean. Before G this file could only be "needs info".
- **Simulation input:** `LOGN(987800, 338700)` and `rng.lognormal(13.75, 0.3334)`, plus the alternative `GAMM(108300, 9.123)` (6.8 AIC behind).
- **AI:** quoted `LOGN(987800, 338700)` **exactly**, as the prompt allows. The summary says the inputs are "ready since no critical data is missing", which is correct.
- **May need to change:**
  1. **The expressions are in milliseconds, but simulation models rarely are.** `LOGN(987800, 338700)` is correct, but an engineer modeling in minutes must convert it by hand, and a conversion mistake would be silent. The card could add a "model time unit" choice (seconds, minutes or hours) that rescales the expressions in code. Scaling is exact for all four families: multiply the scale, mean and standard deviation, or add ln(factor) to the lognormal log-mean.
  2. An assumption says the derived inputs are "accurate enough". This is the same unsupported accuracy wording as in machine cycles, item 2.

## 8. European semicolon export (Quick fill 60/5)

- **Run:** `minutes` with example inputs. 4,546 input and 383 output tokens, $0.0025.
- **Result:** needs info (example inputs), at 207.4% utilization with the overload warning. Weibull leads with weak support; Gamma is 0.8 AIC behind. The Critic passed; both cautions were dropped. **One evaluation failure:** fit wording.
- **Simulation input:** `WEIB(11.74, 2.104)` and the alternative `GAMM(2.946, 3.52)`. They are shown for review only, because the run is not ready.
- **AI:**
  - The summary says "The service duration data **fits a Weibull distribution best**", and a rationale says "Weibull distribution **fits data best**".
  - Code caught the first and added the warning "Fit wording overstates the evidence". The scorer also flags it. The Critic did not catch it and passed.
  - "Fits data best" was not caught, because it has the word order the other way round.
- **May need to change:**
  1. **The Critic missed a fit overclaim that code caught.** The deterministic check is the real safeguard, as the audit expected. This is worth stating in the report and in the model comparison (T1): does another model's Critic catch it?
  2. **"Fits (the) data best" and "fits … best" are not in the patterns.** Add a pattern for `fit(s|ted)? … best` within a few words, negation-aware.
  3. **Example inputs still lead to "overload at current example staffing".** This is worded correctly as "example", so no change is needed.

---

# New scenarios

Four new files, built by `scripts/build_test_scenarios.py` with a second seed (the first eight are unchanged). Each has a trait none of the others have:

| File | Rows | What is different |
|---|---|---|
| `changeover_minimum_minutes.csv` | 240 | A hard 25-minute minimum plus a gamma tail (25 + Gamma(2, 6)). Real setups cannot be shorter than the minimum. |
| `call_log_clock_text.csv` | 500 | Talk time stored as `HH:MM:SS` text, the usual phone-system export, with a numeric wrap-up column beside it |
| `teller_whole_minutes.csv` | 800 | Service recorded in whole minutes only (1, 2, 3, …), so the data have heavy ties |
| `kitchen_lunch_peak.csv` | 1,890 | 14 days, 10 open hours a day. Arrivals are 8/h, except 60/h from 12:00 to 13:00. Prep times are steady. |

## 9. Line changeovers (hard minimum)

- **Run:** `changeover_min`, derived 1.48/h and 3 lines. 4,514 input and 370 output tokens, $0.0024.
- **Result:** ready, at 31.1% utilization. Lognormal leads with moderate support (KS p = 0.135); Gamma is 11.9 AIC behind; Weibull and Exponential fail. The Critic passed; both cautions were dropped. The score is clean.
- **Simulation input:** `LOGN(37.8, 8.175)`. The fitted mean matches the data (37.8 against 37.84).
- **AI:** "Use the lognormal distribution parameters for simulation input as specified". This refers to the card without restating its numbers.
- **May need to change:**
  1. **The recommended input breaks a physical minimum, and nothing warns about it.** The data never go below 25.3 minutes, but the fitted lognormal puts **3.4% of simulated changeovers below 25 minutes** (0.1% below 19 minutes). The KS test passes, because it is insensitive in the tails. An engineer would model this as `25 + GAMM(6, 2)`. This is the strongest evidence for shifted (location) fits (O3), or at least a code warning when the fitted distribution puts noticeable probability (for example more than 1%) below the observed minimum.
  2. "Moderate support for a lognormal distribution **as the process model**" comes close to presenting the candidate as the process. It is not caught, but it is mild.
  3. The assumption "derived inputs **accurately represent** operational conditions" is the third run with this unsupported accuracy wording. The prompt should say that derived inputs are estimates, never "accurate".

## 10. Call log with HH:MM:SS talk time

- **Pre-run check:** the app offers only `call_id` and `wrap_seconds` as numeric columns, and selects **`wrap_seconds`** by default. `talk_time` (for example `00:02:53`) is text, so it cannot be selected. Run from the script, it stops with "The selected column has no positive numeric values" before any API call, so it cost nothing.
- **Run (what the app would do):** `wrap_seconds`, derived 39.8/h and 12 agents. 4,452 input and 412 output tokens, $0.0024.
- **Result:** **ready**, at 2.7% utilization. Gamma leads with moderate support. The Critic passed. **One evaluation failure:** "best fit".
- **Simulation input:** `GAMM(9.128, 3.204)` for the wrap-up time.
- **May need to change:**
  1. **The most important finding of this round: a "ready" report about the wrong variable.** The call's service time is talk plus wrap (about 4 minutes plus 30 s), but the app can only analyze the 30-second wrap-up. The 2.7% utilization badly understates the load (talk time alone would give about 22%). Nothing in the report hints at this: the AI calls them "tasks". Clock-format durations (`HH:MM:SS`, `MM:SS`) are the normal export from phone, ERP and MES systems. The loader should convert clock-text columns to seconds and offer them as numeric columns, with a note that the column was converted.
  2. **A false positive for "best fit".** The assumption reads "the ranking indicates the best fit among tested but does not prove the true underlying distribution". That is accurate and self-qualified, but the new pattern flags it in the scorer. The pattern should not fire on "best fit among (the) tested …" (or "best … of those tested").
  3. **Grounding and the scorer check different fields.** The scorer flagged this in `assumptions`, but grounding's `find_fit_overclaims` does not read assumptions, so the report shows no fit warning. The two should check the same fields.
  4. The "accurately derived" assumption appears for the fourth time (see changeovers, item 3).

## 11. Bank tellers (whole minutes)

- **Run:** `service_min`, derived 28.6/h and 4 windows. 4,587 input and 408 output tokens, $0.0025.
- **Result:** **needs info**: "a service-time distribution that fits the data (the leading candidate, Gamma, fails the goodness-of-fit check; the data may mix more than one process)". Every candidate fails the KS test (Gamma p = 0.0003). Utilization is 78.2%. The Critic passed. The score is clean.
- **Simulation input:** `GAMM(2.192, 2.991)` with the "fails the goodness-of-fit check … empirical distribution" warning. The failing runner-up is not offered.
- **AI:** explained the failure correctly, recommended an empirical distribution, and did not call the data ready.
- **May need to change:**
  1. **A false block caused by rounding, with the wrong diagnosis.** The file is a single Gamma(3, 2.2) process rounded to whole minutes: 800 values with only 22 distinct ones. KS assumes continuous data, so heavy ties make it reject a correct model. When each value is spread uniformly within its rounding interval (±0.5 min), Gamma passes easily (**p = 0.75**) with almost the same parameters (shape 2.94, scale 2.23). The blocker's "the data may mix more than one process" is wrong here, and the engineer is sent the wrong way. Fix in code:
     - detect rounded data (few distinct values for the sample size, or all whole numbers);
     - run the KS check on values spread within the rounding interval (deterministic seed);
     - when rounding is detected, say "durations are recorded in whole units" instead of "may mix processes".
  2. Whole-minute recording is very common (manual logs, ticket systems), so this blocks real datasets.

## 12. Kitchen with a lunch peak

- **Run:** `prep_min`, derived 5.87/h and 3 cooks. 4,535 input and 402 output tokens, $0.0024.
- **Result:** **ready, at 21.0% utilization.** Lognormal leads with moderate support (KS p = 0.57). The Critic passed. The score is clean.
- **Simulation input:** `LOGN(6.434, 2.387)`. The AI quoted it **exactly** in its first recommendation. Gamma is offered as an alternative although it is 47.5 AIC behind.
- **What the file really shows:** orders average 7 to 10 per hour, but **59 per hour from 12:00 to 13:00**. At the mean prep time (6.44 min) and 3 cooks:

  | Basis | Arrival rate | Utilization |
  |---|---|---|
  | Report (first to last timestamp, nights included) | 5.87/h | **21.0%** |
  | Open hours only (10 a day) | 13.5/h | 48.3% |
  | Lunch hour | 59/h | **210.9%**: the kitchen is overloaded every day at lunch |

- **May need to change:**
  1. **The most consequential finding for an operations user: a "ready, 21%" report hides a daily 211% overload.** The derived rate divides all orders by the whole time span, including 14 nights. The column note says the rate "averages over quiet hours", but that caveat cannot convey a tenfold peak. Fix in code when deriving inputs:
     - compute the rate per hour of day;
     - report the busiest hour's rate (and the utilization at that rate) next to the average;
     - add a warning when the peak is above about 1.5 times the average.

     Optionally, measure the rate over active hours only, skipping gaps longer than a few hours. An engineer would then model a time-varying arrival schedule, which O2 (an interarrival or schedule fit) would support.
  2. **An alternative 47.5 AIC behind should not be offered.** This is further support for a 10-AIC cut-off (IT tickets, item 1).

---

# Comparison across all 12 runs

| # | Scenario | Status | Utilization | Simulation input (leader) | AI use of the input | Score |
|---|---|---|---|---|---|---|
| 1 | Warehouse (bimodal) | needs info (fit fails) | 19.8% | `LOGN(88.66, 73.64)`, flagged | recommends empirical | clean |
| 2 | Drive-thru | ready + overload | 111.2% | `GAMM(127.7, 1.154)` + Weibull | refers to it | clean |
| 3 | IT tickets | needs info (27.5% excluded) | 151.8% | `LOGN(99.16, 151.9)` + Expo | none | clean |
| 4 | ER triage | ready | 49.7% | `GAMM(16.93, 2.585)` + Weibull | restates named parameters, correct | clean |
| 5 | Machine cycles | ready | 86.9% | `WEIB(48.46, 6.081)` | refers to it | clean |
| 6 | Loan reviews (24 rows) | needs info (6 more rows) | 141.9% | `LOGN(6.448, 3.333)`, provisional | none | clean |
| 7 | Clinic (milliseconds) | ready | 77.3% | `LOGN(987800, 338700)` | **quotes it exactly** | clean |
| 8 | Semicolon (Quick fill) | needs info (examples) | 207.4% | `WEIB(11.74, 2.104)` + Gamma | refers to it | fit wording |
| 9 | Changeovers (minimum) | ready | 31.1% | `LOGN(37.8, 8.175)` (3.4% below the minimum) | refers to it | clean |
| 10 | Call log (wrong column) | ready | 2.7% | `GAMM(9.128, 3.204)` for wrap-up only | refers to it | "best fit" |
| 11 | Tellers (whole minutes) | needs info (fit fails) | 78.2% | `GAMM(2.192, 2.991)`, flagged | recommends empirical | clean |
| 12 | Kitchen (lunch peak) | ready | 21.0% (peak 211%) | `LOGN(6.434, 2.387)` | **quotes it exactly** | clean |

**Cost:** 12 bounded runs of two calls each, 54,339 input and 4,754 output tokens, **about $0.029**: $0.0024 to $0.0025 per run. P1 added about 450 input tokens per run (about +$0.0002).

## What P1 delivers

- **Correct in all 12 runs.** Every expression matches its fit:
  - the tests sample each NumPy expression and check Arena's parameter order (scale before shape, LOGN in real units);
  - in the live runs, the fitted means match the data means.
- **The status rules carry through:** "Not ready … shown for review only" appears in all 6 needs-info runs.
- **Failing fits are flagged, and failing alternatives are withheld** (warehouse, machine, tellers).
- **The AI never changed a number.** It quoted the expression exactly twice, restated named parameters correctly once, referred to the card otherwise, and never called a not-ready input ready.
- **Earlier fixes are confirmed live:**
  - C: "6 more needed" is quoted from the blocker;
  - G: the clinic is now ready in milliseconds;
  - D: 22 of 24 Critic cautions that repeat a shown warning are dropped.

## What the new scenarios exposed

The four new files found the most important problems so far. In three of them the app produced a confident result that an industrial engineer would get wrong:

| Priority | Problem | Seen in | Effect | Proposed fix | Size |
|---|---|---|---|---|---|
| **High** | Peak arrivals are averaged away | Kitchen | "Ready, 21%" hides a daily 211% overload | Per-hour arrival rate; show the peak rate and the utilization at the peak; warn when the peak is above 1.5 times the average | medium |
| **High** | Clock-text durations (`HH:MM:SS`) cannot be analyzed | Call log | The app defaults to the wrong column and reports "ready, 2.7%" | Convert clock-text columns to seconds in the loader, and note the conversion | small to medium |
| **High** | Rounded data fail KS, with the wrong diagnosis | Tellers | A valid Gamma process is blocked with "may mix more than one process" | Detect rounding; run KS on values spread within the rounding interval; say "recorded in whole units" | small to medium |
| **High** | The input generates values below a physical minimum | Changeovers | 3.4% of simulated setups fall below 25 min | Warn when more than 1% of the fitted probability lies below the observed minimum; O3 (shifted fits) is the full fix | small (warning) / medium (O3) |
| Medium | No usable input when nothing fits | Warehouse, tellers | The AI recommends an empirical distribution the app cannot give | O1: an empirical input (Arena `CONT`, NumPy resampling) | medium |
| Medium | Expressions only in the data's unit | Clinic | Manual ms-to-minutes conversion | "Model time unit" choice that rescales the expressions in code | small |
| Medium | Far-behind alternatives offered | IT (14.8), kitchen (47.5) | Noise on the card | Offer the runner-up only within 10 AIC | small |
| Medium | Leader caution generic when support is weak | Drive-thru | The reason is hidden on the second card | Use the fit-support reason in the leader caution | small |
| Medium | Fitted and data moments not compared | IT tickets | A 6% mean gap is invisible | Show the data's mean and standard deviation beside the fitted ones | small |
| Medium | AI-written simulation numbers not checked | ER triage | A transposition would pass | Flag numbers in AI text that are not in `simulation_inputs` | small |
| Low | "Accurately derived / accurate enough" assumptions | 4 runs | Asserts accuracy the evidence denies | Prompt: derived inputs are estimates, never "accurate" | small |
| Low | Invented unit doubt | Loan | A provisional label with no basis | Prompt: question the unit only when missing information asks | small |
| Low | Fit wording gaps | Semicolon, call log, ER | "Fits data best" missed; "best fit among tested" false positive; "suitable" | Adjust the patterns; make grounding check `assumptions` like the scorer | small |
| Low | Overload advice | Drive-thru | "Increase resources" | Prompt: overload advice limited to checking inputs or simulating as overloaded | small |

**The Critic missed both fit-wording failures; code caught them.** This is worth stating in the report, and it is a concrete question for T1: does another model's Critic catch them?

## High items: fixed (offline)

All four High items are fixed in code and tested offline. No API call was made; a live rerun of the four new scenarios is still to do.

| Item | Fix | Offline result |
|---|---|---|
| Clock-text durations | The loader converts `H:MM:SS` columns to seconds. `M:SS` is converted only when the name has a duration word. Time-of-day names (`answered_at`, `started`…) are never converted. At least 90% of values must match. The app picks seconds as the unit and says why. | Call log: `talk_time` is read as seconds (500 values), Lognormal p 0.673, ready |
| Rounded data and KS | Heavy ties on a common step show the values were rounded. Each value is spread evenly within its step before fitting and the KS check, and a known fact says so. A KS failure that remains names the step instead of "may mix more than one process". | Tellers: Gamma p 0.84, ready. Drive-thru (whole seconds): Gamma p 0.426. Warehouse still fails correctly |
| Below the observed minimum | The card warns when the fit puts more than max(1%, 5/(n+1)) of its values below the shortest observation, or below half a step under it when the data are rounded. | Changeovers 3.8%, drive-thru 1.9% (half-second floor), failing warehouse 3.8%. No warning on the other nine |
| Peak arrivals | When arrival rates are taken from timestamps, the busiest hour of the day is found from per-hour counts. It is reported when it is at least 1.5 times the average and a Poisson test against the average gives p < 0.001/24. The utilization at the peak is a known fact and a code-written report caveat, with "demand exceeds the resources at that hour" at 100% or more. A Critic caution about the peak counts as a repeat. It does not block ready. | Kitchen: 12:00 to 13:00 at 59 per hour (average 5.9). Call-center sample: 14:00 at 3.5 per hour, a real business-hours pattern. No peak in the other 10 |

Limits:

- The peak reaches the setup only through the timestamp estimate, which runs with the AI 1 column review. Offline runs and typed arrival rates have no peak (P3 would bring the estimate into the standard flow).
- The fix warns; it does not build a per-hour arrival schedule for the simulation.
- The below-minimum warning does not fit a shifted distribution; O3 remains the full fix.

## Live rerun after the High fixes

The four new scenarios were run again live, with the same derived inputs as before. The kitchen run also passed the busiest hour (`--peak-hour 12 --peak-rate 59`, a new option of `scripts/run_e2e_demo.py`). There were 4 bounded runs of 2 calls each, 18,700 input and 1,602 output tokens, about $0.010.

| Scenario | Before | After | Score |
|---|---|---|---|
| Changeovers | Ready, no warning | Ready; the card warns that 3.8% fall below 25.3 min (Gamma alternative 4.8%) | clean |
| Call log (`talk_time`) | Could not be analyzed | Ready on 500 values in seconds, Lognormal p 0.673, 24.8% | clean |
| Tellers | Blocked: "may mix more than one process" | Ready, Gamma p 0.84, 78.2% | clean |
| Kitchen | Ready, 21%, peak invisible | Ready, 21%, with the peak caveat (59 per hour, 210.9% from 12:00 to 13:00). The AI states the peak in a finding and recommends looking at resources at noon | clean |

All four: Critic verdict pass, no claims removed, no AI-quoted expressions to check. Critic cautions that repeated a shown caveat were dropped.

New annotations:

- **Changeovers (Medium):** an AI assumption says the Lognormal "coverage is acceptable despite generating some values below observed minimum durations". The AI judges a warning acceptable when nothing supports that. The warning is on the card and in the observation's qualification but not in the report warnings. Suggested fix: add the below-minimum caution to the report warnings, and a prompt rule that the AI may not call a code warning acceptable.
- **Tellers (Low, seen before in the loan run):** the AI recommends confirming the recording unit, although nothing questions it. The rounding fact is the likely trigger. The existing Low item (question the unit only when missing information asks) covers it.
- **Kitchen and call log (Low):** one AI item each was cut at its length limit. The report says so; no action unless it recurs.

## Below-minimum dismissal: fixed (offline)

- The leading input's below-minimum caution is now also a code-written report warning, for example "The Lognormal simulation input generates 3.8% of values below the shortest observed duration (25.3 minutes)…". Offline it appears for changeovers, drive-thru and the warehouse only.
- Interpreter prompt: the simulation input's caution is a code warning; the AI may repeat it but never call the risk acceptable, negligible or not a concern.
- Grounding: wording that waves a risk away ("acceptable despite", "can be ignored", "not a concern"), in the summary, findings, recommendations, fit qualification or assumptions, adds the warning "AI wording dismisses a risk (…). The code-written warnings stand; only the engineer can decide that a risk is acceptable."
- The evaluation scorer counts the same wording as a prohibited claim. Rescored, the earlier live changeover report now fails with "acceptable despite"; it had scored clean.
- A Critic caution about values below the minimum counts as a repeat of the warning.
- **Confirmed live** (1 run, 2 calls, 4,702 input and 375 output tokens, about $0.0025): the warning is in the report, and the AI now states the 3.8% as a finding ("which may be impossible") and recommends evaluating its impact. There is no dismissal, the score is clean, and the Critic passed with no repeat cautions shown.

## Suggested next step

1. Fix the four High items. They decide whether an engineer can trust a "ready" result.
2. Then the small P1 polish items (10 AIC, leader caution, data moments, number check, unit rescaling).
3. Then the Low wording items in one prompt and pattern pass.
4. O1 (empirical input) closes the remaining gap for data that fit nothing.
5. Rerun the four new scenarios to confirm, then move to P4 and T1.
