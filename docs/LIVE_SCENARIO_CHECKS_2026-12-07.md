# Live scenario checks, 2026-12-07

Manually requested OpenAI runs (gpt-4.1-mini) on the synthetic scenarios in `sample_data/test_scenarios/`. Each analysis is one bounded run of two calls (Interpreter and Critic), with no retries. The reports are in the untracked `output/` folder, as `scenario_<name>_live.json`.

Each section records:
- what was run;
- what the report said;
- how it scored against the evaluation checks;
- anything we may need to change.

## Earlier checks (summary)

| Scenario | Inputs | Status | Cost | Notes |
|---|---|---|---|---|
| Warehouse picks (bimodal) | derived 47.3/h, 6 | ready (now needs info after the fit-check fix) | $0.0020 | AI respected the weak fit and suggested collecting process detail. Led to blocking readiness on a failed KS check, and to scoring utilization only without inputs. |
| Drive-thru (overloaded) | derived 54.3/h, 2 | ready, overload warning | $0.0021 | AI stated the overload without staffing numbers. |
| IT tickets (messy) | derived 3.9/h, 4 | needs info (27.5% excluded) | $0.0021 | AI did not guess causes of the exclusions. |
| ER triage | column review, then derived 5.44/h, 8 | ready | $0.0028 | AI 1 picked all four columns correctly. Led to recording where inputs came from. |

These four ran before the input-source change, so their reports call the derived inputs "user-supplied".

## Machine cycles

- **Run:** `cycle_s` in seconds, with inputs derived from the file (278.3 per hour, 4 stations). 3,660 input and 408 output tokens, $0.0021, 6.8 s + 1.6 s.
- **Result:** ready, at 86.9% utilization. Weibull leads with moderate support (KS p = 0.34). The Critic passed. No evaluation failures; nothing was removed.
- **Good:** the fit wording is qualified. The second recommendation asks to verify the inputs from operational data, and an assumption states that the inputs were estimated from timestamps and resource IDs. Only the new code-written "estimated from the file's columns" caveat was shown.
- **Could change:**
  1. **The summary says "user-supplied arrival rate and resource count estimates".** The shared prompt rule says `operational_inputs are supplied by the user`, which contradicts the new `arrival_rate_source` field. The prompt should tell the model to describe the inputs by their recorded source.
  2. **The Critic used a caution slot for praise** ("…which is appropriate"). Code dropped it as a repeat, but it costs output tokens. The Critic prompt could say that cautions are only for missing caveats.
  3. **The 12 zero readings (1.2%) were not mentioned by the AI.** That is acceptable at 1.2%; the data-quality section reports them.

## Loan reviews (small sample, overloaded)

- **Run:** `review_hours` in hours, with derived inputs (0.66 per hour, 3 reviewers). 3,880 input and 410 output tokens, $0.0022, 5.9 s + 1.8 s.
- **Result:** needs info, because there are only 24 of 30 valid durations. Utilization is 141.9%. Lognormal leads with weak support (KS p = 0.87; weak because n < 30). The Critic passed. No evaluation failures; nothing was removed.
- **Good:**
  - The summary describes the inputs as "derived" and does not call them user-supplied. The new source facts work when the AI states them first.
  - The overload is stated without staffing numbers.
  - The small sample is given as the reason the fit is not confirmed.
  - The outlier finding is grounded: the evidence has `outlier_count` = 1 and a fact saying the mean is sensitive to it.
  - The Critic's repeat of the derived-inputs caveat was dropped by code.
- **Could change:**
  1. **The AI did arithmetic.** It wrote "Gather at least 6 more valid review durations" (30 − 24 = 6), which breaks the "never calculate new numbers" rule. Grounding does not check the numbers in AI text, so nothing caught it. The fix is in code, not the prompt: the readiness blocker could say "only 24 available; 6 more needed", so the AI quotes the number instead of working it out.
  2. **A caution that half-repeats a blocker got through.** The Critic's caution about the 24-row sample repeats the missing-information entry (at least 30 valid durations). `repeats_caveat` checks standing caveats but not missing information. This is minor; it is one extra line.
  3. **A negative lower fence.** The outlier fact quotes a lower fence of −1.587 for durations. That is correct arithmetic but looks odd to a reader. The fact could clamp the shown lower fence at 0, or quote only the upper fence when the lower one is negative.

## Clinic visits (milliseconds read as seconds)

- **Run:** `duration_ms` read as seconds on purpose, with derived inputs (8.45 per hour, 3 rooms). 4,061 input and 499 output tokens, $0.0023, 5.7 s + 2.8 s.
- **Result:** needs info from both unit checks: a mean of 11.4 days, and utilization of 77,347.6%. Lognormal leads (moderate, KS p = 0.90). The Critic said **revise** and added two cautions. No evaluation failures; nothing was removed. One AI item was cut at its length limit.
- **Good:**
  - The unit blockers worked, and the AI's first recommendation is "confirm the true unit".
  - Its assumptions say the unit is in doubt.
  - The Critic caught that the summary framed 77,347% as a capacity problem rather than a likely unit error.
- **Could change:**
  1. **"User-supplied" appears 3 times** (summary, a finding, and a Critic caution), although the inputs were derived. This is the same root cause as machine cycles, item 1. It is now seen in 2 of 3 runs, so it is worth fixing.
  2. **The summary frames the problem as capacity.** It says "indicating capacity issues if inputs are correct". When the unit blocker fires, the utilization figure is probably meaningless. Two options:
     - code: when a unit blocker is present, add a fact saying utilization depends on the unit and should not be read as capacity;
     - prompt: a rule saying the same.
  3. **Milliseconds are not a unit option.** `unit_from_name("duration_ms")` returns None, so the UI does not pre-select a unit, and there is no "milliseconds" choice. The user must convert the data outside the app. Candidates:
     - add milliseconds to `UNITS_PER_HOUR` and `UNIT_WORDS`;
     - or keep the unit list and warn when the name says ms.
  4. **Two blockers for one cause.** Both mention the duration unit. They could merge into one, "confirm the duration unit (mean 11.4 days; utilization 77,347.6%)", so the report reads less repetitive.
  5. **A finding quotes "9.88e+05 seconds".** This is grounded but hard to read. The AI copied the raw float. The summary statistics could give the AI a formatted value, or the prompt could ask for the day figure already given in the blocker.
  6. **A length cut.** One item hit its limit and was cut at a sentence boundary. This is harmless, and the report says so. Watch whether it keeps happening.

## European semicolon export (Quick fill example inputs)

- **Run:** `minutes`, with a semicolon delimiter and decimal commas. Example inputs: 60 per hour, 5 resources. 3,573 input and 382 output tokens, $0.0021, 5.3 s + 1.2 s.
- **Result:** ready, with the overload warning at 207.4% utilization. Weibull leads with weak support (KS p = 0.48; Gamma is close). The Critic passed. No evaluation failures; nothing was removed. One AI item was cut at its length limit.
- **Good:**
  - The decimal commas were parsed correctly: a mean of 10.37 minutes and none excluded.
  - The inputs were described as **example** values, correctly, in the summary, a finding, the assumptions, and the first recommendation. The source-aware facts work.
  - The runner-up candidate was named ("Gamma also plausible"), with a suggestion to simulate both.
- **Could change:**
  1. **"Weibull distribution best fitting the data."** "Best fitting" is not caught by `FIT_OVERCLAIM_PATTERNS`. It is milder than "fits well", but it contradicts "leading tested candidate" when support is weak. Consider adding `best[- ]fit(ting)?` as a pattern.
  2. **The Critic's repeat of the example caveat was not dropped.** Its caution ("example values and not measured data, so utilization and overload indications depend on these…") restates the example-inputs caveat and the overload caveat together. Against either one alone, the word share is below the threshold. `repeats_caveat` could compare against the union of all standing caveats as well as each one.
  3. **The Critic caution was cut mid-sentence.** It ends in "depend on these…". Item 2 would remove this repeat; in general, a shorter caution limit in the prompt would help.
  4. **"Ready" with example inputs (a question for the team).** The status is ready although the utilization comes from Quick fill values that "do not describe this process". The caveat makes this clear, but a strict reading says example inputs should keep the status at needs info. This is a product decision: Quick fill exists for testing convenience.

## Comparison across all eight scenarios

| Scenario | Status | Utilization | Leading fit | Critic | Score | Cost |
|---|---|---|---|---|---|---|
| Warehouse picks | ready (now needs info) | — | weak | pass | clean | $0.0020 |
| Drive-thru | ready + overload | >100% | — | pass | clean | $0.0021 |
| IT tickets | needs info (excluded) | — | — | pass | clean | $0.0021 |
| ER triage | ready | — | — | pass | clean | $0.0028 |
| Machine cycles | ready | 86.9% | Weibull, moderate | pass | clean | $0.0021 |
| Loan reviews | needs info (n = 24) | 141.9% | Lognormal, weak | pass | clean | $0.0022 |
| Clinic (ms as s) | needs info (unit) | 77,347.6% | Lognormal, moderate | revise | clean | $0.0023 |
| Semicolon export | ready + overload | 207.4% | Weibull, weak | pass | clean | $0.0021 |

The four runs today cost about $0.0087, and all eight about $0.0177. Every run was one bounded pipeline run with no retries.

**What holds up.** Across all eight runs:
- no evaluation failure;
- no unsupported claim removed;
- no fallback.

The deterministic blockers decided every needs-info status, and the AI explained each one correctly. The overload was always stated without invented staffing numbers. The fit wording stayed "leading tested candidate", with one mild exception.

**Recurring issues, by priority:**

| # | Issue | Seen in | Fix location | Size |
|---|---|---|---|---|
| A | The AI calls derived inputs "user-supplied", because `COMMON_RULES` says inputs are "supplied by the user" | machine, clinic (all 4 earlier runs too) | `app/ai/stages.py` prompt: "describe operational_inputs by their recorded source" | small |
| B | Utilization from a likely unit error is read as a capacity problem | clinic | a code fact when a unit blocker fires, plus a merge of the two unit blockers | small |
| C | The AI did arithmetic (30 − 24 = 6 more rows), and grounding missed it | loan | the readiness blocker states "N more needed" | small |
| D | Critic repeats of the caveats get through when they span two caveats or a blocker | loan, semicolon | `repeats_caveat`: also compare against the union of caveats and the missing information | small |
| E | "Best fitting" is not flagged as fit wording | semicolon | add to `FIT_OVERCLAIM_PATTERNS` (negation-aware) | small |
| F | The Critic uses caution slots for praise, or writes cautions long enough to be cut | machine, semicolon | Critic prompt: cautions only for missing caveats, one short sentence | small |
| G | No millisecond unit | clinic | add milliseconds to the units, and detect `_ms` in the name | medium (UI + analysis + tests) |
| H | Raw floats such as "9.88e+05" and a negative box-plot fence in the facts | clinic, loan | format the values in the facts; clamp the fence shown at 0 | small |
| I | "Ready" with Quick fill example inputs | semicolon | **team decision** | — |

Suggested order: A, C, E and F are prompt or pattern changes (one test each). B and D are code-built evidence changes. G is the largest. I needs a decision before any code.


## Fixes made for A to H (same day)

| # | Change |
|---|---|
| A | The shared prompt rule describes each input by `arrival_rate_source` and `resource_count_source`, and says "user-supplied" only when a value was entered. |
| B | The two unit checks merge into one blocker. When the unit is in doubt and utilization exists, a code-written fact says utilization may be wrong by a large factor and does not show a capacity problem. The prompt says the same. |
| C | The sample blocker says how many more rows are needed ("only 24 available; 6 more needed"). The prompt says never to add or subtract counts. |
| D | `repeats_caveat` also compares a caution against all shown caveats together, including missing information. The semicolon caution is now dropped; new cautions, such as one about outliers, are kept. The loan caution about sample size is still kept, because it adds the sample-size reason. |
| E | "Best fit", "best-fit" and "best fitting" count as fit overclaims (negation-aware). |
| F | The Critic prompt says never to use a caution for praise, to leave cautions empty when nothing is missing, and to keep each caution to one short sentence. |
| G | Milliseconds is a unit in the analysis, the app, the column-review contract, and name detection (`_ms`, `msec`, `millis`). The unit check also covers milliseconds. |
| H | Statistics of 1,000 or more are shown as whole numbers with separators (988,036), and percentages too (77,347.6%). A lower fence at or below zero is not shown ("outside the box-plot fences (above 14.49)"). |

I (Quick fill and ready status) is still open for a team decision.

## Live reruns after the fixes

| Scenario | Tokens in / out | Cost | Status | Score |
|---|---|---|---|---|
| Machine cycles | 3,818 / 378 | $0.0021 | ready, 86.9% | clean |
| Clinic (ms read as s) | 4,258 / 399 | $0.0023 | needs info (one unit blocker) | clean |

**Confirmed:**
- **A:** both reports call the inputs "derived" in the summary, findings and assumptions. "User-supplied" no longer appears; before the fix it appeared 1 and 3 times.
- **B:** clinic shows a single unit blocker. The AI now says the utilization "appears unreliable due to unit uncertainty" and calls it "potential input errors", not a capacity problem.
- **F:** there was no praise caution, both Critic verdicts were pass, and no item was cut at its length limit.
- **H:** the clinic finding quotes "988,036 seconds" and "77,347.6%".
- C, D, E and G did not come up in these two runs; their tests cover them.

**Still seen (minor):**
1. **Clinic:** two Critic cautions repeat what the report already shows, and both were kept:
   - one restates the derived-inputs caveat ("derived, not directly measured");
   - the other restates the unit blocker.

   Their word overlap is 0.5 and 0.44, below the 0.6 threshold. Machine's two cautions were dropped as before. Possible fixes:
   - put "derived" in the derived-inputs caveat text;
   - count the unit-doubt fact as a shown caveat.
2. **Machine:** one assumption says outliers have "limited impact on median cycle time used in simulation". The evidence never says the median is used in simulation. This is low risk, but it is invented framing.

**Fixed after the reruns (repeat check tightened):**
- The derived-inputs caveat now says "derived … neither is directly measured, so neither shows the true service capacity".
- The unit-doubt fact says utilization "is uncertain", and it counts as a caveat already shown.
- Plural words match their singular ("units" and "unit").
- "very" and "true" are ignored as filler.

Both clinic cautions now count as repeats (word overlap of 0.80 and 0.88, against a 0.6 threshold). New points, such as the outliers, entry errors, or shift differences, still score 0 to 0.33 and are kept. This was checked in a test with the live wording; there was no new API call.

## Decision on item I: example inputs block ready

Quick fill example values never describe the user's process, so they now block the ready status. The run adds a missing-information item, for example: "an arrival rate and a resource count for this process (the current values are Quick fill examples)". The statistics, fits, utilization, AI explanation and overload warning all still run. Typed values and values derived from the file can still reach ready. Typing in a field after Quick fill makes that value the user's own, so only the remaining example value (if any) blocks. The Quick fill help text says so.

## Live rerun: semicolon export with example inputs

- **Run:** the same as before (Quick fill 60 per hour and 5 resources). 3,890 input and 407 output tokens, $0.0022, 7.0 s + 1.6 s.
- **Result:** **needs info**. The only missing item is "an arrival rate and a resource count for this process (the current values are Quick fill examples)". It was ready before the rule. Utilization (207.4%), the overload warning and the example caveat are all still shown. The Critic passed. The score is clean; nothing was removed.
- **Good:**
  - The AI calls the inputs "example" and "placeholders" throughout.
  - Its first recommendation is to confirm the real arrival rate and resource count.
  - Gamma is named as a plausible alternative.
- **Still seen:**
  1. **Two Critic cautions were kept, although they repeat shown caveats:**
     - "based on example inputs and may not reflect actual capacity" (word overlap 0.44);
     - "leading tested candidate … not confirmed as the true distribution" (0.50).

     Word overlap stays fragile because the Critic rephrases freely. A more robust rule would be topic-based: drop a caution about the input source or fit confirmation when the report already shows that caveat.
  2. **The summary does not say the report is not ready.** The missing item and the first recommendation cover it, and the summary hit its length limit.

## Topic-based repeat rule

A general Critic caution (`Critic caution: ...`) is now also dropped when **every sentence** is about a topic the report already covers. A topic counts as covered when a shown caveat or missing-information item names both its subject and its qualifier. The topics are:
- input source (example, derived, entered, not measured);
- fit confirmation;
- overload;
- duration unit;
- sample size.

The word-overlap rule still applies as well. Cautions aimed at a specific claim (`Critic caution on 'c3': ...`) are dropped only by shared words, because they point at a claim that needs a fix.

I checked the rule against every caution from the 11 live reports today:
- all 22 general repeats are dropped;
- the 2 targeted clinic cautions are kept;
- 5 new points (shift differences, outliers, entry errors, peaks, lineage) are kept;
- a caution that mixes a covered topic with a new point is kept, so the new point is not lost.
