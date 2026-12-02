# Local report chatbot

The report chatbot uses Docker Model Runner to answer questions about a completed Operations AI report without spending OpenAI API credits. It is read-only: it cannot rerun agents, change results, access raw CSV rows, or make uncited claims.

## Architecture

The chatbot receives only the bounded `EvidencePackage`, `AnalystReportV1`, `InterpreterReportV1`, `FinalReportV1`, recent chat messages, and the current question. It performs one local-model call per explicit user submission.

Every response must validate as a `ChatAnswer` and include at least one citation. Citation paths are resolved against the supplied source objects before the answer is displayed. An invalid citation blocks the response without retrying.

## One-time Docker Desktop setup

Requirements:

- Docker Desktop with Docker Model Runner support
- Enough RAM or GPU memory for the selected model
- No public port forwarding to the Model Runner endpoint

In PowerShell:

```powershell
docker desktop start
docker desktop enable model-runner --tcp=12434
docker model pull ai/qwen3
docker model status
docker model list
```

Confirm that port `12434` is listening only on loopback:

```powershell
Get-NetTCPConnection -LocalPort 12434 -State Listen
```

The expected local address is `127.0.0.1`. Docker Model Runner does not authenticate requests, so do not expose this port to the LAN or internet.

## Application configuration

Add these settings to the untracked `.env` file:

```text
LOCAL_AI_ENABLED=true
LOCAL_AI_BASE_URL=http://localhost:12434/engines/v1
LOCAL_AI_MODEL=ai/qwen3
LOCAL_AI_TIMEOUT_SECONDS=120
LOCAL_AI_MAX_OUTPUT_TOKENS=600
LOCAL_AI_MAX_INPUT_CHARACTERS=20000
LOCAL_AI_MAX_HISTORY_MESSAGES=10
LOCAL_AI_MAX_QUESTION_CHARACTERS=1000
```

Restart Streamlit after changing `.env`. Run an analysis and hover over the **Report assistant** dock on the right, or use **Keep open** to pin it. Keyboard focus also expands the dock. Use **Check local model connection** before submitting the first question. Moving away collapses the dock to a short reminder of your latest question; this reminder uses no model call.

## Manual smoke test

The smoke test performs exactly one local inference call and uses no OpenAI API credits:

```powershell
python scripts/run_local_chat_smoke.py
```

## Safety behavior

- One local inference call per submitted question
- SDK retries disabled
- Bounded question, context, history, output, and timeout
- No raw CSV rows in model context
- No API keys in model context
- Citations required and resolved deterministically
- Invalid structured output or citations fail closed
- No automatic agent reruns, background polling, recursion, or batch fan-out
- Chat history resets when a new analysis runs

Automated tests use a fake local client and never invoke Docker Model Runner or spend API credits.
