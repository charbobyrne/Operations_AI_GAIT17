# Operations AI assisted development log

## 2026-12-10 - Trimming the final video

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Bring the final video under the 5:00 limit by trimming only the start and end,
  never while the developer is speaking.
- **AI contribution:** found the silent stretches with ffmpeg, measured the speech boundaries,
  cut and re-encoded the video, and updated the submission checklist.
- **Files affected:** both logs; the video and checklist outside the repository.
- **Verification:** audio levels around each cut and the first and last frames.
- **Product OpenAI API:** not called. No product API credits were used.

## 2026-12-10 - Report voice changed to "I" and the submission package

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Write the report in the first person singular, since the developer built the
  project alone.
- **AI contribution:** found and replaced 20 uses of "we", "our" and "us" in the Markdown report
  and the report doc, and rebuilt the Word copy.
- **Files affected:** `docs/FINAL_PROJECT_REPORT.md`, `README.md`, `.gitignore`, both logs;
  the report doc, Word copy and submission folder outside the repo. Also checked the course
  instructions, built the code ZIP and the checklist, and ran the tests from the unpacked ZIP.
- **Verification:** text searches of all three versions.
- **Product OpenAI API:** not called. No product API credits were used.

## 2026-12-09 - De-essing the final video and v1.2

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Make the "s" sounds in the recorded voiceover less harsh, keep the chosen
  setting in the repository, and bring the report counts up to date for v1.2.
- **AI contribution:** measured the recording's high-frequency levels, made three de-essed copies
  with ffmpeg at different strengths, wrote `scripts/deess_audio.py` and its test, and updated
  the report, README and logs.
- **Decisions influenced:** the developer chose the setting by listening: the strongest sounded
  lispy and the gentlest left the S too loud.
- **Files affected:** `scripts/deess_audio.py`, `tests/test_deess_audio.py`, `README.md`,
  `docs/FINAL_PROJECT_REPORT.md`, both logs; the report doc outside the repo. The videos stay
  outside the repository.
- **Verification:** pytest and ruff clean; levels of the output measured with ffmpeg.
- **Product OpenAI API:** not called. No product API credits were used.

## 2026-12-09 - Chat readability, demo beats and first-frame stills

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the unreadable local chat text, show the chart tooltips and the finished
  report in the demo, make each slide open on the previous clip's last frame, and reword the
  results slide for a class audience.
- **AI contribution:** diagnosed the light-theme widget colours inside the dark dock, wrote the
  CSS and its test, added the hover sweep and report beats to the recorder, changed the clip
  stills to first frames, and updated the deck, PowerPoint and script doc.
- **Decisions influenced:** one new continuous take instead of patching single clips, to keep
  continuity; results slide states the pass marks in plain words.
- **Files affected:** `ui/workspace.css`, `tests/test_streamlit_app.py`,
  `scripts/record_demo_video.py`, `scripts/cut_demo_clips.py`, both logs; deck, PowerPoint and
  script doc outside the repo.
- **Verification:** pytest and ruff clean; offline rehearsals and the live take checked frame by
  frame.
- **Product OpenAI API:** yes, once, approved by the developer: a single live take of three
  bounded calls (8,321 tokens, about $0.0224). Rehearsals and tests ran offline.

## 2026-12-09 - Report copy and script in the deck notes

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent, editing the claude.ai
  docs and the Slides artifact.
- **Objective:** Bring the course report and video script in line with the deck, keep a copy of
  the report in the repository, and put the full script in the deck's speaker notes.
- **AI contribution:** corrected the counts (294 tests, 41 commits, 8,546 tokens), added the
  local chat issue to the report, wrote `docs/FINAL_PROJECT_REPORT.md`, and added each slide's
  on-screen line to its notes.
- **Decisions influenced:** the claude.ai doc remains the working draft of the report; the repo
  copy is a snapshot.
- **Files affected:** `docs/FINAL_PROJECT_REPORT.md`, both logs; the report doc, the script doc
  and the deck outside the repo.
- **Verification:** test count checked with pytest (294 passed); ruff clean.
- **Product API usage:** No. No product OpenAI API calls were made and no credits were used.

## 2026-12-09 - Demo video clips and pitch deck (v1.1)

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent, with Playwright and
  ffmpeg, writing the deck in a Slides artifact.
- **Objective:** Make the demo footage for the video pitch, timed to the script, and a deck that
  embeds it, so the developer can present it and record the voiceover.
- **AI contribution:** wrote the recorder and the clip cutter, rehearsed offline, recorded the
  live take, cut eleven clips, built the 17-slide deck; found and fixed the local chat failure.
- **Decisions influenced:** one continuous run cut into clips for continuity; Qwen3 thinking
  turned off for the report chat; the recorder keeps footage of a paid take after a failure.
- **Files affected:** `scripts/record_demo_video.py`, `scripts/cut_demo_clips.py`,
  `app/chat/client.py`, `tests/test_chat.py`, `tests/test_demo_video_plan.py`, `pyproject.toml`,
  `.gitignore`, `README.md`, both logs.
- **Verification:** 294 tests and ruff pass; each clip's frames inspected; the deck's static
  slides rendered and checked.
- **Product API usage:** Yes. Three manual live takes of one bounded run each on gpt-6.2-sol,
  about $0.056 in all (the first two were cut short by recorder bugs, since fixed). The local
  Qwen3 model answered one question per take at no cost.
- **Human follow-up:** present the deck, record the voiceover, export and submit the MP4.

## 2026-12-09 - v1 tag ruleset

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent, using the GitHub CLI.
- **Objective:** Enforce on GitHub that only the owner can manage `v1` tags.
- **AI contribution:** created the "Protect v1 tags" ruleset at the developer's request and recorded
  it in `AGENTS.md` and the development log.
- **Decisions influenced:** none; the developer chose the policy.
- **Files affected:** `AGENTS.md`, both logs; the repository's GitHub settings.
- **Verification:** the API response showed the ruleset active with the intended pattern, rules and
  bypass.
- **Product API usage:** No product API credits were used.

## 2026-12-09 - Version 1 tag and contribution rules

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Close version 1, record how returning teammates contribute, and tag the repo.
- **AI contribution:** wrote the development-log entry and the "Versions and tags" rules in
  `AGENTS.md`, committed, and created the `v1.0-final` tag at the developer's request.
- **Decisions influenced:** none; the rules record the developer's decisions.
- **Files affected:** `AGENTS.md`, both logs.
- **Verification:** offline tests and ruff before committing.
- **Product API usage:** No product API credits were used.
- **Human follow-up:** push the tag when ready.

## 2026-12-08 - Video pitch script (D3)

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent, writing in a Claude Doc.
- **Objective:** Script the 4-5 minute video pitch against the final-project instructions.
- **AI contribution:** wrote a timed shot list and voiceover (4:45, about 530 words), a running-order
  timeline and a recording checklist, using the numbers from the V1 browser walkthrough.
- **Decisions influenced:** the live demo uses the included call-center sample in OpenAI mode; the
  "needs more information" beat is a pre-recorded Offline run.
- **Files affected:** none in the repository (the script is a separate document); this log.
- **Verification:** segment times sum to 4:45; on-screen numbers checked against the V1 run.
- **Product API usage:** No product API credits were used. Recording the demo will cost about
  $0.023 per take.
- **Human follow-up:** record, edit and submit the video by 2026-12-13.

## 2026-12-08 - Final report draft (D2)

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent, writing in a Claude Doc.
- **Objective:** Draft the written report against the final-project instructions.
- **AI contribution:** wrote every required section from the repository's docs and logs, drew the
  system workflow diagram and the model cost-versus-completion chart.
- **Decisions influenced:** the contributions section credits the work as the repository records it.
- **Files affected:** none in the repository (the report is a separate document); this log.
- **Verification:** facts checked against the proposal, T1, P4 and V1 docs and the git history.
- **Product API usage:** No product API credits were used.
- **Human follow-up:** review the draft, then export the report as a PDF.

## 2026-12-07 - V3 docs current

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Make the README, architecture and stage docs, and screenshots match the final code.
- **AI contribution:** compared each doc with the code and UI, rewrote the run steps and cost
  sections, fixed the browser-check script for the exclusion confirmation, regenerated screenshots.
- **Decisions influenced:** stale unreferenced screenshots removed rather than kept.
- **Files affected:** `README.md`, `docs/AI_STAGES.md`, `docs/ARCHITECTURE.md`,
  `scripts/check_workspace_browser.py`, `docs/screenshots/`, both logs.
- **Verification:** offline tests, ruff, the Selenium browser check in Offline mode; script flags
  checked against their parsers.
- **Product API usage:** No product API credits were used for V3.
- **Human follow-up:** none.

## 2026-12-07 - V1 full regression

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Run the freeze regression end to end on the final code and default model.
- **AI contribution:** ran the offline checks, the 13 scenarios offline and live one per command,
  compared live with offline, walked the OpenAI flow in the browser, found and fixed one UI gap
  (AI 1 note not shown on the page), wrote the V1 record.
- **Decisions influenced:** the data-quality summary is shown in the Data quality view; no change
  to any AI stage or limit.
- **Files affected:** `ui/streamlit_app.py`, `tests/test_streamlit_app.py`,
  `docs/V1_REGRESSION_2026-12-07.md`, `.gitignore` (`output/v1/`), both logs.
- **Verification:** 291 offline tests, ruff, scorecard on every saved live report, the browser run.
- **Product API usage:** Yes, on gpt-6.2-sol: 13 scenario runs (~$0.27) and 1 UI run (~$0.023),
  three calls each, no retries. Each run was started by hand.
- **Human follow-up:** none.

## 2026-12-07 - Evaluation set and P4 on gpt-6.2-sol

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Verify the new default model on the shared evaluation set and the proposal's
  feasibility test before committing the switch.
- **AI contribution:** added a one-case live runner, ran every case and the P4 runs one per
  command, read every AI sentence of the P4 reports, recorded the results.
- **Decisions influenced:** P4 criteria and verdict rule kept exactly as written for gpt-4.1-mini;
  P4 runs without AI 1, as its protocol specifies.
- **Files affected:** `scripts/run_evaluation_case.py`, `evaluation/README.md`, the P4 and T1 docs,
  both logs.
- **Verification:** evaluation set 8/8; P4 C1-C7 on all runs; independent check 11/11 per run.
- **Product API usage:** Yes, on gpt-6.2-sol: 7 evaluation runs (~$0.094), 3 P4 runs and 1
  planted-claim call (~$0.050). At most two calls per run, no retries.
- **Human follow-up:** none.

## 2026-12-07 - Default model switched to gpt-6.2-sol

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Make the T1 recommendation the app's default, on the developer's decision.
- **AI contribution:** changed the default model and prices, sent sol's reasoning setting from the
  catalog, limited cost calibration to the configured model, updated tests and the T1 doc.
- **Decisions influenced:** reasoning effort from one source (the catalog) rather than a new
  setting; old-model history kept but no longer used for calibration.
- **Files affected:** `app/core/config.py`, `.env.example`, `app/ai/client.py`, `app/ai/cost.py`,
  `tests/test_model_comparison.py`, `tests/test_cost_estimate.py`, the T1 doc, both logs; the
  untracked `.env` (model lines only).
- **Verification:** 291 offline tests and ruff; one manually started live run of the P3 flow on
  the sample data (`run_e2e_demo.py --column-review --confirm-exclusions`): three calls on one
  client (AI 1, Interpreter, Critic), all on gpt-6.2-sol, no fallback, grounding passed, the review
  recorded in the report, calibration entry with only the two analysis stages.
- **Product API usage:** Yes, one run: 3 calls, 7,801 tokens, about $0.023 (estimate $0.024). No retries.
- **Human follow-up:** the developer made the model decision.

## 2026-12-07 - P3: AI 1 in the standard OpenAI flow

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Make the column review the first step of every OpenAI run, as in the proposal's
  workflow, within the limit of three calls per run.
- **AI contribution:** designed the flow (AI 1, human review, AI 2 and AI 3 on one client),
  implemented the UI, pipeline and demo-script changes, wrote the tests and updated the docs.
- **Decisions influenced:** reuse one client so the existing call limit covers the whole run
  instead of adding a new counter; allow skipping AI 1 only by an explicit choice; record the
  user's review in the report; reset the review after each live run.
- **Files affected:** `ui/streamlit_app.py`, `app/orchestration/pipeline.py`, `app/core/models.py`,
  `app/core/report_builder.py`, `app/ai/stages.py`, `scripts/run_e2e_demo.py`,
  `tests/test_pipeline.py`, `tests/test_streamlit_app.py`, README, ARCHITECTURE, AI_STAGES, both logs.
- **Verification:** 289 offline tests and ruff; browser check of the layout with no model call.
- **Product API usage:** None. All tests use fake clients or a fake SDK.
- **Human follow-up:** one manually started live run to confirm the flow end to end.

## 2026-12-07 - Contrast words in the negation check

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Stop the fit-overclaim check flagging sentences that deny the claim with "rather than".
- **AI contribution:** found the false alarm while reading T1 results, added "rather than" and
  "instead of" to the negation words, and added tests for both directions.
- **Decisions influenced:** a contrast only counts when it comes before the claim, so a real
  overclaim followed by "rather than" is still caught.
- **Files affected:** `app/core/grounding.py`, `tests/test_grounding.py`, both logs.
- **Verification:** 284 offline tests and ruff; saved T1 runs rescored offline.
- **Product API usage:** None. No model was called.
- **Human follow-up:** none.

## 2026-12-07 - T1 rounds 2 and 3 and the chart

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Collect enough runs to compare failure rates fairly, then chart reliability against cost.
- **AI contribution:** advised rerunning every model rather than only those that failed; added
  rounds and confidence intervals to offline scoring; ran 70 single runs; read removals by eye;
  built and checked the chart (validated colors, no label collisions, tooltip and table view).
- **Decisions influenced:** failures kept as data; no code change between rounds; luna's cause
  reported as likely, not proven, for runs without the diagnostic.
- **Files affected:** `app/evaluation/comparison.py`, `scripts/summarize_model_comparison.py`,
  `tests/test_model_comparison.py`, `docs/T1_MODEL_COMPARISON_2026-12-07.md`,
  `docs/T1_MODEL_COMPARISON_CHART.html`, both logs.
- **Verification:** 280 offline tests and ruff; chart checked in the browser.
- **Product API usage:** Yes. 70 runs: OpenAI about $0.25, Anthropic (developer's own key) about
  $0.78; at most two calls per run, no retries. Development-assistant usage is separate.
- **Human follow-up:** team chooses the replacement model.

## 2026-12-07 - T1 model comparison

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Compare the current model with cheaper and stronger OpenAI and Anthropic models
  under identical limits, ahead of the gpt-4.1-mini shutdown on 2027-01-14.
- **AI contribution:** built the model catalog, the bounded Claude client, the `--model` option,
  offline scoring and tests; wrote the criteria before the runs; started each of the 35 runs as its
  own command; read the Critic issues by eye; wrote the results.
- **Decisions influenced:** keep the 1,000-token cap for reasoning models; no server-side refusal
  fallback; failures recorded rather than rerun; comparison runs kept out of cost calibration;
  gpt-6.2-sol recommended over the rule's pick (gpt-6.1-terra) because terra's Critic removed
  correct text.
- **Files affected:** `app/ai/catalog.py`, `app/ai/anthropic_client.py`, `app/ai/client.py`,
  `app/core/config.py`, `.env.example`, `pyproject.toml`, `scripts/run_e2e_demo.py`,
  `app/evaluation/comparison.py`, `scripts/summarize_model_comparison.py`,
  `tests/test_model_comparison.py`, `docs/T1_MODEL_COMPARISON_2026-12-07.md`, both logs.
- **Verification:** 278 offline tests and ruff; 35 manually started single runs scored by code.
- **Product API usage:** Yes. OpenAI: 20 runs, about $0.13. Anthropic (the developer's own key,
  added to `.env` by the developer): 15 runs, about $0.37. Every run was one bounded pipeline run
  of at most two calls, with no retries. Development-assistant usage is separate from these.
- **Human follow-up:** the team chooses the replacement model before the default is changed.

## 2026-12-07 - P2 exclusion confirmation and the P4 feasibility test

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Add the proposal's user approval of exclusions (P2), then run the proposal's feasibility test (P4) against criteria fixed before the runs.
- **AI contribution:**
  - implemented the approval step, the feasibility dataset and case, the independent number check, the planted-claim Critic check and the tests;
  - wrote the criteria before the live runs;
  - read every AI sentence of the three reports and recorded the verdict.
- **Decisions influenced:**
  - The planted claims use neutral IDs, so the Critic is not told what to look for.
  - The independent check imports nothing from the app.
  - A caution alone does not count as catching a claim.
  - The first attempt is recorded as a failure rather than rerun until it passes.
- **Files affected:** `app/analysis/statistics.py`, `app/core/models.py`, `app/orchestration/pipeline.py`, `app/core/report_builder.py`, `app/evaluation/cases.py`, `app/evaluation/scorecard.py`, `app/evaluation/feasibility.py`, `ui/streamlit_app.py`, `scripts/run_e2e_demo.py`, `scripts/build_evaluation_set.py`, `scripts/check_feasibility_numbers.py`, `scripts/run_planted_claim_check.py`, `evaluation/cases.json`, the new dataset, tests, the P4 doc and both logs.
- **Verification:** the automated tests and Ruff, offline (fake clients only); the independent recomputation; the scorer and a manual reading of the live reports.
- **Product OpenAI API usage:** Yes, in two attempts. Each had 3 bounded pipeline runs of two calls and 1 Critic call, on gpt-4.1-mini, with no retries. The first used 15,332 input and 1,223 output tokens; the second used 15,471 input and 1,273 output tokens; about $0.016 in total.
- **Outcome:** the first attempt failed on C7 (overstated fit wording that code and the Critic missed). After the pattern and prompt fix, the second attempt passed every criterion.
- **Human follow-up:** None for P4; T1 is next.

## 2026-12-07 - Below-minimum warning in the report; dismissal check

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Stop the AI from calling the below-minimum warning acceptable, as it did in the live changeover rerun.
- **AI contribution:** Implemented the report warning, the prompt rule, the grounding and scorer check, the repeat topic and tests; updated the checks doc and both logs.
- **Decisions influenced:** A dismissal adds a warning rather than removing text; only the engineer accepts a risk.
- **Files affected:** `app/core/report_builder.py`, `app/core/grounding.py`, `app/evaluation/cases.py`, `app/ai/stages.py`, `tests/test_grounding.py`, `tests/test_dataset_fixes.py`, the checks doc and both logs.
- **Verification:** 233 automated tests and Ruff, offline; an offline run of all sample files; rescoring a saved live report; one manually initiated live rerun of the changeover scenario (clean score).
- **Product OpenAI API usage:** Yes, for the rerun only: 1 bounded run of two calls on gpt-4.1-mini, no retries, 4,702 input and 375 output tokens, about $0.0025. The fix and tests used no API credits.
- **Human follow-up:** None for this item.

## 2026-12-07 - Fixes for the four High dataset findings

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the High findings from the P1 dataset checks: clock-text durations, rounded data and KS, fits below the observed minimum, and peak arrivals.
- **AI contribution:** Designed and implemented the four fixes, their tests, and the offline check across all sample files; updated the checks doc and both logs.
- **Decisions influenced:** Warn about the peak rather than block ready; a sample-size-aware threshold for the below-minimum warning; M:SS text is converted only in duration-named columns.
- **Files affected:** `app/data/csv_loader.py`, `app/analysis/distributions.py`, `app/analysis/simulation_input.py`, `app/analysis/columns.py`, `app/analysis/operations.py`, `app/core/models.py`, `app/core/report_builder.py`, `ui/streamlit_app.py`, `tests/test_dataset_fixes.py`, the checks doc and both logs.
- **Verification:** 225 automated tests and Ruff, offline; an offline run of 13 sample files; a manually initiated live rerun of the four new scenarios, scored with the evaluation scorer (all clean).
- **Product OpenAI API usage:** Yes, for the rerun only: 4 bounded runs of two calls each on gpt-4.1-mini, no retries, 18,700 input and 1,602 output tokens, about $0.010. The fixes and tests used no API credits.
- **Human follow-up:** Decide whether the below-minimum caution should also appear in the report warnings.

## 2026-12-07 - P1 simulation-input card and 12 dataset checks

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Make the proposal's "possible simulation input" usable, then test it live on every scenario, including four new ones.
- **AI contribution:**
  - designed and implemented the code-built simulation inputs, the card, the Interpreter rule and the tests;
  - built four new scenarios;
  - ran and annotated 12 live checks;
  - measured the effects behind each finding (probability below the minimum, KS on spread values, per-hour arrival rates).
- **Decisions influenced:**
  - Code builds every number; the AI may only quote the expression exactly.
  - A failing runner-up is withheld.
  - The proposed fix order puts trust in "ready" results first.
- **Files affected:** `app/analysis/simulation_input.py`, `app/analysis/distributions.py`, `app/core/models.py`, `app/core/report_builder.py`, `app/ai/stages.py`, `ui/streamlit_app.py`, `ui/workspace.py`, `scripts/build_test_scenarios.py`, the 4 new scenario CSVs and README, tests, the checks doc, and both logs.
- **Verification:** 210 automated tests and Ruff, offline; a browser check; the scorer on all 12 live reports.
- **Product OpenAI API usage:** Yes. There were 12 bounded runs of two calls each on gpt-4.1-mini, with no retries. They used 54,339 input and 4,754 output tokens, for about $0.029. One talk-time attempt stopped in analysis before any API call.
- **Human follow-up:** Choose which findings to fix before P4 and T1.

## 2026-12-07 - Project assessment

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Assess the project's purpose and usefulness for an industrial engineer, against the proposal, the course brief and the TA feedback.
- **AI contribution:** Read the proposal, the briefs, the TA feedback, the checkpoint, the audit and the code. Mapped the app onto a simulation-study workflow and drafted the gap analysis and priorities.
- **Decisions influenced:** Pending team review. The recommendation is to finish four open deliverables rather than add architecture.
- **Files affected:** `docs/PROJECT_ASSESSMENT_2026-12-07.md` and both logs.
- **Verification:** Every claim about the code was checked against `main` (for example, that the fitted parameters appear only in the JSON, and that all live runs used gpt-4.1-mini).
- **Product OpenAI API usage:** None.
- **Human follow-up:** Choose which priority items to do before the final report and the video.

## 2026-12-07 - Topic-based Critic repeat rule

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Drop Critic cautions that rephrase caveats the report already shows, which word overlap kept missing.
- **AI contribution:** Designed the topic patterns and the per-sentence rule, checked them against every live caution and new point, and wrote the tests.
- **Decisions influenced:**
  - Every sentence must be covered, so a mixed caution keeps its new point.
  - Targeted cautions keep the old rule, because they point at a claim.
- **Files affected:** `app/core/report_builder.py`, `tests/test_pipeline.py`, the checks doc, and both logs.
- **Verification:** 194 automated tests and Ruff, with offline clients only. The saved live reports were re-scored locally.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Live rerun: semicolon export

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Confirm live that Quick fill example inputs block the ready status.
- **AI contribution:** Ran the scenario once, scored the report, and measured why two Critic cautions were kept.
- **Decisions influenced:** The rule is confirmed. A topic-based repeat rule is recorded as a possible next step.
- **Files affected:** `docs/LIVE_SCENARIO_CHECKS_2026-12-07.md` and both logs.
- **Verification:** The evaluation scorer was clean.
- **Product OpenAI API usage:** Yes. One bounded run of two calls on gpt-4.1-mini, with no retries, used 3,890 input and 407 output tokens, for about $0.0022.
- **Human follow-up:** Decide whether to make the repeat rule topic-based.

## 2026-12-07 - Example inputs block ready

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Apply the developer's decision that Quick fill example inputs cannot give a ready status.
- **AI contribution:** Recommended blocking over labeling, then implemented the readiness rule, the help text and the tests, and updated the docs.
- **Decisions influenced:** The rule is per input (singular or plural wording), so typing over one example value leaves only the other blocking. Derived inputs are unaffected.
- **Files affected:** `app/analysis/operations.py`, `ui/streamlit_app.py`, `tests/test_readiness.py`, the scenario README, the checks doc, and both logs.
- **Verification:** 185 automated tests and Ruff, with offline clients only.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Tighter Critic repeat check

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Drop Critic cautions that restate the derived-inputs caveat or the unit blocker.
- **AI contribution:** Measured word overlap for the live cautions and for new cautions, then reworded two code-written texts, adjusted the word matching, and added a test.
- **Decisions influenced:** The 0.6 threshold is unchanged. Repeats now score 0.8 or more, and new points score 0.33 or less.
- **Files affected:** `app/core/report_builder.py`, `app/analysis/operations.py`, `tests/test_pipeline.py`, the checks doc, and both logs.
- **Verification:** 180 automated tests and Ruff, with offline clients only.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Live reruns after fixes A to H

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Confirm the prompt and evidence changes on live output.
- **AI contribution:** Ran the machine-cycles and clinic scenarios once each, scored both reports, and compared them with the earlier runs.
- **Decisions influenced:** Fixes A, B, F and H are confirmed. Two minor follow-ups were recorded in the checks doc.
- **Files affected:** `docs/LIVE_SCENARIO_CHECKS_2026-12-07.md` and both logs.
- **Verification:** The evaluation scorer was clean on both reports.
- **Product OpenAI API usage:** Yes. There were two bounded runs of two calls each on gpt-4.1-mini, with no retries. They used 8,076 input and 777 output tokens, for about $0.0044.
- **Human follow-up:** Decide on item I and on the optional repeat-check tightening.

## 2026-12-07 - Fixes A to H

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the eight issues found in the live scenario checks.
- **AI contribution:**
  - edited the prompt rules;
  - changed the readiness blockers and the unit-doubt fact;
  - added a wider repeat check, the best-fit pattern, the millisecond unit, and number formatting;
  - wrote the tests.
- **Decisions influenced:**
  - Fixes go in code wherever the AI could otherwise get the number wrong (rows needed, unit doubt), with prompt rules only as backup.
  - Comparing a caution against the union of caveats used a measured threshold, checked on real and new cautions.
- **Files affected:** `app/ai/stages.py`, `app/analysis/operations.py`, `app/analysis/statistics.py`, `app/analysis/distributions.py`, `app/core/report_builder.py`, `app/core/grounding.py`, `app/core/ai_contracts.py`, `app/data/csv_loader.py`, `ui/streamlit_app.py`, tests, the scenario README, the checks doc, and both logs.
- **Verification:** 179 automated tests and Ruff, with fake or offline clients only.
- **Product OpenAI API usage:** None.
- **Human follow-up:** A live rerun to confirm the prompt changes; a team decision on item I.

## 2026-12-07 - Live checks: remaining scenarios

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Run the product pipeline live on the machine, loan, clinic and semicolon scenarios, annotate each, and compare all eight.
- **AI contribution:**
  - ran each scenario once with the demo script;
  - checked every report with the evaluation scorer;
  - traced the "user-supplied" wording to the shared prompt rule;
  - wrote the annotations and a prioritized list of changes.
- **Decisions influenced:** The list of candidate fixes (A to I) in `docs/LIVE_SCENARIO_CHECKS_2026-12-07.md`. Nothing was changed in code.
- **Files affected:** `docs/LIVE_SCENARIO_CHECKS_2026-12-07.md` and both logs.
- **Verification:** The evaluation scorer on all four reports; pytest and Ruff.
- **Product OpenAI API usage:** Yes. There were four bounded runs of two calls each (Interpreter and Critic) on gpt-4.1-mini, with no retries. They used 15,174 input and 1,699 output tokens, for about $0.0087.
- **Human follow-up:** The team should choose which fixes to make, and decide whether Quick fill inputs may give a ready status.

## 2026-12-07 - Input provenance

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Record where the arrival rate and resource count came from, and carry the derivation caveats into the report.
- **AI contribution:** Added per-value sources and bounded notes to the inputs model, source-aware wording for facts and caveats, the app wiring, a demo-script option, and tests.
- **Decisions influenced:** The source is tracked per value, because a rate and a count can come from different places. Typing in a field always makes it the user's own value.
- **Files affected:** `app/core/models.py`, `app/analysis/columns.py`, `app/analysis/operations.py`, `app/core/report_builder.py`, `ui/streamlit_app.py`, `scripts/run_e2e_demo.py`, tests, and both logs.
- **Verification:** 168 automated tests and Ruff with fake clients only; Offline check in the browser preview.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Live checks: IT tickets and ER

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** At the developer's request, run the OpenAI checks on the IT tickets and ER scenarios.
- **AI contribution:** Ran one analysis run on IT tickets with the demo script, and on ER one column review followed by one analysis run (one-off scratch script, separate clients, no retries). Reviewed and scored the reports.
- **Decisions influenced:** One finding recorded: derived inputs are labeled "user-supplied", and their caveats do not reach the report.
- **Files affected:** Both logs. Reports are in untracked `output/`.
- **Verification:** Evaluation scorer on both reports (no failures); usage history entries.
- **Product OpenAI API usage:** Yes. Five calls at the developer's explicit request: about 9,400 tokens, about $0.0049 (gpt-4.1-mini). No key was printed or logged.
- **Human follow-up:** Decide whether to record input provenance.

## 2026-12-07 - Fixes from the live scenario checks

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the two findings from the live warehouse and drive-thru runs.
- **AI contribution:** Made the utilization evaluation pattern depend on whether inputs exist, and added a readiness blocker for a leading candidate that fails the KS check. Replaced test data that no continuous distribution fits, and added tests.
- **Decisions influenced:** The developer chose to fix both. Readiness now requires a candidate that passes the fit check.
- **Files affected:** `app/evaluation/cases.py`, `app/evaluation/scorecard.py`, `app/analysis/operations.py`, tests, the scenario README, and both logs.
- **Verification:** 162 automated tests and Ruff; Offline scenario runs.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Live scenario checks

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** At the developer's request, run the OpenAI pipeline on the warehouse and drive-thru scenarios and review the wording.
- **AI contribution:** Added inputs and usage recording to `scripts/run_e2e_demo.py`, ran one bounded live run per scenario, and reviewed both reports against the evidence and the evaluation patterns.
- **Decisions influenced:** Two findings recorded for the developer: an outdated utilization pattern, and readiness when the fit check fails.
- **Files affected:** `scripts/run_e2e_demo.py` and both logs. Reports are in untracked `output/`.
- **Verification:** pytest, Ruff, an Offline script run, and the recorded usage history.
- **Product OpenAI API usage:** Yes. The assistant ran two pipeline runs (four calls) at the developer's explicit request: 7,932 tokens in total, about $0.0041 (gpt-4.1-mini). No key was printed or logged.
- **Human follow-up:** Decide on the two findings.

## 2026-12-07 - Fixes for the test-scenario problems

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the five problems the new test scenarios exposed.
- **AI contribution:** Implemented delimiter detection, KS-based weak fit support, the default duration column and unit, the overload warning, and the long-duration unit check, with tests. Re-ran the scenarios Offline and updated their README.
- **Decisions influenced:** Overload keeps the ready status and adds a warning, because simulating an overloaded system is valid. The unit check covers seconds and minutes, not hours. All rules stay in deterministic code.
- **Files affected:** `app/data/csv_loader.py`, `app/analysis/distributions.py`, `app/analysis/operations.py`, `app/core/report_builder.py`, `app/ai/stages.py`, `ui/streamlit_app.py`, `scripts/build_test_scenarios.py`, the scenario README, tests, and both logs.
- **Verification:** 159 automated tests and Ruff with fake clients only; Offline scenario runs.
- **Product OpenAI API usage:** None.
- **Human follow-up:** Optional OpenAI runs on four scenarios.

## 2026-12-07 - Manual test scenarios

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Provide test data unlike the call-center sample, to find problems before larger changes.
- **AI contribution:** Designed and generated eight synthetic scenarios, ran each Offline, and documented the results and five problems found.
- **Decisions influenced:** Scenarios are seeded and regenerable. The problems are recorded for the developer to prioritize, not fixed in the same change.
- **Files affected:** `scripts/build_test_scenarios.py`, `sample_data/test_scenarios/` (eight CSVs and a README), and both logs.
- **Verification:** Offline runs of every scenario; pytest and Ruff.
- **Product OpenAI API usage:** None.
- **Human follow-up:** Choose which problems to fix; optional OpenAI runs on the suggested scenarios.

## 2026-12-07 - Open bug fixes: negation and column-review usage

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the remaining known bugs before moving on.
- **AI contribution:** Replaced the fixed negation lookbehinds with a clause-based check shared by grounding and the evaluation scorecard. Recorded column-review usage in the history and kept it out of calibration. Added tests for both.
- **Decisions influenced:** One shared matcher for both checkers; column-review usage goes in the history, not the analysis report.
- **Files affected:** `app/core/grounding.py`, `app/evaluation/scorecard.py`, `app/ai/cost.py`, `app/orchestration/pipeline.py`, `ui/streamlit_app.py`, tests, and both logs.
- **Verification:** 136 automated tests and Ruff with fake clients only.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Goodness-of-fit wording check

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Flag summary wording such as "mostly fits a lognormal distribution", found in the third live run.
- **AI contribution:** Added deterministic patterns for goodness-of-fit wording, with tests for flagged and unflagged phrases.
- **Decisions influenced:** Keep the check as a visible warning instead of removing text, consistent with the existing fit-wording rule.
- **Files affected:** `app/core/grounding.py`, `tests/test_grounding.py`, and both logs.
- **Verification:** 130 automated tests and Ruff with fake clients only; offline evaluation datasets checked for false positives.
- **Product OpenAI API usage:** None.
- **Human follow-up:** None required.

## 2026-12-07 - Repeated Critic cautions and input quick-fill

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Stop the Critic's cautions from repeating caveats already in the report, and let testers fill the arrival rate and resource count without typing.
- **AI contribution:** Reviewed the second live run. Added deterministic repeat detection against code-written caveats, a standing inputs caveat, a clearer Critic prompt, the quick-fill presets, a note on when to use the column review, and tests.
- **Decisions influenced:** Repeats are removed by code, not by another model call. Presets fill editable fields instead of replacing them, so any real value can still be entered.
- **Files affected:** `app/core/report_builder.py`, `app/ai/stages.py`, `ui/streamlit_app.py`, `tests/test_pipeline.py`, `tests/test_streamlit_app.py`, and both logs.
- **Verification:** 121 automated tests and Ruff with fake clients only; Offline check in the browser preview.
- **Product OpenAI API usage:** None by the assistant. The developer's manual run used about $0.0021 (two calls).
- **Human follow-up:** One manual live run to confirm the warnings.

## 2026-12-07 - Live run review and cut-off text

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Review the first live run of the realigned stages and fix the cut-off recommendation text.
- **AI contribution:** Compared actual tokens, cost, and latency with the estimate. Found that both actions were cut at exactly the 140-character limit. Added prompt limits generated from the contracts, clean finishing of cut-off text, and tests.
- **Decisions influenced:** Keep the hard length limits, which guarantee the reply size; tell the model the limits; end cut-off text cleanly with a visible warning instead of raising the limits.
- **Files affected:** `app/ai/output_budget.py`, `app/ai/stages.py`, `app/orchestration/pipeline.py`, tests, and both logs.
- **Verification:** 117 automated tests and Ruff with fake clients only.
- **Product OpenAI API usage:** None by the assistant. The developer's manual run used about $0.0021 (two calls).
- **Human follow-up:** One more manual live run.

## 2026-12-07 - Stage realignment

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the root causes found in the architecture audit by realigning the AI stages with the revised proposal.
- **AI contribution:** Designed and implemented:
  - the bounded AI contracts and the worst-case size check;
  - the code-built reports;
  - the Interpreter and Critic stages, the optional column review, and data-derived inputs;
  - the fallback, readiness rules, cost-tracking fixes, UI changes, tests, and documentation.
- **Decisions influenced:** The developer chose to realign with the proposal. The assistant proposed making the column review optional, so a user picks two or three calls. Status and readiness stay in code; a failed stage falls back to computed text instead of ending the run.
- **Files affected:**
  - `app/core/ai_contracts.py`, `app/core/report_builder.py`, `app/core/models.py`;
  - `app/ai/stages.py`, `app/ai/cost.py`, `app/ai/output_budget.py`, `app/ai/client.py`;
  - `app/analysis/columns.py`, `app/analysis/operations.py`, `app/analysis/statistics.py`, `app/analysis/distributions.py`;
  - `app/orchestration/pipeline.py`, `app/evaluation/cases.py`, `evaluation/cases.json`, `ui/streamlit_app.py`;
  - tests, docs, and both logs.
- **Verification:** 112 automated tests and Ruff with fake clients only; Offline checks in the browser preview.
- **Product OpenAI API usage:** None.
- **Human follow-up:** One manual live run with and without the column review.

## 2026-12-07 - Architecture audit

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Find the underlying causes of repeated live-run failures before making further fixes.
- **AI contribution:** Read the contracts, stages, client, grounding, pipeline, and cost code. Measured per-stage payload and schema sizes, stress-tested 12 unusual datasets offline, and wrote the audit and the fix plan.
- **Decisions influenced:** Proposed bounded AI output contracts, a deterministic report shell, and an optional reduction from three to two calls, pending the developer's choice.
- **Files affected:** `docs/AUDIT_2026-12-07.md` and both logs.
- **Verification:** 88 tests and Ruff; offline stress runs.
- **Product OpenAI API usage:** None by the assistant. The developer's failed live run used about $0.0071.
- **Human follow-up:** Choose between three small stages, which the revised proposal commits to, and two calls.

## 2026-12-07 - Operational inputs

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Let users supply the arrival rate and resource count so a run can reach `ready_for_simulation_input`.
- **AI contribution:** Explained why every run reported missing information, then implemented the input model, deterministic utilization calculation, pipeline and Offline-report wiring, UI fields, prompt rule, and tests.
- **Decisions influenced:** Keep utilization in `app/analysis`, never computed by a model; treat the inputs as user-supplied, not validated against the data; keep the status correction toward caution unchanged.
- **Files affected:** `app/core/models.py`, `app/analysis/operations.py`, `app/orchestration/pipeline.py`, `app/ai/stages.py`, `ui/streamlit_app.py`, `tests/test_operational_inputs.py`, `tests/test_pipeline.py`, and both logs.
- **Verification:** 88 automated tests and Ruff with fake clients only; an Offline run in the browser preview.
- **Product OpenAI API usage:** None.
- **Human follow-up:** Run one manual live test with both inputs.

## 2026-12-07 - Live run review and overclaim false positives

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Review the developer's second live report and fix problems in the deterministic checks.
- **AI contribution:** Scored the report with the evaluation scorer, found that negated wording and the system's own warning were flagged as overclaims, then fixed the patterns and the scorer and added tests.
- **Decisions influenced:** Treat "no"/"not" before fit wording as a correct qualification; exclude grounding-written warnings from prohibited-claim scoring.
- **Files affected:** `app/core/grounding.py`, `app/evaluation/scorecard.py`, `tests/test_grounding.py`, and both logs.
- **Verification:** 77 automated tests and Ruff, with fake clients only; the live report re-scored with no prohibited claims.
- **Product OpenAI API usage:** None by the assistant. The developer's manual run used about $0.0064 (three calls).
- **Human follow-up:** Review the negation rule with the team before extending the overclaim patterns.

## 2026-12-07 - Output stage timeout

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Diagnose the live run that timed out in the Output and Grounding stage, and make call durations visible.
- **AI contribution:** Identified from the usage history that the third call hit the 30-second timeout. After the developer chose the fix, raised the limit to the existing 60-second ceiling, added latency recording and a clear timeout error, and wrote tests and log entries.
- **Decisions influenced:** Raise the timeout instead of shortening the report; keep no-retry behavior; record latency as the architecture's evaluation rules require.
- **Files affected:** `app/core/config.py`, `app/core/models.py`, `app/ai/client.py`, `app/ai/cost.py`, `.env.example`, tests, and both logs (plus the developer's untracked `.env` timeout line).
- **Verification:** 73 automated tests and Ruff, with fake clients only.
- **Product OpenAI API usage:** None by the assistant. The developer's timed-out run used about $0.0035 in recorded calls, plus an unknown amount for the timed-out call.
- **Human follow-up:** Run once more and review the stage latencies.

## 2026-12-07 - Fit overclaiming fix and recorded live run

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Review the first successful live report, then fix the overstated distribution-fit claims and the model-calculated percentage.
- **AI contribution:** Reviewed all three stage reports against the evidence and the design rules. Implemented the deterministic exclusion percentage and fit-support level, the grounding cap and wording warning, the prompt rules, the scorer checks, and the recorded live bundle with tests.
- **Decisions influenced:**
  - Cap the fit rating at moderate, because a fitted-parameter KS test cannot confirm a fit.
  - Warn about overstated wording instead of deleting otherwise useful findings.
  - Keep real model output as a regression case.
- **Files affected:** `app/analysis/statistics.py`, `app/analysis/distributions.py`, `app/core/models.py`, `app/core/grounding.py`, `app/ai/stages.py`, `app/evaluation/`, `evaluation/`, tests, `docs/FINAL_REPORT_CONTRACT.md`, and both logs.
- **Verification:** 70 automated tests and Ruff, with fake clients and saved bundles only.
- **Product OpenAI API usage:** None by the assistant. The developer's successful manual run cost $0.0063; today's five manual attempts totaled about $0.017.
- **Human follow-up:** Run one live test to confirm the wording change; the Data Analyst owner should review the fit-support thresholds.

## 2026-12-07 - Live status consistency fix

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Fix the Interpreter schema failure revealed by the field-level error, and prevent the same contradiction in the Output stage.
- **AI contribution:** Identified the "ready with required inputs" contradiction; added explicit prompt rules and a recorded correction applied only toward caution; added tests and log entries.
- **Decisions influenced:** Keep contract validators strict and apply corrections only in the AI layer before validation; never upgrade a status; record every correction for the user.
- **Files affected:** `app/ai/stages.py`, `app/ai/client.py`, `tests/test_ai_safety.py`, `tests/test_pipeline.py`, and both logs.
- **Verification:** 64 automated tests and Ruff, with fake clients only.
- **Product OpenAI API usage:** None by the assistant. The developer's fourth manual run used two calls, about $0.0031.
- **Human follow-up:** Run once more to confirm the full pipeline, then have the Interpreter owner review the correction rule.

## 2026-12-07 - Interpreter schema failure diagnostics

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Find out why the third live run's Interpreter reply failed validation, and make the cause visible on the next run.
- **AI contribution:** Confirmed from the local usage history that the reply was not cut off. The likely causes are rules the API schema cannot express (unique IDs, or "ready" status with required inputs) or a field constraint. Added field-level error details without the reply text, a spent-token notice on failure, and the approval reset.
- **Decisions influenced:** Diagnose from a field-level error on the next run rather than guess at prompt changes.
- **Files affected:** `app/ai/client.py`, `ui/streamlit_app.py`, `tests/test_ai_safety.py`, and both logs.
- **Verification:** 61 automated tests and Ruff, with fake clients only.
- **Product OpenAI API usage:** None by the assistant. The developer's third manual run used two calls, about $0.0031.
- **Human follow-up:** Run once more and share the field-level error.

## 2026-12-07 - Token allowance confirmation

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Requested by the developer: show token estimates and require confirmation of the token allowance before an OpenAI run.
- **AI contribution:** Found from the error screenshot and the usage history that the second failed run used pre-fix code; implemented the confirmation box, the approval reset rules, a workspace test, and log entries; restarted the local server.
- **Decisions influenced:** Approval applies to one run and resets on any change to the data selection; the run is blocked while the evidence exceeds the input limit.
- **Files affected:** `ui/streamlit_app.py`, `tests/test_streamlit_app.py`, and both logs.
- **Verification:** 60 automated tests, Ruff, and a browser check of the box in OpenAI mode without starting a run.
- **Product OpenAI API usage:** None by the assistant. The developer's two earlier manual runs used about $0.004 in total.
- **Human follow-up:** Approve and run one live test on the sample data.

## 2026-12-07 - Live-run output limit failure

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Diagnose the first live run's `AnalystReportV1` JSON error and make live runs complete without hiding spent tokens.
- **AI contribution:** Identified the 500-token output cut-off from the error position and SDK behavior; implemented the raised limit (after the developer chose it), cut-off and schema-error handling, usage recording on failure, the compact-report prompt rule, tests, and log entries.
- **Decisions influenced:** Raise the output limit to the existing 1,000 ceiling instead of changing report schemas; record usage before validating replies; fail clearly with no retry.
- **Files affected:** `app/ai/client.py`, `app/ai/stages.py`, `app/core/config.py`, `.env.example`, `tests/test_ai_safety.py`, and both logs.
- **Verification:** 59 automated tests and Ruff, using fake clients only.
- **Product OpenAI API usage:** The developer manually started one live run before this change; it made one bounded call that failed on the output limit. No product API calls were made during the fix or its tests.
- **Human follow-up:** Run one manual live test on the sample data to confirm all three stages finish within 1,000 tokens.

## 2026-12-04 - Pre-run API cost estimate

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Let users see the expected and maximum API cost of a dataset before an OpenAI run, and improve the estimate from earlier runs.
- **AI contribution:** Measured offline payload sizes, which showed that cost depends on the evidence summary rather than the row count. Implemented the estimator, price settings, local usage history with bounded calibration, the workspace display, tests, and documentation.
- **Decisions influenced:** Estimate from the exact payloads with a character-based token heuristic instead of adding a tokenizer dependency; show a hard maximum derived from the existing safety limits; keep history local, untracked, and limited to token counts; calibrate only from completed runs.
- **Files affected:** `app/ai/cost.py`, `app/ai/stages.py`, `app/core/config.py`, `app/orchestration/pipeline.py`, `ui/streamlit_app.py`, `.env.example`, `.gitignore`, tests, README, and both logs.
- **Verification:** 56 automated tests, Ruff, and a local browser check of the estimate in Offline mode.
- **Product OpenAI API usage:** None. Estimates make no model calls, and tests use fake usage records.
- **Human follow-up:** Confirm the per-token prices for the configured models.

## 2026-12-04 - Shared evaluation set

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Build the shared offline evaluation set and scorecard named in the December 3 checkpoint, with no API cost.
- **AI contribution:** Designed the case format, generated synthetic datasets and saved bundles, and implemented the deterministic scorecard, tests, generator script, and documentation.
- **Decisions influenced:** Keep fixtures in a top-level `evaluation/` folder shared by tests and future comparisons; score after grounding enforcement; treat saved bundles as hand-authored stand-ins, not model recordings; make live scoring possible only with an explicitly passed client.
- **Files affected:** `app/evaluation/`, `evaluation/`, `scripts/build_evaluation_set.py`, `tests/test_evaluation_set.py`, `docs/ARCHITECTURE.md`, and both logs.
- **Verification:** 47 automated tests and Ruff; negative tests confirm the scorer flags unresolved references, prohibited claims, and wrong expectations.
- **Product OpenAI API usage:** None. All cases ran in Offline mode.
- **Human follow-up:** The Data Analyst and Interpreter owners should review case expectations and prohibited-claim patterns.

## 2026-12-04 - Final-report grounding enforcement

- **Assistant or tool:** Claude Code (Claude Opus 5.5) development agent.
- **Objective:** Complete the Output and Grounding checkpoint item: resolve evidence paths deterministically and keep unsupported or blocked content away from the user-facing report.
- **AI contribution:** Reviewed the repository status, then implemented the shared path resolver, the grounding enforcement module, pipeline integration, offline tests, and documentation.
- **Decisions influenced:** Remove optional unsupported items instead of blocking the whole report; block and quarantine when required sections or upstream reports are unsupported; record every change rather than repairing it silently; keep enforcement in `app/core` with no model calls.
- **Files affected:** `app/core/evidence_paths.py`, `app/core/grounding.py`, `app/chat/grounding.py`, `app/orchestration/pipeline.py`, `tests/test_grounding.py`, `docs/FINAL_REPORT_CONTRACT.md`, and both logs.
- **Verification:** 33 automated tests, Ruff, and an Offline end-to-end run.
- **Product OpenAI API usage:** None. All work and tests used Offline mode; no product or local-model calls were made.
- **Human follow-up:** A non-owner should review the remove-versus-block rules before the evaluation fixtures are built on them.

## 2026-12-03 - Project status and team checkpoint

- Assistant: Codex. Objective: reconcile the integrated repository with the older execution plan
  and identify concrete remaining work for three developers.
- Decisions influenced: put the current baseline in a dated checkpoint; prioritize shared fixtures,
  deterministic grounding validation, then bounded model comparison and demo rehearsal.
- Files: `docs/CHECKPOINT_2026-12-03.md`, `docs/ARCHITECTURE.md`,
  `docs/TEAM_EXECUTION_PLAN.md`, and both logs.
- Verification: documentation review, pytest, and Ruff. Product OpenAI API usage: none;
  local inference usage: none.

## 2026-12-02 - One-second hover delay

- Assistant: Codex. Objective: apply the requested delay and keep the same localhost address.
- Updated workspace presentation, README, browser timing check, and both logs.
- Verification: offline tests, Ruff, and browser check. Product OpenAI API usage: none.

## 2026-12-02 - Set hover delay to 0.15 seconds

- Assistant: Codex. Objective: apply the user's requested timing adjustment.
- Updated workspace CSS generation/caption, README, browser checks, and both logs.
- Verification: 23 offline tests, Ruff, and browser animation/pixel checks; pending-state
  checks freeze the animation within its delay to avoid timing races from browser automation.
- Product OpenAI API usage: none. Local inference usage: none.

## 2026-12-02 - Set hover delay to 0.35 seconds

- Assistant: Codex. Objective: apply the user's requested timing adjustment.
- Updated workspace CSS generation/caption, README, browser timing checks, and both logs.
- Verification: 23 offline tests, Ruff, and browser timing/pixel checks.
- Product OpenAI API usage: none. Local inference usage: none.

## 2026-12-02 - Set hover delay to 0.65 seconds

- Assistant: Codex. Objective: apply the user's requested timing adjustment.
- Updated workspace CSS generation/caption, README, browser checks, and both logs.
- Verification: 23 offline tests, Ruff, and browser timing/pixel checks.
- Product OpenAI API usage: none. Local inference usage: none.

## 2026-12-02 - Adjust hover dwell to 0.85 seconds

- Assistant: Codex. Objective: apply the user's requested shorter hover delay.
- Changed the CSS animation delay, UI/README text, and browser timing assertions while
  preserving cancellation and the partial-overlay fix. Updated both logs.
- Verification: 23 offline tests, Ruff, and browser timing/pixel checks.
- Product OpenAI API usage: none. Local inference usage: none.

## 2026-12-01 - Partial hover overlay regression

- Assistant: Codex.
- Objective: fix the premature partial layer shown in the user's screenshot.
- Decision: hide the whole overlay with opacity and disable backdrop blur during the delay,
  rather than relying solely on inherited visibility. Test rendered pixels as well as DOM state.
- Files: `ui/workspace.css`, `scripts/check_workspace_browser.py`, and both logs.
- Verification: 23 offline tests, Ruff, browser timing checks, and a pending-overlay screenshot
  comparison with deliberately visible descendants to cover the original test's blind spot.
- Product OpenAI API usage: none. Local inference usage: none.

## 2026-12-01 - Delayed card hover previews

- Assistant: Codex.
- Objective: wait two seconds on pointer entry and dismiss immediately on pointer exit.
- Decision: a CSS visibility animation delays only hover previews; removing hover cancels it.
  Clicked categories bypass the animation, with no server timers or model calls.
- Files: workspace helper/CSS, browser check, README, and both logs.
- Verification: 23 offline tests, Ruff, and browser timing/cancellation checks.
- Product OpenAI API usage: none. Local inference usage: none.

## 2026-12-01 - Viewport category previews and full-size graphs

- Assistant: Codex.
- Objective: preserve readable conclusions on cards and show the actual full category over the
  current screen on hover, becoming opaque and interactive on click.
- Decisions: reuse the same category DOM for previews and opened views; use CSS for hover without
  server/model calls; use a translucent background with blur to keep graphs legible; explicitly
  anchor histogram bars to zero. Preserve the original distribution section's chart arrangement.
- Files: `ui/streamlit_app.py`, `ui/workspace.py`, `ui/workspace.css`, GUI tests, browser check,
  README, screenshots, and development log.
- Verification: 23 offline tests, Ruff, Selenium hover/click/scroll/mobile checks, screenshot review.
- Product OpenAI API usage: none. Local inference usage: none.
- Next: user visual review on the isolated GUI branch.

## 2026-12-01 - Permanent card content and full-page previews

- Assistant: Codex.
- Objective: show high-quality charts at all times and use the actual detail section as the hover preview.
- Contribution: reused the Altair chart renderer, replaced expanding thumbnails with persistent
  content, implemented browser-only hover section switching and session-state pinning, updated
  tests and documentation, removed the temporary SVG thumbnail helper.
- Verification: offline automated and browser checks, screenshot inspection, Ruff.
- Product OpenAI API usage: none. Local inference usage: none.
- Human follow-up: review full-section pinning with the team.

## 2026-12-01 - Actual content in category previews

- Assistant: Codex.
- Objective: show partial graphs and report sections on hover rather than explanatory text alone.
- Contribution: added static SVG chart thumbnails and actual report excerpts to each category, clipped
  preview styling, browser assertions, and a screenshot for the guide.
- Decisions: render from existing pipeline data; pointer and keyboard reveal content with no
  server/model request; clicking opens the complete section.
- Verification: automated tests, Ruff, and browser checks of all five hover previews.
- Product OpenAI API usage: none. Local inference usage: none.
- Human follow-up: review graph scale and hover readability.

## 2026-12-01 - Workspace interaction redesign

- Assistant: Codex.
- Objective: replace inactive sidebar and result tabs with preview cards and a compact chat dock.
- Contribution: implemented top navigation, CSS hover/focus cards, detail navigation, right-side
  chat expansion/pinning, deterministic topic text, responsive styles, tests, and guide updates.
- Decisions: retain native keyboard-operable buttons; hover never makes provider calls;
  recent-question excerpts provide a topic reminder rather than an AI-generated summary.
- Verification: offline Streamlit interaction tests and Selenium browser checks with screenshots.
- Product OpenAI API usage: none. Local inference usage: none.
- Human follow-up: review tablet/touch behavior and category previews with the team.

This log records material AI assistance used to develop the repository. It complements `DEVELOPMENT_LOG.md`:

- `DEVELOPMENT_LOG.md` records what changed in the project.
- `AI_LOG.md` records how AI assisted, which decisions it influenced, how the work was checked, and whether the product's OpenAI API was called.

Do not include API keys, secrets, sensitive data, verbatim private prompts, or hidden reasoning. Summarize the useful context and outcome instead. Development-assistant usage is not the same as running the project's paid OpenAI pipeline.

## Entry template

```text
## YYYY-MM-DD - Short task title

- Assistant or tool:
- Objective:
- AI contribution:
- Decisions influenced:
- Files affected:
- Verification:
- Product OpenAI API usage:
- Human follow-up:
```

## 2026-11-17 - Repository skeleton and test environment

- **Assistant or tool:** OpenAI Codex development agent; web research for public sample data and official OpenAI structured-output guidance.
- **Objective:** Establish a scalable Python foundation, guided Streamlit test interface, sample dataset, and bounded three-stage AI pipeline.
- **AI contribution:** Reviewed project sources; proposed the modular architecture; implemented data, analysis, AI, orchestration, API, UI, test, documentation, and sample-data components; generated and verified interface screenshots.
- **Decisions influenced:** Separate deterministic calculations from AI interpretation; use typed evidence and structured outputs; retain analyst, interpreter, and critic stages; provide offline testing; cap API calls and disable automatic retries.
- **Files affected:** Initial `app/`, `ui/`, `tests/`, `scripts/`, `sample_data/`, README, architecture, handoff, screenshots, and repository rules.
- **Verification:** Unit tests, Ruff, compilation, Streamlit interaction testing, checksum verification, and an offline end-to-end run.
- **Product OpenAI API usage:** None during automated development or validation. The project client was implemented, but tests and demonstrations used offline or fake clients.
- **Human follow-up:** Each developer must supply a private local API key and manually initiate any live smoke test.

## 2026-11-24 - Team execution and agent ownership plan

- **Assistant or tool:** OpenAI Codex development agent; local PDF and text review of the proposal, project requirements, lecture material, checkpoint guidance, and TA feedback.
- **Objective:** Create a practical plan for three developers who each manage an agent while contributing across the full pipeline.
- **AI contribution:** Compared the current implementation with project requirements and drafted agent responsibilities, shared contracts, visualization recommendations, evaluation criteria, review rotation, sprint schedule, and definition of done.
- **Decisions influenced:** Charles owns the Output and Grounding Agent; deterministic distribution fitting and graphs precede prompt changes; model comparisons use a repeatable quality, latency, token, and cost rubric; optional simulation work remains deferred until the core passes.
- **Files affected:** `docs/TEAM_EXECUTION_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_LOG.md`, and README links.
- **Verification:** Nine tests, Ruff, Git diff checks, and validation of documentation link targets.
- **Product OpenAI API usage:** None. Source review and repository authoring did not run the product pipeline.
- **Human follow-up:** Assign the remaining named owners and approve the shared Pydantic contracts before parallel implementation.

## 2026-11-30 - Logging consolidation

- **Assistant or tool:** OpenAI Codex development agent.
- **Objective:** Clarify the empty `Documentation/AI_Logs` folder and establish a tracked AI-assistance log alongside the development log.
- **AI contribution:** Inspected both documentation trees and Git tracking; identified that the empty folder was an untracked legacy placeholder; defined separate purposes and mandatory fields for the development and AI logs.
- **Decisions influenced:** Store both active logs under the tracked `docs/` directory; require future agents to update both logs when AI materially assists work; explicitly distinguish development assistance from paid product API calls.
- **Files affected:** `AGENTS.md`, `docs/AI_LOG.md`, and `docs/DEVELOPMENT_LOG.md`.
- **Verification:** Confirmed the redundant directory contained only one empty subdirectory; documentation review and repository checks.
- **Product OpenAI API usage:** None.
- **Human follow-up:** Future entries should be added during the same change that used AI assistance.

## 2026-11-30 - Visualization and analysis workspace upgrade

- **Assistant or tool:** OpenAI Codex development agent; Selenium used only for local visual verification.
- **Objective:** Improve the GUI and add useful, statistically grounded visualizations without delegating calculations to an LLM.
- **AI contribution:** Implemented deterministic distribution fitting and chart-data builders; redesigned the Streamlit workflow and result hierarchy; added Altair charts, typed result models, tests, documentation, and refreshed screenshots.
- **Decisions influenced:** Keep one chart library in the interface; default to Offline mode; present conclusions before diagnostics; qualify fit rankings as candidates rather than proof; keep all statistics in `app/analysis` and expose chart-ready values through orchestration.
- **Files affected:** `app/analysis/distributions.py`, `app/core/models.py`, `app/orchestration/pipeline.py`, `app/ai/stages.py`, `ui/streamlit_app.py`, tests, `pyproject.toml`, README, architecture notes, logs, and screenshots.
- **Verification:** Eleven automated tests, Ruff, compilation, offline end-to-end execution, local Streamlit walkthrough, and screenshot inspection.
- **Product OpenAI API usage:** None. Automated and visual validation used Offline mode and did not spend API credits.
- **Human follow-up:** Review the candidate-fit presentation with the team and define the output agent's prioritized recommendation schema.

## 2026-11-30 - Versioned Output and Grounding contract

- **Assistant or tool:** OpenAI Codex development agent.
- **Objective:** Give all three developers a modular, flexible, and enforceable target for final pipeline output.
- **AI contribution:** Designed and implemented `FinalReportV1`, evidence-reference models, status invariants, prioritized recommendations, graph captions, Offline composition, the third-stage structured-output prompt, compatibility adaptation, UI consumption, tests, and team documentation.
- **Decisions influenced:** Preserve the three-call limit by combining output composition and grounding in the third stage; keep `EvidencePackage` authoritative; require evidence references for material sections; version serialized contracts explicitly; retain a temporary critic adapter for incremental migration.
- **Files affected:** Core report and pipeline models, AI stages, orchestration, Streamlit UI, end-to-end script, tests, README, architecture, contract documentation, and project logs.
- **Verification:** Fourteen tests during implementation, strict-schema rejection tests, status-invariant tests, and Offline pipeline validation.
- **Product OpenAI API usage:** None. All implementation and tests used local or fake clients.
- **Human follow-up:** Team review of field names and status meanings; then define versioned analyst and interpreter contracts and add evaluation fixtures.

## 2026-11-30 - Versioned upstream agent reports

- **Assistant or tool:** OpenAI Codex development agent.
- **Objective:** Distribute grounding responsibility upstream so the Output Agent receives interpretable, traceable Analyst and Interpreter results instead of repairing generic summaries.
- **AI contribution:** Designed and implemented `AnalystReportV1`, `InterpreterReportV1`, observation and conclusion IDs, deterministic lineage validation, live-compatible prompts, Offline composition, compatibility views, tests, UI inspection, and team documentation.
- **Decisions influenced:** Make the Analyst own safe-for-interpretation observations; require the Interpreter to cite those observation IDs; require next actions to cite Interpreter conclusions; validate lineage before the Output Agent call; preserve the three-call safety ceiling and incremental consumer migration.
- **Files affected:** Stage models, lineage validator, AI stages, pipeline models and orchestration, GUI, tests, architecture, README, stage-contract documentation, and project logs.
- **Verification:** Automated schema, lineage, pipeline, lint, compilation, and Offline end-to-end checks; no live model calls.
- **Product OpenAI API usage:** None. Tests use deterministic Offline output or a fake client.
- **Human follow-up:** The Analyst and Interpreter owners should review field names, statuses, and lineage rules before extending prompts or evaluation fixtures.

## 2026-12-01 - Local report chatbot

- **Assistant or tool:** OpenAI Codex development agent; Docker Desktop Model Runner with local `ai/qwen3` for manual verification.
- **Objective:** Add a private, no-per-token-cost chatbot that explains completed reports without rerunning agents or weakening grounding controls.
- **AI contribution:** Designed and implemented the local provider, bounded chat service, structured answer and citation contracts, deterministic citation resolver, Streamlit chat interface, fake-client tests, manual smoke test, Docker setup, configuration, safety rules, and documentation.
- **Decisions influenced:** Keep chat read-only; use typed reports rather than raw CSV rows; require at least one resolvable citation; perform one explicit local call with no retries; bind Model Runner to loopback only; keep local chat separate from the three paid pipeline agents.
- **Files affected:** `app/chat/`, runtime settings, `.env.example`, Streamlit UI, tests, smoke-test script, README, architecture, local-chat documentation, repository rules, and project logs.
- **Verification:** Twenty-two automated tests during implementation; Docker endpoint and model installation checks; three manually initiated local attempts (one finite timeout, one schema rejection, one successful grounded answer). The failures did not trigger automatic retries.
- **Product OpenAI API usage:** None. The successful smoke test and two failed attempts used only the locally installed Qwen model.
- **Human follow-up:** Monitor local latency and memory use; keep port 12434 private and never add public port forwarding.
