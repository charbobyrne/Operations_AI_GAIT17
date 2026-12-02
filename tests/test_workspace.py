from ui.workspace import conversation_topic


def test_conversation_topic_uses_latest_question_without_model_call() -> None:
    assert conversation_topic([]) == "Ask about your report"
    transcript = [
        {"role": "user", "content": "First question"},
        {"role": "assistant", "content": "First answer"},
        {"role": "user", "content": "  What inputs\nare missing? "},
        {"role": "assistant", "content": "An answer"},
    ]
    assert conversation_topic(transcript) == "What inputs are missing?"
    transcript.append({"role": "user", "content": "A long question " * 30})
    assert len(conversation_topic(transcript)) <= 72
