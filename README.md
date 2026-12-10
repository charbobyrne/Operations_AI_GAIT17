# Operations AI

Operations AI is a Streamlit app that turns a messy CSV of task durations into numbers an
industrial engineer or analyst can use. Python cleans the data, computes the statistics and fits
the distributions. Three connected AI stages then work on those results: AI 1 suggests the
duration column and its unit, AI 2 explains the results in plain language, and AI 3 critiques
that explanation against the evidence. A person confirms the setup and approves every paid call.
The result is a report with a simulation input you can paste. A local model answers follow-up
questions about the finished report.

Repository: https://github.com/charbobyrne/Operations_AI_GAIT17

**AI services and keys**

- **OpenAI API** (`OPENAI_API_KEY` in `.env`): runs AI 1 to AI 3 on `gpt-6.2-sol`. A run makes
  at most three calls and costs about $0.023. Without a key, **Offline** mode runs the whole
  app with no AI calls and no cost.
- **Docker Model Runner with Qwen3** (optional): runs the local report chat. It needs no key;
  see [docs/LOCAL_REPORT_CHAT.md](docs/LOCAL_REPORT_CHAT.md).
- **Anthropic API** (optional, `ANTHROPIC_API_KEY`): only used by the model comparison script.

**Start command** (after the setup below): `python -m streamlit run ui/streamlit_app.py`

This guide gets the test environment running on Windows. It needs Python 3.11 or later.

## Setup

1. Open PowerShell in this repository and create a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install the project:

   ```powershell
   python -m pip install -e ".[dev]"
   ```

3. Copy the environment template:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Open `.env` and replace the empty value with your own OpenAI API key:

   ```text
   OPENAI_API_KEY=your-key-here
   ```

   Do not share or commit `.env`.

## Start the analysis workspace

Run:

```powershell
python -m streamlit run ui/streamlit_app.py
```

The first time Streamlit starts, it may ask for an email address. Leave it blank and press **Enter** to continue. Your browser will then open the application.

## Use the analysis workspace

1. **Open the workspace.** Click **Open workspace**, or use **☰ Menu** at the top.

2. **Start the workspace.** Confirm that the sample dataset and model show **Ready**, then click **Start workspace**. A missing API key does not block Offline mode, and this step does not spend API credits.

3. **Run an analysis.** Use the included call-center sample or upload your own CSV.
   - **Choose the setup.** Select the duration column, its unit, and **Offline** or **OpenAI**. Offline mode is the safe default and spends no credits.
   - **Optional simulation inputs.** Enter an arrival rate and a number of resources, or use **Quick fill**. A report is "ready for simulation input" only with both.
   - **OpenAI mode starts with step 1, the AI column review (AI 1).** Tick the approval and click **Review columns with AI**. Then open the step, read the suggestions and questions, and click **Apply suggestions** to fill the duration column, unit, arrival rate, and resource count. Running without the review needs the box **Run without the AI column review**.
   - **Confirm and run.** Tick the box that confirms the unit and the rows to exclude. In OpenAI mode, also approve the token allowance. Then click **Run analysis**. In OpenAI mode the Interpreter (AI 2) and the Critic (AI 3) run on the same client as AI 1, so the run never makes more than three calls.

   See [docs/AI_STAGES.md](docs/AI_STAGES.md).

4. **Explore the cards.** Charts and key findings are always visible on the cards. Hover over a card for **1 second** to preview the full category in a translucent overlay over your current screen. Moving away immediately dismisses the preview or cancels the wait; each new hover starts a fresh one-second wait. Keyboard focus previews immediately. Click or press Enter to open the same category immediately as an opaque, scrollable view with interactive charts. **Close category** returns to the cards. Open **Analysis setup** to choose data for a new run.

   ![Report overview with interactive category cards](docs/screenshots/05-report-cards.png)

   ![Translucent distribution preview over the current screen](docs/screenshots/07-distribution-hover.png)

   ![Opened category with full-size graphs and a close button](docs/screenshots/08-distribution-open.png)

## Check the cost before an OpenAI run

Below the run controls, the workspace estimates what an OpenAI run on the selected data would cost. It shows the expected cost and the maximum the safety limits allow. Estimating does not call any model. The AI stages receive only the computed summary, not the raw rows, so cost barely changes with file size.

The default model is `gpt-6.2-sol`. A run with the column review costs about $0.023. Prices come from `OPENAI_PRICE_INPUT_PER_MILLION` and `OPENAI_PRICE_OUTPUT_PER_MILLION` in `.env` (defaults $2.00 and $10.00). Check them against OpenAI's current pricing for your models. Each live run saves its token counts to the untracked `output/usage_history.jsonl`, and later estimates are calibrated from those runs.

## Check your work

```powershell
python -m pytest
python -m ruff check .
```

## Command-line runs

Each live run is one bounded run, started by hand.

- `python scripts/run_e2e_demo.py --offline`: the whole pipeline on the sample.
  - Without `--offline` it makes one live run, so keep `--offline` unless you mean to spend credits.
  - `--confirm-exclusions` confirms the unit and the excluded rows.
  - `--column-review` (live only) runs AI 1 first.
- `python scripts/run_evaluation_case.py --case clean_lognormal`: one evaluation case, with its score. Add `--live` for one paid run.
- `python scripts/summarize_model_comparison.py`: rescores the saved T1 model comparison offline.
- `python scripts/check_workspace_browser.py`: browser check of the Offline flow. It needs Selenium, Chrome, and the app on port 8501, and it refreshes `docs/screenshots`.
- Demo video clips for the pitch deck: install the extra with `pip install -e ".[video]"` and run `python -m playwright install chromium`. Then, with the app on port 8501:
  - `python scripts/record_demo_video.py main` records a free Offline rehearsal. Add `--live` for the one paid take (about $0.023): it approves one column review and one run, three calls at most, and asks the local model one question.
  - `python scripts/record_demo_video.py needs-info` records the Offline "Needs more information" run.
  - `python scripts/cut_demo_clips.py` cuts the recordings into timed 1080p clips in `output/video/clips` (not committed).
  - `python scripts/deess_audio.py <video.mp4>` softens harsh "s" sounds in the voiceover. It writes `<video>_deessed.mp4` next to the source and copies the picture untouched.

`ANTHROPIC_API_KEY` in `.env` is optional. Only the T1 model comparison uses it.

## Optional local report chatbot

The **Report assistant** dock on the right uses Docker Model Runner on the same PC. Hover or focus it to expand; move away to collapse it. **Keep open** pins it while you work and also works on touch screens. The compact dock shows your latest question as a topic reminder. It performs one bounded local call only when you submit a question.

![Expanded report assistant dock](docs/screenshots/06-chat-dock.png)

For the one-time Docker setup and `.env` settings, see [docs/LOCAL_REPORT_CHAT.md](docs/LOCAL_REPORT_CHAT.md).

For project structure and developer responsibilities, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

For the shared Output and Grounding Agent schema, see [docs/FINAL_REPORT_CONTRACT.md](docs/FINAL_REPORT_CONTRACT.md).

For the Data Analyst and Interpreter schemas, see [docs/STAGE_REPORT_CONTRACTS.md](docs/STAGE_REPORT_CONTRACTS.md).

For the three-developer agent ownership, sprint schedule, and definition of done, see [docs/TEAM_EXECUTION_PLAN.md](docs/TEAM_EXECUTION_PLAN.md).
