# Operations AI

This guide gets the test environment running on Windows.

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

3. **Run an analysis.** Use the included call-center sample or upload your own CSV. Select a numeric duration column, choose **Offline** or **OpenAI**, and click **Run analysis**. Offline mode is the safe default. OpenAI mode starts with step 1, the AI column review (AI 1): approve it, check its suggestions and the setup, then run the Interpreter (AI 2) and the Critic (AI 3). The three calls share one client and its limit of three calls per run. A run without the column review must be chosen explicitly. See [docs/AI_STAGES.md](docs/AI_STAGES.md).

4. **Explore the cards.** Charts and key findings are always visible on the cards. Hover over a card for **1 second** to preview the full category in a translucent overlay over your current screen. Moving away immediately dismisses the preview or cancels the wait; each new hover starts a fresh one-second wait. Keyboard focus previews immediately. Click or press Enter to open the same category immediately as an opaque, scrollable view with interactive charts. **Close category** returns to the cards. Open **Analysis setup** to choose data for a new run.

   ![Report overview with interactive category cards](docs/screenshots/05-report-cards.png)

   ![Translucent distribution preview over the current screen](docs/screenshots/07-distribution-hover.png)

   ![Opened category with full-size graphs and a close button](docs/screenshots/08-distribution-open.png)

## Check the cost before an OpenAI run

Below the run controls, the workspace estimates what an OpenAI run on the selected data would cost. It shows the expected cost and the maximum the safety limits allow. Estimating does not call any model. The AI stages receive only the computed summary, not the raw rows, so cost barely changes with file size.

Prices come from `OPENAI_PRICE_INPUT_PER_MILLION` and `OPENAI_PRICE_OUTPUT_PER_MILLION` in `.env`. Check them against OpenAI's current pricing for your models. Each live run saves its token counts to the untracked `output/usage_history.jsonl`, and later estimates are calibrated from those runs.

## Check your work

```powershell
python -m pytest
python -m ruff check .
```

## Optional local report chatbot

The **Report assistant** dock on the right uses Docker Model Runner on the same PC. Hover or focus it to expand; move away to collapse it. **Keep open** pins it while you work and also works on touch screens. The compact dock shows your latest question as a topic reminder. It performs one bounded local call only when you submit a question.

![Expanded report assistant dock](docs/screenshots/06-chat-dock.png)

For the one-time Docker setup and `.env` settings, see [docs/LOCAL_REPORT_CHAT.md](docs/LOCAL_REPORT_CHAT.md).

For project structure and developer responsibilities, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

For the shared Output and Grounding Agent schema, see [docs/FINAL_REPORT_CONTRACT.md](docs/FINAL_REPORT_CONTRACT.md).

For the Data Analyst and Interpreter schemas, see [docs/STAGE_REPORT_CONTRACTS.md](docs/STAGE_REPORT_CONTRACTS.md).

For the three-developer agent ownership, sprint schedule, and definition of done, see [docs/TEAM_EXECUTION_PLAN.md](docs/TEAM_EXECUTION_PLAN.md).
