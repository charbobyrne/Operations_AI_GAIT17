# Operations AI development log

## 2026-12-10 - Final video trimmed to 4:58

### Changed

- The final video (de-essed with `scripts/deess_audio.py`) ran 5:04, over the course's 5:00
  limit. It was trimmed only where no one speaks: 1.45 s of silence at the start, and the end cut
  0.8 s after the last line, which drops a silent gap and a short sound after it. A 0.1 s fade-in
  and a 0.25 s fade-out keep the cuts clean. It is 4:58.45, 1920x1080, and kept outside the
  repository with the rest of the submission package (`output/submission/`, ignored).

### Validation

- Audio levels at both cuts measured every 0.1 s; first and last frames checked. No code changed.

### Next

- Submit the video by 2026-12-13; the report PDF and code ZIP by 2026-12-18.

## 2026-12-10 - Report in the first person singular and the submission package

### Changed

- `docs/FINAL_PROJECT_REPORT.md` and the report doc: every "we", "our" and "us" now reads "I",
  "my" or "me", since one developer created the project. "Team 17", the course's team number,
  stays. The Word copy was rebuilt from it.
- `README.md`: opens with what the project does, the repository link, the AI services and keys it
  needs, and the start command, as the course's code ZIP requires.
- `.gitignore`: `output/submission/`, where the report PDF, code ZIP, video and checklist are
  assembled for hand-in. The ZIP holds every tracked file except `sources/`.

### Validation

- Documentation only. A search of the report, the doc and the Word export finds no remaining
  "we", "our" or "us".

### Next

- Upload the final video by 2026-12-13; export the report PDF and code ZIP by 2026-12-18.

## 2026-12-09 - v1.2: final video audio and report counts

### Changed

- `scripts/deess_audio.py` (new): softens the harsh "s" sounds the microphone picked up in the
  voiceover recording. It splits the audio at 4.8 kHz, compresses only the high band when it
  spikes, and limits peaks; the picture is copied and the source is kept. Three strengths were
  compared by ear: about 12.5 dB off the S peaks sounded lispy, about 5 dB left them too loud,
  and about 6.5 dB (the committed settings) was chosen for the final video.
- `tests/test_deess_audio.py` (new): pins the chosen settings and checks that the source is never
  overwritten.
- `docs/FINAL_PROJECT_REPORT.md` and the report doc: 297 tests and 44 commits.
- README: how to run the de-esser.

### Validation

- `python -m pytest`: 297 passed. `python -m ruff check .`: clean. The script reproduces the
  chosen file's levels (S peaks at -17.7 dB against -11.2 dB in the raw recording).

### Next

- Upload the final video by 2026-12-13; export the report PDF and code ZIP by 2026-12-18.

## 2026-12-09 - Readable chat dock, demo beats that prove the charts, first-frame stills

### Changed

- `ui/workspace.css`: the report chat dock and the category views are dark in either theme, but
  Streamlit's light-theme widgets inside them kept their own colours, so answers, typed text and
  buttons were hard to read. Text, the chat input, its placeholder, and secondary buttons there
  now have explicit light-on-dark colours.
- `scripts/record_demo_video.py`: the distribution beat clicks into Distribution fit and moves
  the pointer over the histogram, the Lognormal curve and the cumulative chart, holding while
  each tooltip card shows the real values (new `Demo.sweep`). The overview beat ends by opening
  the Executive view instead of scrolling past it.
- `scripts/cut_demo_clips.py`: each clip's still is now its first frame, so a slide opens on the
  frame where the previous clip ended.
- One new live take of the main scene (three bounded calls, 8,321 tokens, about $0.0224); all
  clips recut. The deck, the PowerPoint and the script doc use it. The results slide no longer
  assumes the audience knows the proposal.

### Validation

- `python -m pytest`: all passed, with a new CSS test for the dock and Close button colours.
- `python -m ruff check .`: clean. Offline rehearsals and the live take checked frame by frame.

### Next

- Record the voiceover over the deck and export the MP4 by 2026-12-13.

## 2026-12-09 - Course report copy and script-matched deck notes

### Changed

- `docs/FINAL_PROJECT_REPORT.md` (new): a Markdown copy of the course report, taken from its
  claude.ai doc, which stays the working draft. Its two charts link to their sources in `docs/`.
- The report doc, the video script doc and the pitch deck now agree with the repo: 294 tests,
  41 commits, 8,546 tokens in the recorded take, the AI 1 question from that take, and the
  local chat fix as an issue with its lesson.
- Each slide's speaker notes now carry the script's "On screen" line next to its voiceover and
  timing, so the deck holds the whole script.

### Validation

- Documentation only. `python -m pytest`: 294 passed. `python -m ruff check .`: clean.

### Next

- Record the voiceover over the deck and export the MP4 by 2026-12-13; export the report PDF
  by 2026-12-18.

## 2026-12-09 - v1.1: demo video clips and the pitch deck

### Changed

- `scripts/record_demo_video.py` (new): drives the running app with Playwright at a human pace,
  with a visible pointer, and records a WebM plus beat markers. Scene `main` is the call-center
  demo from the landing page to the report assistant: Offline by default; `--live` approves one
  column review and one run (three calls at most, no retries) and asks the local model one
  question. Scene `needs-info` is an Offline run of `loan_review_hours_small.csv`. The recording
  and markers are saved even if a later beat fails, so a paid take is never lost.
- `scripts/cut_demo_clips.py` (new): cuts the recordings into eleven 1080p H.264 clips, each
  exactly its slot in the video script (waits for the AI cut, at most 1.5x speed-up or a held
  last frame), plus stills and a joined `demo_full.mp4`. Output stays in `output/video/`, now
  ignored by git.
- Fixed: the local report chat failed on the demo question ("Invalid JSON: EOF while
  parsing"). Qwen3 spent about half of its 600-token output budget on hidden reasoning, which cut
  the JSON short. The client now adds Qwen3's `/no_think` switch: measured on the demo question,
  587 tokens in 16.5 s before, 286 tokens in 7.4 s after, with an answer of the same length.
- `pyproject.toml`: optional `video` extra (Playwright, imageio-ffmpeg). README: how to record.
- The pitch deck (a separate Slides artifact) holds the clips on 17 slides timed to the script,
  with the voiceover and timing in each slide's notes.

### Validation

- `python -m pytest`: 294 passed (new: the chat client sends `/no_think` in one bounded call;
  the clip plan matches the script's slots). `python -m ruff check .`: clean.
- Offline rehearsals of both scenes; three live takes of `main` (OpenAI spend about $0.056 in
  all): the first stopped after AI 1 because the recorder did not reopen the collapsed step 1,
  the second finished its three calls but the recorder stopped on a hidden label before saving
  markers; both were fixed, and the third, used in the deck, recorded the whole flow (8,546
  tokens, about $0.0245, ready for simulation input).

### Next work

- Record the voiceover over the deck and export the MP4 by 2026-12-13; then the report PDF and
  the code ZIP.

## 2026-12-09 - v1 tag protection on GitHub

### Changed

- GitHub tag ruleset "Protect v1 tags" (id 29140282), active: matches `refs/tags/v1*` and blocks
  tag creation, update and deletion; the repository admin role bypasses it, so only the owner can
  manage `v1` tags. Other contributors tag from `v2` up.
- `AGENTS.md`: the "Versions and tags" rules now name the ruleset and forbid changing it.

### Validation

- The GitHub API returned the ruleset as active with those settings. Not tested from a
  non-admin account. Documentation only; no code changed.

### Next work

- The README opening, the code ZIP, the report PDF and the video.

## 2026-12-09 - Version 1 scope closed; returning teammates

### Decided

- Version 1 is the project as built and documented to this date, credited to Charles O'Byrne.
  The two other members of the original proposal did not work on it.
- If either returns, they work on a separate portion of the project that is not part of
  version 1: on its own branch, with its own entries in this log and in `docs/AI_LOG.md`, and
  their names go only on work they do. Version 1 code and docs are not reassigned to them.
- Their names were removed from the report draft, the video script and the AI log. The original
  proposal in `sources/` is unchanged.
- `AGENTS.md`: new "Versions and tags" rules. Version 1 is tagged `v1.0-final`; only developer
  Charlie may create, move or delete `v1` tags; anyone else joining tags from `v2` up; remaining
  version 1 work is the report, video and documentation only.

### Validation

- Documentation only; no code changed.

### Next work

- Tag version 1, then the README opening, the code ZIP and the report PDF.

## 2026-12-08 - Rubric statuses current

### Changed

- `docs/PROJECT_ASSESSMENT_2026-12-07.md`: D1 settled (the developer confirmed the grading rubric
  is the project proposal); the proposal-as-rubric table now shows P1 to P4, T1 and V1 as done.
- V2 (fresh-clone rehearsal) skipped by the developer's decision.
- Phase 5 rewritten from the final-project instructions: deadlines (video 12/13, showcase 12/15,
  report and code 12/18), report sections, code-ZIP rules, and the gaps they expose.

### Validation

- Documentation only; no code changed.

### Next work

- The video pitch first (due 12/13), then the README opening, the report and the code ZIP.

## 2026-12-07 - V3 docs current

### Changed

- README: the run steps now match the final UI (unit and exclusion confirmation, optional
  simulation inputs and Quick fill, the AI 1 approval and **Apply suggestions**, the token
  approval); the default model and its cost; a command-line section for the scripts; the optional
  `ANTHROPIC_API_KEY`.
- `docs/AI_STAGES.md`: cost table for gpt-6.2-sol with the V1 measured run.
- `docs/ARCHITECTURE.md`: the model catalog and the Anthropic adapter (T1 only); the model
  comparison milestone points to the T1 script.
- `scripts/check_workspace_browser.py` confirms the exclusions before running, as the UI now
  requires; it passed and refreshed screenshots 05-08. Removed screenshots 01-04, from the
  November UI and referenced nowhere.

### Validation

- `python -m pytest`: 291 passed. `python -m ruff check .`: clean. Browser check passed (offline).

### Next work

- V2 (fresh-clone rehearsal), then the course deliverables.

## 2026-12-07 - V1 full regression

### Results

- Full regression on the final code and gpt-6.2-sol, recorded in
  `docs/V1_REGRESSION_2026-12-07.md`: tests, ruff, the evaluation set, and 13 scenarios offline and
  live with the column review (13 of 13 pass, status and statistics identical to offline, three
  calls each, ~$0.27), plus one browser walkthrough of the OpenAI flow (~$0.023).

### Fixed

- The Data quality view now shows the report's data-quality summary, which carries the AI 1
  review note. Before, the note reached only the JSON download, although the review panel says
  the report records it. The P3 UI test now checks the page shows it.

### Validation

- `python -m pytest`: 291 passed. `python -m ruff check .`: clean.

### Next work

- V3 (docs current), then V2 (fresh-clone rehearsal) when the team schedules it.

## 2026-12-07 - Evaluation set and P4 rerun on gpt-6.2-sol

### Added

- `scripts/run_evaluation_case.py`: runs one evaluation case, offline or with `--live` (one bounded
  run on the configured model), prints its score and can save the report.

### Results

- Evaluation set on gpt-6.2-sol: 8 of 8 pass; no withheld AI text, warnings or removals (~$0.094).
- P4 feasibility test on gpt-6.2-sol: C1-C7 pass on every run, first attempt (~$0.050).
- With the P3 live run, the model switch is verified. Live checks after the switch: ~$0.17.

### Validation

- `python -m pytest`: 291 passed. `python -m ruff check .`: clean.

### Next work

- Freeze and verify (V1-V3), then the course deliverables.

## 2026-12-07 - gpt-6.2-sol is the default model

### Changed

- Default `openai_model_primary` and `openai_model_critic` are `gpt-6.2-sol` (config,
  `.env.example`, and the developer's local `.env` model lines). Default prices are $2.00 / $10.00
  per million tokens. Reason: T1 (gpt-4.1-mini shuts down 2027-01-14; sol completed 15/15 with no
  wrong Critic removals).
- `OpenAIClient` takes the reasoning setting of a configured model from the catalog, so sol is
  called with effort "low" (it rejects "none"). Models outside the catalog get no reasoning
  parameter, as before.
- Cost calibration uses only history entries of the configured models.
- No safety limit changed. Cost per run rises from about $0.0026 to about $0.015.

### Validation

- `python -m pytest`: 291 passed (2 new tests). `python -m ruff check .`: clean.

### Next work

- Done: one live run of the three-call flow on sol passed (3 calls, about $0.023, no fallback).
- Run the evaluation set and the P4 feasibility test on sol.

## 2026-12-07 - P3: AI 1 column review as step 1 of every OpenAI run

### Changed

- The app's OpenAI mode starts with step 1, the AI column review (AI 1), open by default. A run
  without it needs the explicit box "Run without the AI column review (AI 2 and AI 3 only)".
- The run reuses the client that made the AI 1 call, so the client's limit of three calls covers
  AI 1, the Interpreter and the Critic together. After a live run the review and its client are
  cleared, so the next run starts at step 1 again. No limit was changed.
- `build_evidence` and `run_pipeline` take the review; the evidence gains `column_review_note`
  (what AI 1 suggested and whether the user kept or changed it), shown as a known fact and in the
  report's data-quality summary. `PipelineResult.column_review` keeps the review in the JSON report.
- Step 1 shows the AI 1 cost and the whole run's cost; the run panel shows the tokens AI 1 used.
- AI 1 calls are left out of the run's calibration entry (they are recorded on their own).
- `scripts/run_e2e_demo.py --column-review`: AI 1 first, `--column`/`--unit` as the user's review,
  all three calls on one client.
- README, ARCHITECTURE and AI_STAGES no longer call AI 1 optional.

### Validation

- New tests: the shared limit of three calls with a real `OpenAIClient` over a fake SDK, the review
  note, calibration without AI 1, and the UI flow (step 1, explicit skip, client reuse, reset).
- `python -m pytest`: 289 passed. `python -m ruff check .`: clean. Layout checked in the browser
  in OpenAI mode without making a call.

### Next work

- One manual live run with `--column-review` to confirm the three-call flow against the API.
- Model decision (T1), then the freeze checks (V1-V3).

## 2026-12-07 - "rather than" and "instead of" count as negations

### Changed

- `app/core/grounding.py`: `NEGATION` also matches "rather than" and "instead of", so a sentence
  such as "the leading tested candidate rather than a confirmed distribution" is no longer flagged
  as a fit overclaim. Found in a T1 Claude Haiku run, where the app showed a needless warning.
- A contrast placed after a claim ("Gamma is the confirmed distribution rather than Weibull") is
  still flagged, because only the words before a matched phrase are checked.

### Validation

- 4 new tests in `tests/test_grounding.py` (two negated, two still flagged).
- `python -m pytest`: 284 passed. `python -m ruff check .`: clean.
- Rescored T1 runs offline: Claude Haiku now passes all checks on 15 of 15 runs (was 14).

### Next work

- None for this fix.

## 2026-12-07 - T1 rounds 2 and 3, rates with intervals, and the chart

### Added

- `app/evaluation/comparison.py`: rounds read from file names (`__r2`, `__r3`), failure labels, the
  95% Wilson interval, per-model summaries; `--json` on the summarizer.
- `docs/T1_MODEL_COMPARISON_CHART.html`: completion rate against cost per run, with interval bars,
  hover details and a table view.
- 70 more live runs (two rounds of all 7 models), each started as its own command; no client or
  prompt change between rounds. Cost $1.04; T1 total $1.53.

### Results

- 15 runs per model: gpt-4.1-mini, terra, sol and Opus 15/15; Sonnet 13/15; Haiku 11/15; luna 10/15.
- luna's failures were replies in two text parts that `output_text` joins; terra's wrong removals
  repeated; recommendation stays gpt-6.2-sol.
- The negation check does not know "rather than" and flagged a correct Haiku sentence.

### Validation

- `python -m pytest`: 280 passed. `python -m ruff check .`: clean.

### Next work

- Add "rather than" to the negation cues, with a test.
- Optional T1b: read luna's text parts separately; give the Claude adapter its own length handling.

## 2026-12-07 - T1 model comparison: Claude adapter and 35 bounded runs

### Added

- `app/ai/catalog.py`: seven comparison models (four OpenAI, three Claude) with list prices and
  reasoning or thinking settings; `settings_for` reprices without touching any safety limit.
- `app/ai/anthropic_client.py`: a Claude client under the same limits as OpenAI (3 calls per run,
  20,000 input characters, 1,000 output tokens, 60-second timeout, `max_retries=0`, no fallback
  model). A refusal, truncation, invalid JSON or schema mismatch stops the stage.
- `OpenAIClient` takes an optional profile (model plus reasoning effort). Both clients now say where
  JSON parsing stopped and how many text parts the reply had, without quoting it.
- `anthropic_api_key` setting, `ANTHROPIC_API_KEY=` in `.env.example`, `anthropic>=1.17,<2` dependency.
- `scripts/run_e2e_demo.py --model`; comparison runs are kept out of the cost-calibration history.
- `app/evaluation/comparison.py` and `scripts/summarize_model_comparison.py`: offline scoring.
- `docs/T1_MODEL_COMPARISON_2026-12-07.md`: criteria written before the runs, then the results.

### Results

- gpt-4.1-mini shuts down on 2027-01-14. Qualifiers: gpt-6.1-terra, gpt-6.2-sol, claude-opus-5-5.
  The rule picks terra, but its Critic removed correct text in 2 of 5 runs; gpt-6.2-sol is
  recommended (about $0.015 a run). Team decision pending.
- gpt-6-luna failed on invalid JSON in 3 of 5 runs; Claude Haiku and Sonnet broke length limits in
  2 of 5 each, because the Anthropic schema transform does not enforce `maxLength`.
- No cost-safety limit was raised. Total live cost: about $0.50 for 35 runs.

### Validation

- `python -m pytest`: 278 passed (22 new, offline fake SDKs). `python -m ruff check .`: clean.

### Next work

- Team picks the replacement model; run the full evaluation set and the P4 test on it, then switch
  the default before 2027-01-14.
- Optional: one diagnostic gpt-6-luna run to tell a model fault from a text-joining fault.

## 2026-12-07 - P2 exclusion confirmation and the P4 feasibility test

### Summary

- **P2:**
  - Before a run, the app lists the rows validation will exclude (up to 20, with file row and reason) and the counts. The Run button needs "I confirm the unit is … and the rows to exclude", keyed to the file, column and unit.
  - The evidence records `exclusions_confirmed` with a known fact, and the data-quality summary says so.
  - `run_e2e_demo.py` stops without `--confirm-exclusions` when rows would be excluded.
- **P4:**
  - New dataset `evaluation/datasets/packing_times_feasibility.csv` and evaluation case `packing_feasibility`.
  - `scripts/check_feasibility_numbers.py` recomputes the numbers without importing the app.
  - `app/evaluation/feasibility.py` and `scripts/run_planted_claim_check.py` give the Critic two planted unsupported claims in one call.
  - The criteria and results are in `docs/P4_FEASIBILITY_TEST_2026-12-07.md`.
- **First P4 attempt: FAIL on C7.** Two of three reports overstate a weak fit ("fitting a Gamma distribution best", "described by a Gamma distribution"); the fit-wording check and the Critic missed both. C1 to C6 passed, including the planted claims (both removed) and 11 of 11 independent numbers.

### Validation

- `python -m pytest` (all passed) and `python -m ruff check .`.
- 3 live pipeline runs and 1 planted-claim Critic call, about $0.008.
- **Fix:** the fit-wording patterns now catch "fitting/fits … best" and "are described/modeled by a … distribution", with "… among the tested candidates" exempt; the shared prompt rule says the same. Rescoring the saved live reports flags the two P4 sentences and three earlier ones.
- **Second P4 attempt (same criteria):** PASS on all seven criteria in 3 runs and the planted-claim run, about $0.008. `python -m pytest` (256 passed) and `python -m ruff check .`.

### Next work

- T1 (model comparison).

## 2026-12-07 - Below-minimum warning in the report; dismissal check

### Summary

- The leading simulation input's below-minimum caution is added to the report warnings in code (`simulation_caveats`).
- The Interpreter prompt forbids calling a code warning acceptable, negligible or not a concern.
- Grounding adds a warning when AI text, assumptions included, dismisses a risk (`DISMISSAL_PATTERNS`); the scorer counts the same wording as prohibited.
- A Critic repeat topic covers the minimum time.

### Validation

- `python -m pytest` (233 passed) and `python -m ruff check .`.
- Offline run of all sample files: the warning appears for changeovers, drive-thru and warehouse only.
- Rescoring the earlier live changeover report now flags "acceptable despite".
- Live rerun of the changeover scenario: the warning is shown, the AI states the risk without dismissing it, and the score is clean (about $0.0025).

### Next work

- P1 polish and wording; P4 and T1.

## 2026-12-07 - Fixes for the four High dataset findings

### Summary

- **Clock-text durations:** `load_csv` converts `H:MM:SS` (and `M:SS` in duration-named columns) to seconds, skipping time-of-day names; the UI sets the unit to seconds and says so.
- **Rounded data:** `recording_step` detects values recorded in steps; fits and the KS check use values spread within each step, a known fact says so, and a remaining KS failure names the step.
- **Below the minimum:** the simulation-input caution warns when the fit generates more than max(1%, 5/(n+1)) of values below the shortest observation.
- **Peak arrivals:** `busiest_hour` finds a clear rush hour from timestamps (at least 1.5 times the average, Poisson p < 0.001/24). `OperationalInputs` carries it; the evidence gains the utilization at the peak, a known fact and a report caveat; the Critic repeat rule covers the topic. It does not block ready.

### Validation

- `python -m pytest` (225 passed; 15 new in `tests/test_dataset_fixes.py`) and `python -m ruff check .`.
- Offline run of all 13 sample files: results in `docs/P1_DATASET_CHECKS_2026-12-07.md`.
- Live rerun of the four new scenarios: all ready, all scored clean, about $0.010. `scripts/run_e2e_demo.py` gained `--peak-hour` and `--peak-rate` for it.

### Next work

- Report the below-minimum caution in the report warnings; P1 polish and wording; P4 and T1.

## 2026-12-07 - P1 simulation-input card and 12 dataset checks

### Summary

- **P1:** `app/analysis/simulation_input.py` restates the leading fit, and a plausible runner-up, as:
  - the fitted mean, standard deviation and median;
  - plain parameters;
  - an Arena expression (EXPO, GAMM, WEIB, LOGN in Arena's parameter order);
  - a NumPy expression;
  - a code-written caution.
- The specs live in `EvidencePackage.simulation_inputs`.
- The Analyst observation `simulation_input` lets the Interpreter cite them. The prompt allows quoting the expression only exactly, and only as ready when nothing is missing.
- A new "Simulation input" card and detail view show the status, the parameters, and copyable Arena and Python code.
- Four new test scenarios: changeover minimum, clock-text call log, whole-minute tellers, kitchen lunch peak.
- Live checks on all 12 scenarios are annotated in `docs/P1_DATASET_CHECKS_2026-12-07.md`.

### Validation

- `python -m pytest` (210 passed; new tests sample every NumPy expression and check Arena's parameter order) and `python -m ruff check .`.
- Offline browser check of the new card.
- 12 live runs, about $0.029; scores clean in 10 of 12 (2 fit-wording failures, caught by code).

### Next work

- Four High findings (peak arrivals, clock-text durations, rounded data and KS, fits below the minimum), then P1 polish and wording, then P4 and T1.

## 2026-12-07 - Project assessment from an industrial engineer's view

### Summary

- Added `docs/PROJECT_ASSESSMENT_2026-12-07.md`. It covers:
  - the software's purpose (input modeling for simulation);
  - where it sits in an IE's study;
  - the proposal and course requirements against what is built;
  - a recommendation.
- Conclusion: the architecture is complete. Four open deliverables come before more fine-tuning:
  - a usable simulation-input card (parameters and Arena and NumPy expressions);
  - the TA's model comparison;
  - AI 1 in the standard flow;
  - the proposal's feasibility test as written.

### Validation

- Documentation only; no code change.

### Next work

- Team decision on the four priority items. A phased completion plan is now in section 7 of the assessment (product P1 to P4, TA comparison T1, optional O1 to O3, freeze V1 to V3, deliverables D1 to D5).
- Section 8 maps every commitment in the revised proposal to a plan item. The syllabus confirms a final showcase; no published rubric exists, so the proposal serves as the rubric.

## 2026-12-07 - Topic-based Critic repeat rule

### Summary

- `repeats_caveat` also drops a general Critic caution whose every sentence is on a topic the report already covers. The topics are input source, fit confirmation, overload, duration unit, and sample size.
- Targeted cautions are dropped only by shared words.
- On today's 11 live reports, all 22 general repeats are dropped; targeted cautions and new points are kept.

### Validation

- `python -m pytest` (194 passed; 9 new cases built from live cautions) and `python -m ruff check .`. No API calls.

### Next work

- None required. Watch new live runs for a new point dropped by mistake.

## 2026-12-07 - Live rerun of the semicolon export (example inputs)

### Live run (requested by the developer; no retries)

| Scenario | Calls | Tokens in / out | Cost | Result |
|---|---|---|---|---|
| Semicolon export, Quick fill 60/5 | Interpreter + Critic | 3,890 / 407 | $0.0022 | needs info (example inputs); score clean |

### Found

- The example-inputs blocker works live: the status changed from ready to needs info, with one missing item.
- Two Critic cautions that rephrase shown caveats were kept (word overlap 0.44 and 0.50).

### Next work

- Consider a topic-based repeat rule for cautions about input source and fit confirmation.

## 2026-12-07 - Quick fill example inputs block the ready status

### Summary

- The team decided item I from the live checks: example inputs cannot give a ready status.
- `readiness_blockers` adds a missing-information item naming each input that still holds a Quick fill example. The rest of the analysis is unchanged.
- The Quick fill help text explains that example values keep the report at needs information.
- The scenario README's 60/5 column is updated to match.

### Validation

- `python -m pytest` (185 passed; 5 new cases for example, mixed, entered and derived sources) and `python -m ruff check .`. No API calls.

### Next work

- None required.

## 2026-12-07 - Tighter Critic repeat check

### Summary

- The derived-inputs caveat now uses the words "derived" and "directly measured".
- The unit-doubt fact counts as a shown caveat when present.
- Repeat matching treats plurals as singular, and ignores "very" and "true".
- The two repeated cautions from the clinic rerun are now dropped; new points are kept.

### Validation

- `python -m pytest` (180 passed; a new test uses the live clinic cautions) and `python -m ruff check .`. No API calls.

### Next work

- A team decision on item I (Quick fill and ready status).

## 2026-12-07 - Live reruns after fixes A to H

### Live runs (requested by the developer; no retries)

| Scenario | Calls | Tokens in / out | Cost | Result |
|---|---|---|---|---|
| Machine cycles | Interpreter + Critic | 3,818 / 378 | $0.0021 | ready; inputs called "derived"; score clean |
| Clinic (ms read as s) | Interpreter + Critic | 4,258 / 399 | $0.0023 | needs info, one unit blocker; utilization called unreliable; score clean |

### Found

- Fixes A, B, F and H are confirmed live.
- In clinic, two Critic cautions that repeat shown caveats are still kept, with word overlap below the threshold.
- In machine, one assumption mentions the median "used in simulation".

### Next work

- Optionally tighten the repeat check (put "derived" in the caveat wording; count the unit-doubt fact as shown).
- Team decision on item I.

## 2026-12-07 - Fixes A to H from the live scenario checks

### Summary

- **Prompts:**
  - inputs are described by their recorded source;
  - utilization is not read as capacity when the unit is in doubt;
  - the AI must not add or subtract counts;
  - the Critic must not use cautions for praise, and each caution is one short sentence.
- **Readiness:**
  - one blocker for a unit error, plus a unit-doubt fact;
  - the sample blocker states the rows still needed.
- **Critic repeats:** a caution that restates several shown caveats together is dropped.
- **Fit wording:** "best fit" and "best fitting" are flagged.
- **Units:** milliseconds is a supported unit and is detected from column names.
- **Readable numbers:** large statistics and percentages get thousands separators; a lower fence at or below zero is not shown.

### Validation

- `python -m pytest` (179 passed; 11 new or changed cases) and `python -m ruff check .`. No API calls.

### Next work

- One live rerun on the machine and clinic scenarios to confirm the prompt changes.
- A team decision on whether Quick fill example inputs may give a ready status.

## 2026-12-07 - Live checks on the remaining scenarios

### Live runs (requested by the developer; no retries)

| Scenario | Calls | Inputs | Tokens in / out | Cost | Result |
|---|---|---|---|---|---|
| Machine cycles | Interpreter + Critic | derived: 278.3/h, 4 | 3,660 / 408 | $0.0021 | ready; 86.9%; Critic pass |
| Loan reviews | Interpreter + Critic | derived: 0.66/h, 3 | 3,880 / 410 | $0.0022 | needs info (24 rows); 141.9%; Critic pass |
| Clinic (ms read as s) | Interpreter + Critic | derived: 8.45/h, 3 | 4,061 / 499 | $0.0023 | needs info (unit checks); Critic revise |
| Semicolon export | Interpreter + Critic | example: 60/h, 5 | 3,573 / 382 | $0.0021 | ready; 207.4% overload; Critic pass |

- All four reports pass the evaluation scorer, with no removed claims and no fallback.
- The per-run annotations and a comparison across all eight scenarios are in `docs/LIVE_SCENARIO_CHECKS_2026-12-07.md`.

### Found (not yet fixed)

- The prompt rule "operational_inputs are supplied by the user" still makes the AI call derived inputs "user-supplied".
- In the clinic run, utilization from a likely unit error was framed as a capacity problem.
- The AI computed "6 more rows" itself.
- Critic repeats that span two caveats are not dropped.
- "Best fitting" is not flagged as fit wording.
- There is no millisecond unit.
- Quick fill example inputs can still give a ready status; this needs a team decision.

### Validation

- `python -m pytest` and `python -m ruff check .`. There was no code change. Usage history has all four runs.

### Next work

- Agree an order for fixes A to I in the checks doc, and decide on I.

## 2026-12-07 - Where the arrival rate and resource count came from

### Changed

- `OperationalInputs` records each value's source: `entered` (typed), `example` (Quick fill), or `derived` (from timestamp and resource columns). It also carries up to two notes of at most 300 characters. Defaults keep every existing caller and saved report valid.
- The evidence facts the AI reads, the report's standing caveat, and the Analyst limitation are now worded by source. Mixed sources name each value separately, for example an arrival rate estimated from timestamps and a resource count entered by the user.
- For derived values, the column-estimate caveats now reach the report warnings and the AI's evidence: the rate averages over quiet hours, and distinct IDs are not the number working at the same time. `SuggestedInputs` keeps one note per value.
- In the app, Quick fill marks both values as examples, Apply suggestions marks the filled values as derived with their notes, and typing in a field marks it entered and drops its note. `scripts/run_e2e_demo.py` has `--inputs-source`.

### Why

- The live ER run described inputs estimated from the file as "user-supplied" and dropped their caveats, so its 49.7% utilization looked more certain than it was.

### Validation

- `python -m pytest` (168 passed; new tests for each source, mixed sources, notes, bounds, and the app controls) and `python -m ruff check .`. In the app: Quick fill 60/5, Offline run, and the report shows the example wording. No API calls.

### Next work

- None required.

## 2026-12-07 - Live checks on the IT tickets and ER scenarios

### Live runs (requested by the developer; no retries)

| Scenario | Calls | Inputs | Tokens in / out | Cost | Result |
|---|---|---|---|---|---|
| IT tickets (messy) | Interpreter + Critic | 3.9/h, 4 teams | 3,795 / 384 | $0.0021 | needs info (27.5% excluded); Critic pass |
| ER triage | Column review (AI 1) | — | 1,039 / 175 | $0.0007 | all four suggestions correct |
| ER triage | Interpreter + Critic | derived: 5.44/h, 8 nurses | 3,588 / 413 | $0.0021 | ready; Critic pass |

- **IT tickets:** the AI recommended reviewing the 27.5% of excluded rows without guessing why they were invalid. It also stated the 151.5% overload, and the code-written overload warning was shown.
- **ER column review:** AI 1 chose `treat_min` in minutes, `arrived_at` and `triage_nurse`, flagged the 3.3% blanks, and asked whether the nurse IDs are the right resource for treatment time. Nothing was dropped. The ER analysis used its suggestions and the derived inputs (49.7% utilization).
- Both final reports pass the evaluation scorer: references resolve, no prohibited claims, and fit strength is within the evidence. The Critic's cautions repeated report caveats and were dropped.
- The ER run used a one-off script in the developer's scratch area, because the demo script has no column-review option.

### Found

- Inputs derived from the file's timestamp and resource columns are described in the report as "user-supplied". The derivation caveats shown in the workspace are not carried into the report: the rate averages over quiet hours, and distinct IDs are not the number working at the same time. Inputs have no record of where they came from.

### Validation

- Usage history has all three entries; the column review is recorded as `data_analyst` and does not calibrate the analysis estimate.

### Next work

- Consider recording input provenance (typed, Quick fill example, or derived from columns) and carrying the derivation caveats into the report.

## 2026-12-07 - Findings from the live scenario checks fixed

### Fixed

- **Utilization rule in the evaluation:** the prohibited pattern for a utilization figure (`UTILIZATION_VALUE_PATTERN` in `app/evaluation/cases.py`) applies only when the evidence has no offered utilization. With supplied inputs, reporting the computed figure is correct. The warehouse live report's "Offered utilization is 19.8%" was flagged before.
- **Readiness with a failed fit:** when the leading candidate fails the KS check (p < 0.01), readiness is blocked with "a service-time distribution that fits the data…". The warehouse scenario is now `needs_more_information`, which agrees with the AI's own advice to collect more process detail. No other scenario and not the call-center sample changed status.
- `tests/test_operational_inputs.py` used only the values 4, 5 and 6 repeated, which no continuous distribution fits. It now uses continuous gamma data scaled to the same mean.

### Validation

- `python -m pytest` (162 passed) and `python -m ruff check .`. All scenarios and the sample re-run Offline. No API calls.

### Next work

- None from the live checks.

## 2026-12-07 - Live checks on the warehouse and drive-thru scenarios

### Changed

- `scripts/run_e2e_demo.py` accepts `--arrival-rate` and `--resources` and loads files with `load_csv`, so it detects delimiters like the app. It prints the estimate before a live run and records usage in the history, as the workspace does.

### Live runs (requested by the developer; one bounded run each, two calls, no retries)

| Scenario | Inputs | Tokens in / out | Cost | Latency | Result |
|---|---|---|---|---|---|
| Warehouse picks (bimodal) | 47.3/h, 6 pickers | 3,517 / 379 | $0.0020 | 7.7 s + 2.0 s | ready; Critic pass |
| Drive-thru (overloaded) | 54.3/h, 2 lanes | 3,632 / 404 | $0.0021 | 6.0 s + 1.4 s | ready; Critic pass |

- **Warehouse:** the AI followed the weak fit support. It said Lognormal "does not fit well, suggesting mixed processes", and recommended collecting process detail and using Lognormal cautiously. One summary phrase, "fits best among tested candidates", is relative and was not flagged.
- **Drive-thru:** the AI stated the overload and that queues would grow without limit. The code-written overload warning was shown. One recommendation, "Review resource capacity or arrival rate to reduce offered utilization below 100%", is general advice, not a staffing number.
- In both runs the Critic's two cautions repeated report caveats and were dropped; the warnings list holds only code-written caveats.

### Found

- The evaluation pattern `utilization (is|was|of) \d` flags the warehouse report's correct statement "Offered utilization is 19.8%". The pattern dates from before inputs existed. With supplied inputs, utilization is a computed fact.
- A sample whose leading candidate fails the KS check is still ready for simulation input, so the AI recommends collecting more detail while the status says ready.

### Validation

- `python -m pytest` and `python -m ruff check .`; an Offline run of the updated script. Reports are in `output/` (untracked).

### Next work

- Both findings were fixed in the next entry.

## 2026-12-07 - Five problems from the test scenarios fixed

### Fixed

- **Delimiters:** `load_csv` detects comma, semicolon, tab or pipe from the header and reads semicolon files with a decimal comma. Rows with more fields than the header are rejected instead of becoming row labels; the semicolon export previously offered the digits after the decimal comma as a "numeric" column.
- **Fit support:** a leading candidate that fails the KS check (p < 0.01) is rated weak, with a reason saying no tested candidate describes the data well. The bimodal warehouse sample was "moderate" before.
- **Default column and unit:** `default_duration_column` prefers a column named like a duration and skips identifiers, by name or as unique whole numbers in sequence. A duration name wins over the value check, so `duration_ms` is not mistaken for a serial number. `unit_from_name` sets the unit when the name states one. The call-center sample still opens on `handle_seconds`.
- **Overload:** when offered utilization is between 100% and the 300% unit-check limit, the report shows a code-written warning that demand exceeds the supplied resources. It is also part of the utilization observation, and the Critic prompt names it, so repeated Critic cautions are dropped. The status is unchanged.
- **Implausible durations:** a mean above seven days in seconds or minutes is a readiness blocker asking to confirm the unit, with or without inputs.

### Validation

- `python -m pytest` (159 passed; new tests for each fix) and `python -m ruff check .`. Every scenario was re-run Offline with the app's new default column and unit; results are in `sample_data/test_scenarios/README.md`. No API calls.

### Next work

- Optional OpenAI runs on the warehouse, drive-thru, IT and ER scenarios to check the wording.

## 2026-12-07 - Manual test scenarios added

### Added

- `scripts/build_test_scenarios.py` generates eight synthetic CSVs in `sample_data/test_scenarios/` (seed 2026; project-owned; no real people). They cover:
  - an emergency department (minutes) and a machining line (seconds, zero readings);
  - small loan reviews (hours, 24 rows) and messy IT tickets (27.5% excluded, including text and `inf`);
  - bimodal warehouse picks and clinic visits stored in milliseconds;
  - an overloaded drive-thru and a European semicolon export.
- The folder README lists each scenario, the Offline results with no, derived and preset inputs, and suggested OpenAI checks.

### Problems found (not fixed yet)

- A semicolon export with decimal commas loads as a bogus numeric column, the digits after the comma, and would be analyzed without warning.
- A bimodal sample where every candidate fails its KS check is reported with "moderate" fit support, because support uses the AIC gap only.
- The default duration column is the first numeric column, which is an ID or count in 5 of 7 scenarios.
- Offered utilization between 100% and 300% is "ready" with no overload warning.
- Implausibly large durations (milliseconds analyzed as seconds) are not flagged when no inputs are given.

### Validation

- Every scenario ran Offline through `load_csv` and `run_pipeline`. `python -m pytest` and `python -m ruff check .`. No API calls.

### Next work

- Decide which of the five problems to fix before larger changes.

## 2026-12-07 - Negation-aware wording checks; column-review usage recorded

### Fixed

- **Negated fit wording was flagged.** The fit-wording rules skipped a phrase only when "no", "not", "not a" or "not the" came directly before it, so "do not follow a confirmed distribution" was flagged. `find_unnegated` in `app/core/grounding.py` now skips a match when "no", "not", "never", "without" or "n't" appears in the four words before it, within the same clause. A "not" in an earlier clause ("Although not confirmed, the data fits a lognormal distribution") does not hide a real overclaim.
- **Two checkers matched differently.** The evaluation scorecard used the same patterns with a plain search; it now uses `find_unnegated` too, so the report check and the evaluation agree.
- **Column-review calls were not tracked.** The optional AI column review spent tokens that never reached `output/usage_history.jsonl`. `record_column_review_usage` now records them, after a success or a failure. The entry lists the task `data_analyst`, and `calibration_ratios` only uses entries whose tasks are exactly the interpreter and the critic, so a column review never skews the analysis estimate.

### Not changed

- The column review's tokens are in the usage history, not in the analysis report JSON, because the review is a separate, separately approved call.

### Validation

- `python -m pytest` (136 passed) and `python -m ruff check .`. The UI test checks that the column review records its usage. No API calls.

### Next work

- None from the known bug list. The audit's design notes (the Critic uses the same model; no coverage tool) remain choices, not defects.

## 2026-12-07 - Goodness-of-fit wording flagged

### Changed

- The fit-wording check (`FIT_OVERCLAIM_PATTERNS` in `app/core/grounding.py`) now also flags wording that claims how well the data fit, which an AIC ranking does not show:
  - "mostly fits", "closely fitted", "fits the data well";
  - "fits a lognormal distribution", "follows a gamma distribution", "is lognormally distributed".
- The third live run's summary ("The handle time data mostly fits a lognormal distribution") now gets the visible warning "Fit wording overstates the evidence…". As before, a hit adds a warning; it does not remove text or block the report.
- Negated wording ("do not follow a lognormal distribution") and plain references ("the lognormal distribution fit") are not flagged.

### Validation

- `python -m pytest` (130 passed; new cases include the live-run sentence and five phrases that must not be flagged) and `python -m ruff check .`. Code-written reports for the evaluation datasets trigger no fit-wording warning. No API calls.

### Next work

- None required; watch for new overclaim phrasings in later live runs.

## 2026-12-07 - Repeated Critic cautions dropped; quick-fill for arrival rate and resources

### Live run result

- A second manual run on the call-center sample (60 per hour, 5 resources) completed both calls: 3,493 input and 417 output tokens, about $0.0021. Both actions were complete sentences of 82 and 74 characters, so the field limits in the prompt worked.
- The Critic passed the report but added two cautions that repeated what the report already said: the fit is a tested candidate, and the inputs are user-supplied.

### Changed

- When inputs are supplied, the report now always shows one code-written caveat: "Offered utilization uses the user-supplied arrival rate and resource count; neither is measured from the duration data." The Analyst observation uses the same text.
- `repeats_caveat` drops a Critic caution when at least 60% of its content words (at least three, compared by their first six letters) appear in a caveat the report already shows. Those caveats are the inputs caveat and the candidate-fit qualification. Cautions with new content are kept. The full Critic reply is still shown in technical details.
- The Critic prompt says which caveats the report always carries and asks for cautions only when they add something.
- Setup has a "Quick fill" box with example values (60/5, 12/2, 120/10) and "Clear both inputs". The number fields stay editable. Their +/- buttons do nothing while a field is empty (Streamlit behavior); the presets avoid retyping values for every test.
- In OpenAI mode, a note above the optional AI column review explains when to use it (unclear columns or unit, or no known rate or resources) and when to skip it.

### Validation

- `python -m pytest` (121 passed; new tests use the two real cautions from the live run) and `python -m ruff check .`. No API calls.

### Confirmed live

- A third manual run (60 per hour, 5 resources): 3,580 input and 418 output tokens, about $0.0021. The Critic still returned the two repeated cautions despite the prompt, and code dropped both. The report showed one warning (the inputs caveat). Both actions were complete (96 and 97 characters).

### Next work

- The summary said the data "mostly fits" lognormal; deterministic grounding does not yet flag that wording.

## 2026-12-07 - First live run of the realigned stages; cut-off text fixed

### Live run result

- A manually initiated run on the call-center sample (60 arrivals per hour, 5 resources) completed both calls without fallback:
  - 3,406 input and 463 output tokens, about $0.0021;
  - latencies of 6.1 and 1.2 seconds;
  - the former design's last run cost $0.0071 and took about 33 seconds.
- The input estimate was within 1%. Output was overestimated (704 vs. 463); calibration now uses this run.
- The report was `ready_for_simulation_input` with qualified fit wording and labeled assumptions. The Critic passed it.

### Fixed

- Both recommended actions were cut off mid-sentence at exactly 140 characters. The API enforces `maxLength` by stopping the text, and the prompt did not state the limits.
- Each stage's instructions now include its field limits, generated from the contract by `describe_limits`, so they cannot drift. This adds about 60 input tokens per call.
- `finish_cut_off_text` ends any AI text that reaches its limit at the last complete sentence, or at the last whole word with an ellipsis. The report warns how many items were shortened.

### Validation

- `python -m pytest` (117 passed; new tests use the two real cut-off sentences) and `python -m ruff check .`. No API calls.

### Next work

- One more manual live run to confirm the actions fit; optionally record column-review usage in the history.

## 2026-12-07 - AI stages realigned with the proposal; reports built by code

### Why

- The audit (`docs/AUDIT_2026-12-07.md`) found the AI output contracts were unbounded relative to the 1,000-token cap. The third stage rewrote the whole report, and the implemented stages had drifted from the proposal's Data Analyst, Interpreter, and Critic roles.

### Changed

- **AI contracts:** each model now writes a small contract (`app/core/ai_contracts.py`):
  - AI 1 `ColumnReviewV1` (optional, before analysis);
  - AI 2 `InterpreterDraftV1`;
  - AI 3 `CriticReviewV1`.
  The worst-case reply sizes are about 760, 955, and 451 tokens against the 1,000-token cap; `app/ai/output_budget.py` computes them and a test enforces them.
- **Code-built reports:** `app/core/report_builder.py` builds `AnalystReportV1`, `InterpreterReportV1`, and `FinalReportV1`. Status, data quality, fit, missing inputs, captions, and the grounding record are computed. The Critic's `remove` and `caution` decisions are applied by code. Items citing unknown observations are removed, not fatal.
- **Calls per run:** a live analysis makes two calls (Interpreter and Critic). The optional column review is a third, separately approved call. It suggests the duration column and unit plus timestamp and resource columns; code then computes an arrival rate and a resource count from the data (`app/analysis/columns.py`), and the user applies them.
- **Fallback:** any AI stage failure, cut-off, or Critic `block` shows the code-written explanation with a warning instead of ending the run (`PipelineResult.ai_fallback`).
- **Readiness:** `ready_for_simulation_input` now also requires at least 30 valid durations, a fitted distribution, at most 20% of rows excluded, and offered utilization no higher than 300%.
- **Data handling:**
  - infinite values are excluded and counted (`non_finite`), not fatal;
  - outliers are counted in the evidence;
  - small utilization never shows as 0.0%.
- **Cost tracking:**
  - only fully successful runs count as completed;
  - usage history stores per-stage tokens and a pipeline version, and only current-version runs calibrate;
  - payloads are sent as compact JSON;
  - the maximum cost uses the contracts' worst-case sizes.
- **Estimated cost on the call-center sample:** about $0.0025 per run (at most $0.0084), or about $0.0037 with the column review. The last measured run of the former design cost $0.0071.
- Removed the status-correction prompt hooks; status is now set by code.
- Added `docs/AI_STAGES.md` and updated the architecture, contract docs, and README.

### Validation

- `python -m pytest` (112 passed). New tests cover:
  - contract size bounds and readiness rules;
  - infinite values and outliers;
  - column profiling and derived inputs;
  - Critic removal, caution, and block;
  - fallback on interpreter or critic failure;
  - removal of unknown citations;
  - the column-review approval in the UI.
- `python -m ruff check .`
- Checked in the running app: the column-review panel and both cost estimates in OpenAI mode, without calling the API, and an Offline run reaching ready status with 72.5% utilization.
- No API calls.

### Next work

- One manually initiated live run, with and without the column review, to confirm reply sizes and calibrate the estimate.
- Run the two-call and three-call comparison on the evaluation set for the written report.

## 2026-12-07 - Architecture audit after a second cut-off live run

### Summary

- A live run with arrival rate and resources failed when the Output stage exceeded the 1,000-token output cap (10,800 tokens, about $0.0071).
- Added [AUDIT_2026-12-07.md](AUDIT_2026-12-07.md). Root cause: the AI output schemas allow replies 10–20 times longer than the cap, and the Output stage restates content the code already computes.
- The audit also found:
  - readiness is granted with no fitted distribution or with a weak fit;
  - outliers and implausible inputs are not flagged;
  - a single infinite value rejects a column;
  - failed runs are recorded as completed in the usage history.

### Validation

- `python -m pytest` (88 passed) and `python -m ruff check .`; the deterministic pipeline was run on 12 unusual datasets. No API calls.

### Next work

- Choose two or three AI calls, then implement the plan in the audit: bounded contracts, a deterministic report shell, graceful failure, and cost-tracking and data fixes.

## 2026-12-07 - Optional arrival rate and resource inputs

### Why

- Every run ended as `needs_more_information` because "arrival rate" and "number of resources" were a fixed default with no way to supply them.
- The developer decided to finish the remaining work without waiting on teammate review, because teammates' availability is uncertain and the deadline is close.

### Added

- Optional **Arrival rate (per hour)** and **Number of resources** fields in the analysis workspace. Changing them resets the token-allowance approval.
- `OperationalInputs` model and `app/analysis/operations.py`: computes the inputs still missing and offered utilization (arrival rate x mean duration / resources, with seconds/minutes/hours converted), deterministically. A known fact flags utilization at or above 100%.
- With both inputs, the Offline report reaches `ready_for_simulation_input` and cites `offered_utilization`. The executive view shows the utilization.
- The shared prompt rules say the inputs are user-supplied and forbid deriving waiting times or queue lengths. This adds about 40 input tokens per call.

### Validation

- `python -m pytest` (88 passed; new tests for missing-input lists, unit conversion, input bounds, ready and overloaded Offline reports, and the estimate)
- `python -m ruff check .`
- Checked in the running app in Offline mode: 60 arrivals per hour and 5 resources on the call-center sample gave "Ready for simulation input" and 72.5% utilization.
- No API calls.

### Next work

- One manual live run with both inputs, to confirm the models report the ready status and quote utilization without deriving other queue metrics.

## 2026-12-07 - Second live run reviewed; overclaim false positives fixed

### Live run result

- A manually initiated live run completed all three calls after the timeout change: 7,625 input and 2,082 output tokens, about $0.0064. Stage latencies were 7.5, 10.5, and 10.2 seconds, well under the 60-second limit.
- The report used the correct status (`needs_more_information`), rated the fit `moderate`, called the distribution the leading tested candidate, and quoted the 13.1% exclusion rate from the evidence.

### Fixed

- Fit-overclaim patterns flagged correct, negated wording such as "no strong evidence against this model" and "not confirmed as the true distribution". The patterns now skip phrases preceded by "no" or "not".
- The scorecard scanned the grounding warning, which quotes the flagged phrase, and counted it as a prohibited claim. Warnings written by deterministic grounding are now excluded from prohibited-claim checks.

### Validation

- `python -m pytest` (77 passed; new tests for negated wording and for excluding grounding warnings from scoring)
- `python -m ruff check .`
- Re-scoring the live report now finds no prohibited claims. No API calls in testing.

### Next work

- Save this run as a second recorded live bundle for the evaluation set.

## 2026-12-07 - OpenAI timeout raised to 60 seconds; per-call latency recorded

### Why the limit changed

- A manual live run completed the Analyst and Interpreter calls (5,224 tokens, about $0.0035). The Output and Grounding call, which writes the largest report, then hit the 30-second timeout. Earlier runs had finished the same step in time, so its duration varies near the limit.
- Charles approved raising `OPENAI_TIMEOUT_SECONDS` from 30 to 60, the existing schema ceiling. The worst-case cost is unchanged: output tokens are still capped at 1,000 per call and there are no retries. Only the time to report a failure increases. The developer's local `.env` was updated to 60 with the developer's approval.

### Added

- Every call records `latency_seconds`. The usage history stores per-stage latency, and the technical view shows it.
- A timeout now names the stage and the limit, states that no retry was made, and warns that OpenAI may still bill the call even though its token use is unknown.

### Validation

- `python -m pytest` (73 passed; new tests for the timeout message without retry, latency recording, and the 60-second bound)
- `python -m ruff check .`
- No API calls in testing.

### Next work

- Repeat the manual live run and check the Output stage's latency in the usage history.

## 2026-12-07 - Distribution-fit overclaiming and the first recorded live run

### Context

- The first complete live run (gpt-4.1-mini, sample `handle_seconds`) worked: all three stages finished, every evidence reference resolved, and the status was correctly needs-more-information. It cost $0.0063 against a $0.0048 estimate; the usage history now calibrates later estimates.
- Problems found in that run:
  - All three agents called the lognormal fit "strong" on the basis of a KS p-value of 0.86, and the final report rated the evidence `strong`.
  - The model calculated the 13.1% exclusion rate itself.
  - One graph caption described the wrong chart, and the same spread was given different wording in different places.

### Added

- `EvidencePackage.excluded_percent`, computed in `app/analysis`.
- `leading_fit_support` and its reason, computed in `app/analysis`:
  - not assessed when nothing was fitted;
  - weak below 30 observations, or when the runner-up is within 4 AIC;
  - otherwise moderate, and never strong.
- Grounding lowers a higher `candidate_fit.evidence_strength` to that level and records the change. Wording that calls a fit strong, confirmed, or proven adds a visible warning.
- Prompt rules: quote numbers from the evidence instead of calculating them; call the top fit the leading tested candidate; describe each graph correctly; use consistent wording.
- Scorer: fit-overclaim phrases are now prohibited by default, and a new check requires the fit strength to stay within the evidence.
- Saved the live run as `evaluation/reports/live-20261207-gpt41mini-handle.json`, the first recorded real-output regression case.
- Offline reports use the computed support level instead of a fixed `moderate`.

### Validation

- `python -m pytest` (70 passed)
- `python -m ruff check .`
- No API calls in testing.

### Next work

- Run one manual live test to confirm the new prompt rules remove the overclaiming wording.

## 2026-12-07 - Status consistency for live Interpreter and Output replies

### Changed

- The fourth manual live run showed the cause of the Interpreter failure: it returned `ready` while listing required operational inputs, which `InterpreterReportV1` rejects. That run used two calls, about $0.0031.
- The Interpreter and Output prompts now state the status rules explicitly.
- Before validation, the AI layer makes contradictory statuses consistent, but only toward caution:
  - Interpreter `ready` with required inputs becomes `needs_more_information`.
  - Final `ready_for_simulation_input` with missing information becomes `needs_more_information`.
  - A status and grounding decision that disagree become `blocked`.
  
  Each correction is recorded in the report's warnings or blocking issues. Statuses are never upgraded, and the strict contract validators are unchanged.
- Non-JSON replies now raise a clear error.

### Validation

- `python -m pytest` (64 passed; new tests cover the Interpreter downgrade through the client, the final-status rules, and non-JSON replies)
- `python -m ruff check .`

### Next work

- Repeat the manual live run to confirm all three stages complete.
- The Interpreter owner should review the prompt wording and the correction rule.

## 2026-12-07 - Clearer live-run failures

### Changed

- A third manual live run, with the 1,000-token limit active, completed the Analyst call and then stopped because the Interpreter reply failed `InterpreterReportV1` validation. It was not cut off: 3,698 input and 1,036 output tokens across two calls, about $0.0031. The error did not say which field failed.
- Schema errors now list up to three failing field locations and messages. The model's reply text is never included.
- After a failed live run, the workspace shows the tokens and cost used before stopping.
- The approval box now unticks immediately after each live run. Previously it stayed ticked on screen until the next interaction.

### Validation

- `python -m pytest` (61 passed; new test confirms field names appear without echoing reply text)
- `python -m ruff check .`

### Next work

- Repeat the manual live run to see which Interpreter field fails, then fix that prompt or rule.

## 2026-12-07 - Token allowance confirmation before OpenAI runs

### Added

- In OpenAI mode, the workspace shows a **Confirm token allowance** box with the expected tokens and cost, the per-call output limit, and the total allowance and maximum cost. **Run analysis** stays disabled until the user ticks the approval.
- The approval applies to one run. It resets after each live run and whenever the dataset, column, or unit changes. Runs cannot be approved when the evidence exceeds the input limit.

### Notes

- A second manual live run failed in the Interpreter stage at 500 output tokens because the Streamlit server was still running code from before the output-limit fix. After a restart the workspace shows the 1,000-token limit ($0.015 maximum). Its Analyst call (1,382 input and 498 output tokens) is in the local usage history; the cut-off Interpreter call was not recorded by the old code.

### Validation

- `python -m pytest` (60 passed; new workspace test confirms Run is disabled until approval and that approval resets when the unit changes)
- `python -m ruff check .`
- Local browser check in OpenAI mode without running; no API calls.

### Next work

- Repeat the manual live run on the restarted workspace to confirm all three stages fit.

## 2026-12-07 - Output limit raised to 1,000 tokens; cut-off and failed replies handled

### Why the limit changed

- The first manually started live run (call-center sample, `handle_seconds`) failed on its first call. The Data Analyst's structured reply was cut off at the 500-token output limit (about 2,400 characters of JSON) and could not be parsed. The Output stage's `FinalReportV1` is larger, and even the short Offline version is about 590 tokens, so 500 could not fit a complete report.
- Charles approved raising `OPENAI_MAX_OUTPUT_TOKENS` from 500 to 1,000, the existing schema ceiling. The worst-case cost per run rises from about $0.012 to about $0.015 at the configured prices; a typical run stays near $0.005. The three-call limit, disabled retries, timeout, and input bound are unchanged.

### Added

- `OpenAIClient` now records token usage for every completed request, including cut-off and invalid replies, so spent tokens appear in the usage history. Before this change, usage was lost when parsing failed.
- A reply cut off by the output limit raises a clear `AIOutputError` naming the stage and the limit; schema mismatches raise a short error instead of a raw JSON dump. Neither is retried.
- The client calls `responses.create` with the stage's strict JSON schema and validates the reply itself; the requested schema is unchanged from the former `responses.parse` call.
- Added a shared prompt rule asking all three agents for compact reports: at most four items per list, one short sentence per statement, and at most two evidence references per item.

### Validation

- `python -m pytest` (59 passed; 3 new fake-client tests for schema requests, cut-off replies, and invalid replies, each with recorded usage)
- `python -m ruff check .`
- No product API calls in testing. The failed live run used one call (roughly $0.001–0.002), which was not recorded because of the bug fixed here.

### Next work

- Repeat the single manually started live run on the sample to confirm all three stages fit and to record the first calibration point.

## 2026-12-04 - Pre-run API cost estimate and local usage history

### Added

- Added `app/ai/cost.py`, which estimates each stage's input and output tokens before a live run. It measures the exact payloads the client would send (evidence, instructions, and response schema), using Offline stage reports as stand-ins for the upstream model outputs. It also computes a hard maximum from the existing input-character and output-token limits.
- Added `OPENAI_PRICE_INPUT_PER_MILLION` and `OPENAI_PRICE_OUTPUT_PER_MILLION` settings, used only for estimates. The defaults ($0.40 and $1.60 per million for gpt-4.1-mini) must be checked against current OpenAI pricing.
- Each live run appends its estimate and actual token counts to the untracked `output/usage_history.jsonl`. Only token counts, model names, and timestamps are stored. Completed three-call runs calibrate later estimates (ratio bounded to 0.25–4×); partial runs are recorded but not used.
- The workspace shows the expected and maximum cost before **Run analysis**, with a per-stage breakdown. The technical view shows the cost of a completed live run.
- Moved stage instructions into constants so the estimate measures the same text the stages send.

### Validation

- `python -m pytest` (56 passed; 8 new cost tests, plus a workspace check that the estimate appears before running)
- `python -m ruff check .`
- Local Streamlit check: the sample data shows about $0.0045 expected and $0.012 maximum per OpenAI run.
- No API calls. Call limits, retries, timeouts, and input/output bounds are unchanged.

### Next work

- Verify the default prices for the configured models.
- Run one manually initiated live run to record the first calibration point.

## 2026-12-04 - Shared offline evaluation set and scorecard

### Added

- Added `evaluation/` with seven synthetic dataset cases: clean, invalid/mixed, all-invalid, constant, sparse, skewed, and outlier-heavy. Each case states the expected status, exact row and exclusion counts, whether a fit may be computed and claimed, outliers, and required missing inputs.
- Added saved `ready`, `needs_information`, and `blocked` stage-output bundles. They cover a fully supported report, invented findings and recommendations, and an upstream Interpreter reference error.
- Added `app/evaluation` (typed case format and a deterministic scorecard). The scorecard checks that references resolve, that no prohibited operational claims appear, and the expected status, counts, fit and chart behavior. It also records API calls and tokens for the later model comparison.
- Added `scripts/build_evaluation_set.py`, which regenerates the datasets and bundles offline with a fixed seed.

### Validation

- `python -m pytest` (47 passed; 14 new evaluation tests, including checks that the scorer catches bad output)
- `python -m ruff check .`
- No API calls; cost limits unchanged.

### Next work

- Other agent owners should review and extend the cases and prohibited-claim patterns.
- Build a manually started comparison script that scores at most one bounded run per case per model configuration.

## 2026-12-04 - Deterministic final-report grounding enforcement

### Added

- Moved field-path resolution into `app/core/evidence_paths.py`; local chat citations reuse it.
- Added `app/core/grounding.py`, applied in the pipeline after all stages (Offline and live). It resolves every final-report, Analyst, and Interpreter evidence reference against the actual typed objects.
- Findings, recommendations, and graph captions with unresolvable references are removed and recorded in `grounding.removed_unsupported_claims`. A candidate fit that names a distribution not computed in `app/analysis` is removed.
- Unresolvable data-quality references, a "usable" data-quality claim with zero valid rows, upstream Analyst/Interpreter reference errors, or an agent-blocked report quarantine the report: AI-written summary, findings, recommendations, captions, and fit are replaced with deterministic blocked content.
- A ready-for-simulation status is downgraded to needs-more-information when the evidence still lists missing inputs, and the change is recorded.

### Validation

- `python -m pytest` (33 passed; 10 new offline grounding tests)
- `python -m ruff check .`
- `python scripts\run_e2e_demo.py --offline` (grounding passed, unchanged offline report)
- No API calls; the API-call ceiling and cost limits are unchanged.

### Next work

- Save ready, needs-information, and blocked final-report fixtures for the shared evaluation set.
- Have a second developer review the remove-versus-block rules in `app/core/grounding.py`.

## 2026-12-03 - Team checkpoint

- Added `CHECKPOINT_2026-12-03.md` to distinguish integrated features from incomplete evaluation,
  grounding enforcement, model comparison, and demo work. Linked it from the architecture and
  team plan so the old planning baseline is not mistaken for current status.
- Verification: documentation review, `python -m pytest`, and `python -m ruff check .`.
- Next: agree on shared evaluation fixtures and scorecard; each owner takes the checkpoint task.
- No product API calls or local inference calls were made.

## 2026-12-02 - Hover delay set to one second

- Set category hover dwell to one second, retaining immediate dismissal and click opening.
- Updated UI text, README, and timing check. Continued serving the app on localhost:8501.
- Verification: offline test suite, Ruff, and browser timing check.
- Next: user review. No product API or local inference calls.

## 2026-12-02 - Hover delay tuned to 0.15 seconds

- Reduced hover dwell to 0.15 seconds with immediate dismissal and click opening preserved.
- Updated UI/README text and browser checks. Pending-state assertions seek within the animation
  to avoid WebDriver latency racing the short delay; reveal is checked after resuming playback.
- Verification: 23 offline tests, Ruff, and offline browser timing/pixel checks.
- Next: user review. No product API or local inference calls.

## 2026-12-02 - Hover delay tuned to 0.35 seconds

- Reduced hover dwell to 0.35 seconds; retained immediate dismissal and the partial-overlay fix.
- Updated UI/README text and browser timings, removing Selenium's default pointer-move delay
  so it does not consume most of the shorter dwell before assertions run.
- Verification: 23 offline tests, Ruff, and offline browser timing/pixel checks.
- Next: user review. No product API or local inference calls.

## 2026-12-02 - Hover delay tuned to 0.65 seconds

- Reduced hover dwell from 0.85 to 0.65 seconds; immediate dismissal and click behavior remain.
- Updated UI text, README, and browser regression timings.
- Verification: 23 offline tests, Ruff, and offline browser timing/pixel checks.
- Next: user review. No product API or local inference calls.

## 2026-12-02 - Shorter hover delay

- Changed category hover dwell from 2 seconds to 0.85 seconds; retained immediate exit,
  cancellation, click opening, and complete hiding during the wait.
- Updated card instructions, README, and browser timing/visual regression checks.
- Verification: 23 offline tests, Ruff, and offline browser checks.
- Next: user review of the faster previews. No product API or local inference calls.

## 2026-12-01 - Prevent partial overlays during hover delay

- Fixed the visibility-only hover delay: descendants can override inherited visibility, so
  the pending overlay now also has zero opacity and no backdrop blur until the two-second dwell
  completes. Pointer exit still cancels immediately; click bypass is unchanged.
- Added a browser regression that forces visible descendants during a frozen pending hover and
  compares screenshots against the overlay removed entirely. This covers content and blur leaks
  missed by the previous parent-only visibility assertion.
- Verification: 23 offline tests, Ruff, and browser timing plus pixel-comparison checks.
- Next: user review of short hovers on the development branch. No model calls were made.

## 2026-12-01 - Two-second hover dwell

- Category previews now require two continuous seconds of pointer hover. Leaving cancels the
  pending reveal or dismisses a visible preview immediately; re-entry starts a fresh wait.
- Click and keyboard-focus behavior stay immediate. The delay runs only in browser CSS.
- Updated card instructions, README, and browser checks for early exit, re-entry, delayed
  appearance, immediate dismissal, and click bypass.
- Verification: 23 offline tests, Ruff, and the offline browser check.
- Next: user review of hover timing. No product API or local inference calls were made.

## 2026-12-01 - In-place category overlays and restored chart layout

- Replaced below-grid previews with viewport overlays using the same full category content.
  Hover/focus is translucent and pointer-transparent; clicking opens an opaque, interactive,
  scrollable category with a sticky Close category control.
- Widened the overview, retained permanent conclusions/charts, and restored the full distribution
  layout (density graph, cumulative fit, candidate ranking). Added a zero baseline to histogram
  bars so observed density displays as filled bars rather than horizontal ticks.
- Updated README instructions and screenshots. Work remains on `gui-overhaul-preview-cards`.
- Verification: 23 offline tests, Ruff, browser checks for all five overlays, preview dismissal,
  click/close, scrolling, histogram bar area, chat behavior, and mobile width.
- Next: user review of the layout and overlay readability before any merge.
- Product OpenAI API calls and local inference calls: none.

## 2026-12-01 - Persistent card charts and shared section previews

- Made actual Altair charts and content visible on cards at all times, removing custom SVG
  thumbnails. The distribution card uses the same chart renderer as the full section.
- Hover/focus reveals the actual section below the card grid. Click pins it; unpin clears it.
  A different hover temporarily replaces the pinned view, which returns on pointer exit.
- All section views are rendered from the completed result; navigation makes no model calls.
- Validation: 23 automated tests, Ruff, and browser checks for hover switching, dismissal,
  pinning, full-card navigation, chart rendering, and responsive layout.
- Next: team feedback on the permanent cards and full section preview flow.

## 2026-12-01 - Content previews inside hover cards

- Added actual section content to all five hover/focus previews: a histogram with candidate
  curves, exclusion chart, executive findings/actions, agent excerpts, and report metadata.
- Previews use existing report values and chart data; the clipped view opens into the full
  section on click. Touch users can see previews without hover.
- Validation: 23 tests passed, Ruff passed; browser checks cover each preview's content,
  graph rendering, full-card click, chat dock, and mobile width.
- Next work: team usability review of preview density and graph readability.
- No local inference or product API calls were made.

## 2026-12-01 - Card workspace and floating chat dock

- Replaced the inactive left navigation with a top menu and workspace entry button.
- Added five result preview cards with hover/focus expansion, full-card selection, and
  full detail views. Analysis controls collapse into setup after a run.
- Moved chat into a compact right dock that expands on hover/focus or can be pinned.
  The collapsed topic is a shortened latest question, computed locally without inference.
- Added narrow-screen positioning, touch controls, reduced-motion styling, and preserved
  report/chat state across navigation; a new run resets the conversation.
- Verification: automated offline navigation/state tests, Ruff, and a Selenium browser
  check of hover, click, dock collapse, and 390px viewport; updated guide screenshots.
- Next: team review of the new navigation and chat usability on their devices.
- No model calls or API credits were used for this change.

Add one entry for every meaningful repository change. Keep entries concise and never include API keys or other secrets.

## 2026-11-17 - Repository opening, simulation, and skeleton

### Added

- Created a modular Python application with separate data, deterministic analysis, AI, orchestration, API, and Streamlit UI layers.
- Added CSV parsing, positive-duration validation, exclusion reporting, descriptive statistics, and typed Pydantic evidence models.
- Added a three-stage OpenAI workflow: data analyst, interpreter, and grounding critic.
- Added structured OpenAI Responses API output parsing and token-usage reporting.
- Added a guided Streamlit test console with disabled future modules, environment readiness checks, included/uploaded data selection, offline/OpenAI modes, result tabs, and JSON download.
- Added an 800-row CC0 synthetic call-center dataset and verified its published SHA-256 checksum.
- Added a command-line end-to-end demo and offline execution mode.
- Added unit, orchestration, safety, and Streamlit interaction tests.
- Added hard API safeguards: three calls maximum per run, no SDK retries, finite timeout, bounded input size, and bounded output tokens.
- Added setup documentation, architecture notes, repository rules, screenshots, and an agent-focused handoff.

### Validation

- `python -m pytest`
- `python -m ruff check .`
- `python -m compileall -q app ui scripts`
- Offline end-to-end run using `handle_seconds`
- Streamlit Test -> Start environment -> Offline run interaction test

### Next work

- Add candidate distribution fitting and fit diagnostics.
- Create versioned evaluation cases for model quality, grounding, latency, and cost.
- Add persistent sessions and grounded follow-up questions.
- Decide whether the optional FastAPI boundary is needed for deployment.

## 2026-11-24 - Three-developer execution plan

### Added

- Added `docs/TEAM_EXECUTION_PLAN.md` to coordinate three agent owners while requiring shared review and cross-agent contributions.
- Assigned primary ownership for the Data Analyst, Interpreter and Simulation Input, and Output and Grounding agents.
- Defined recommendations for deterministic distribution fitting, model-quality and cost evaluation, final report structure, graph visualizations, shared schemas, pull-request review, and scope control.
- Added a three-sprint schedule, evaluation scorecard, and core definition of done.

### Validation

- Confirmed local `main` matches `origin/main` before authoring.
- Reviewed the current schemas, orchestration, analysis, UI, tests, proposal, project requirements, TA feedback, checkpoint guidance, and project-design lecture.
- `python -m pytest`
- `python -m ruff check .`

### Next work

- Team reviews and assigns names to each agent-owner role.
- Agree on stage-specific Pydantic schemas before beginning parallel implementation.
- Start Sprint 1 with deterministic distribution fitting, chart data, and offline final-report output.

## 2026-11-30 - AI assistance log and documentation consolidation

### Added

- Added `docs/AI_LOG.md` to record material AI-assisted development, decisions influenced, affected files, verification, human follow-up, and product API usage.
- Backfilled concise entries for the repository skeleton, team execution plan, and logging consolidation without inventing unavailable token or cost data.
- Updated `AGENTS.md` so future agents must read and maintain both the development and AI logs.
- Clarified that development-assistant usage and paid product OpenAI API calls must be recorded separately.

### Removed

- Removed the redundant untracked `Documentation/AI_Logs` placeholder after verifying that it contained no files.

### Validation

- Verified the redundant directory resolved inside the repository and contained only one empty subdirectory.
- `python -m pytest`
- `python -m ruff check .`

### Next work

- Add an AI log entry in the same change whenever an assistant materially contributes to project work.
- Record live product API usage only when a developer manually initiates a bounded run.

## 2026-11-30 - Deterministic distribution analysis and GUI redesign

### Added

- Added deterministic exponential, gamma, lognormal, and Weibull fitting with AIC ranking, delta AIC, and Kolmogorov-Smirnov diagnostics in `app/analysis`.
- Added typed histogram, density, cumulative distribution, empirical cumulative distribution, and box-plot data to the pipeline result.
- Added an Altair-based visualization workspace with executive, distribution-fit, data-quality, agent-review, and technical-detail views.
- Added clearer evidence qualification, missing-input callouts, responsive metric cards, chart descriptions, and an offline-first workflow.
- Added distribution-analysis tests and refreshed the documented GUI screenshots.

### Validation

- `python -m pytest` (11 passed)
- `python -m ruff check .`
- `python -m compileall -q app ui scripts`
- `python scripts\\run_e2e_demo.py --offline`
- Headless Streamlit walkthrough and screenshot inspection

### Next work

- Define stage-specific versioned response schemas and evaluation fixtures.
- Add a repeatable model-quality, latency, token, and cost scorecard.
- Add prioritized recommendations to the output agent while preserving evidence traceability.

## 2026-11-30 - Versioned final report contract

### Added

- Added strict, modular `FinalReportV1` models for status, data quality, findings, candidate fit, recommendations, graph captions, evidence references, and grounding decisions.
- Made the third bounded AI call the Output and Grounding Agent and retained a derived legacy critic view during consumer migration.
- Added an Offline report composer that produces the same schema without an API key or product API usage.
- Updated the GUI and JSON export to consume the canonical final report and show prioritized next actions.
- Added `docs/FINAL_REPORT_CONTRACT.md` with team ownership, evidence-reference, versioning, review, and compatibility rules.
- Added validation tests for strict fields and contradictory status/grounding combinations.

### Validation

- `python -m pytest` (14 passed during implementation)
- Confirmed the pipeline still performs at most three AI calls per live run.
- Confirmed Offline mode produces `schema_version: 1.0`.

### Next work

- Define versioned analyst and interpreter schemas with evidence references.
- Add saved final-report evaluation fixtures for ready, needs-information, and blocked cases.
- Remove the legacy critic compatibility field after all consumers migrate to `final_report`.

## 2026-11-30 - Versioned analyst and interpreter reports

### Added

- Added strict `AnalystReportV1` and `InterpreterReportV1` contracts with explicit status, observations, conclusions, limitations, missing inputs, unsupported questions, and next actions.
- Added unique observation and conclusion identifiers so downstream claims have traceable lineage.
- Added deterministic validation that rejects Interpreter conclusions referencing unknown or Analyst-unsafe observations and actions referencing unknown conclusions.
- Updated all three live-compatible stages and the Offline pipeline to produce the same versioned contract shapes while preserving the three-call ceiling.
- Added canonical upstream reports to `PipelineResult`, with temporary `AIStageResult` compatibility views for existing consumers.
- Added technical GUI inspection of both reports and documented responsibilities, failure ownership, and contract evolution.

### Validation

- Added version, strict-schema, status, unsafe-observation, unknown-observation, and pipeline lineage tests.
- Automated tests, Ruff, compilation, and Offline end-to-end validation are required before handoff.

### Next work

- Add reusable evaluation fixtures for ready, limited, needs-information, and blocked cases.
- Resolve evidence field paths against the actual serialized source objects.
- Quarantine AI-generated conclusions and recommendations when final grounding is blocked.

## 2026-12-01 - Local grounded report chatbot

### Added

- Added a read-only **Ask report** interface backed by Docker Model Runner's loopback-only OpenAI-compatible endpoint.
- Added bounded local-chat configuration for timeout, context, question, history, output tokens, model, and endpoint.
- Added structured `ChatAnswer` responses with required citations and deterministic citation-path resolution against evidence and all three versioned reports.
- Added a one-call chat service with SDK retries disabled and no ability to rerun agents or access raw CSV rows.
- Added fake-client safety tests, a manual one-call smoke-test script, setup documentation, `.env.example` settings, and repository rules.
- Enabled Docker Model Runner locally on `127.0.0.1:12434`, installed `ai/qwen3`, and enabled the chatbot in the untracked local `.env`.

### Validation

- Local endpoint verified as listening only on `127.0.0.1`.
- Final manual smoke test returned a schema-valid answer with three resolvable citations.
- Earlier manual attempts failed closed on a finite timeout and an invalid response schema; neither was automatically retried.
- Automated tests use a fake local client and make no model or paid API calls.

### Next work

- Monitor local latency and memory use with the active CUDA-backed llama.cpp runner.
- Add evaluation fixtures for refusal behavior, blocked reports, invalid citations, and prompt-injection attempts.
- Add authenticated private-network access only if the application later needs to run from a different machine.
