"""Manually run one bounded local-model question against the sample report."""

from pathlib import Path

from app.chat.client import DockerModelRunnerClient
from app.chat.service import ReportChatService
from app.core.config import get_settings
from app.data.csv_loader import load_csv
from app.orchestration.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    settings = get_settings()
    if not settings.local_ai_enabled:
        raise SystemExit("Set LOCAL_AI_ENABLED=true in .env before running this smoke test.")

    data = load_csv((ROOT / "sample_data" / "call_center_calls.csv").read_bytes())
    result = run_pipeline(data, "handle_seconds", "seconds")
    client = DockerModelRunnerClient(
        base_url=settings.local_ai_base_url,
        model=settings.local_ai_model,
        timeout_seconds=settings.local_ai_timeout_seconds,
        max_output_tokens=settings.local_ai_max_output_tokens,
    )
    service = ReportChatService(
        client,
        max_input_characters=settings.local_ai_max_input_characters,
        max_history_messages=settings.local_ai_max_history_messages,
        max_question_characters=settings.local_ai_max_question_characters,
    )
    answer = service.ask(result, "What information is missing before capacity can be assessed?", [])
    print(answer.answer)
    for citation in answer.citations:
        print(f"- {citation.source}.{citation.field_path}: {citation.explanation}")


if __name__ == "__main__":
    main()
