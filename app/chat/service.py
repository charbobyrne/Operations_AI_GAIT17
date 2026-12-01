from app.chat.client import LocalChatClient
from app.chat.grounding import validate_chat_answer
from app.chat.models import ChatAnswer, ChatGroundingContext, ChatMessage
from app.core.models import PipelineResult


class ReportChatService:
    """Build bounded context and perform exactly one local-model call per question."""

    def __init__(
        self,
        client: LocalChatClient,
        *,
        max_input_characters: int,
        max_history_messages: int,
        max_question_characters: int,
    ) -> None:
        self.client = client
        self.max_input_characters = max_input_characters
        self.max_history_messages = max_history_messages
        self.max_question_characters = max_question_characters

    def ask(
        self,
        result: PipelineResult,
        question: str,
        history: list[ChatMessage],
    ) -> ChatAnswer:
        clean_question = question.strip()
        if not clean_question:
            raise ValueError("Enter a question about the completed report.")
        if len(clean_question) > self.max_question_characters:
            raise ValueError(
                f"Question exceeds the {self.max_question_characters}-character safety limit."
            )
        bounded_history = history[-self.max_history_messages :] if self.max_history_messages else []
        context = ChatGroundingContext(
            evidence=result.evidence,
            analyst=result.analyst_report,
            interpreter=result.interpreter_report,
            final_report=result.final_report,
            conversation=bounded_history,
            question=clean_question,
        )
        payload_size = len(context.model_dump_json())
        if payload_size > self.max_input_characters:
            raise ValueError(
                "Chat context exceeds the configured safety limit "
                f"({payload_size} > {self.max_input_characters} characters)."
            )
        answer = self.client.answer(context)
        validate_chat_answer(answer, context)
        return answer
