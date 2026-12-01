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

1. **Open the workspace.** Overview, Simulations, and Reports are intentionally disabled. Click **Analysis workspace**.

   ![Only the analysis workspace is enabled](docs/screenshots/01-test-locked.png)

2. **Start the workspace.** Confirm that the sample dataset and model show **Ready**, then click **Start workspace**. A missing API key does not block Offline mode, and this step does not spend API credits.

   ![Environment readiness screen](docs/screenshots/02-environment-ready.png)

3. **Run an analysis.** Use the included call-center sample or upload your own CSV. Select a numeric duration column, choose **Offline** or **OpenAI**, and click **Run analysis**. Offline mode is the safe default. OpenAI mode makes exactly three bounded API calls.

4. **Review the result.** Start with **Executive view** for the conclusion, missing operational inputs, and record quality. Use **Distribution fit** for the histogram, fitted density curves, cumulative comparison, box plot, and candidate ranking. **Data quality**, **Agent review**, and **Technical details** provide progressively deeper evidence. You can also download the JSON report.

   ![Completed offline test result](docs/screenshots/03-test-results.png)

   ![Distribution-fit visualizations and candidate ranking](docs/screenshots/04-distribution-visualizations.png)

## Check your work

```powershell
python -m pytest
python -m ruff check .
```

## Optional local report chatbot

The **Ask report** tab can use Docker Model Runner on the same PC to explain a completed report without OpenAI API charges. The chatbot is read-only, performs one bounded local call per question, and requires valid citations to report fields.

For the one-time Docker setup and `.env` settings, see [docs/LOCAL_REPORT_CHAT.md](docs/LOCAL_REPORT_CHAT.md).

For project structure and developer responsibilities, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

For the shared Output and Grounding Agent schema, see [docs/FINAL_REPORT_CONTRACT.md](docs/FINAL_REPORT_CONTRACT.md).

For the Data Analyst and Interpreter schemas, see [docs/STAGE_REPORT_CONTRACTS.md](docs/STAGE_REPORT_CONTRACTS.md).

For the three-developer agent ownership, sprint schedule, and definition of done, see [docs/TEAM_EXECUTION_PLAN.md](docs/TEAM_EXECUTION_PLAN.md).
