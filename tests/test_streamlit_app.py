from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "ui" / "streamlit_app.py"


def find_button(app: AppTest, label: str):
    return next(button for button in app.button if button.label == label)


def exclusion_box(app: AppTest):
    return next(box for box in app.checkbox if box.label.startswith("I confirm the unit is"))


def confirm_exclusions(app: AppTest) -> None:
    exclusion_box(app).check().run()


def test_guided_offline_flow() -> None:
    app = AppTest.from_file(APP_PATH, default_timeout=10).run()

    assert not app.sidebar.button
    assert find_button(app, "Open workspace").disabled is False

    find_button(app, "Analysis workspace").click().run()
    assert find_button(app, "Start workspace").disabled is False

    find_button(app, "Start workspace").click().run()
    assert app.radio[0].value == "Included call-center sample"
    assert app.selectbox[0].value == "handle_seconds"
    assert app.selectbox[2].value == "Offline"

    confirm_exclusions(app)
    find_button(app, "Run analysis").click().run()

    assert not app.exception
    assert [metric.value for metric in app.metric[-5:]] == ["800", "695", "105", "196.00", "217.39"]
    assert not app.tabs
    result = app.session_state.pipeline_result.model_dump_json()
    for title in [
        "Executive view", "Distribution fit", "Simulation input", "Data quality", "Agent review",
        "Technical details",
    ]:
        find_button(app, f"Open {title}").click().run()
        assert not app.exception
        assert app.session_state.pipeline_result.model_dump_json() == result
        assert app.session_state.active_section is not None
        assert find_button(app, "Open Distribution fit").disabled is False
        find_button(app, "Close category").click().run()
    assert app.session_state.active_section is None
    assert any(toggle.label == "Keep open" for toggle in app.toggle)
    app.toggle[0].set_value(True).run()
    assert app.session_state.chat_pinned is True
    assert app.session_state.pipeline_result.model_dump_json() == result
    app.session_state.chat_transcript = [
        {"role": "user", "content": "What inputs are missing?"}
    ]
    find_button(app, "Open Executive view").click().run()
    assert len(app.session_state.chat_transcript) == 1
    confirm_exclusions(app)
    find_button(app, "Run analysis").click().run()
    assert app.session_state.active_section is None
    assert app.session_state.chat_transcript == []


def test_cost_estimate_shown_before_running() -> None:
    app = AppTest.from_file(APP_PATH, default_timeout=10).run()
    find_button(app, "Analysis workspace").click().run()
    find_button(app, "Start workspace").click().run()

    assert not app.exception
    estimate = [item.value for item in app.markdown if "Estimated API cost" in item.value]
    assert len(estimate) == 1
    assert "An OpenAI run on this data should cost about" in estimate[0]
    assert app.session_state.pipeline_result is None


def skip_box(app: AppTest):
    return next(box for box in app.checkbox if box.label.startswith("Run without the AI column review"))


def run_approval(app):
    return next(box for box in app.checkbox if box.label.startswith("I approve up to"))


def test_openai_run_requires_token_allowance_approval(monkeypatch) -> None:
    from app.core.config import get_settings

    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    get_settings.cache_clear()
    try:
        app = AppTest.from_file(APP_PATH, default_timeout=10).run()
        find_button(app, "Analysis workspace").click().run()
        find_button(app, "Start workspace").click().run()
        app.selectbox[2].select("OpenAI").run()

        assert not app.exception
        assert find_button(app, "Run analysis").disabled is True
        approval = run_approval(app)
        assert approval.value is False

        approval.check().run()
        # Approving the tokens is not enough: the exclusions need their own confirmation.
        assert find_button(app, "Run analysis").disabled is True
        confirm_exclusions(app)
        # AI 1 is the standard first step; without it, skipping must be chosen explicitly.
        assert find_button(app, "Run analysis").disabled is True
        skip_box(app).check().run()
        assert find_button(app, "Run analysis").disabled is False

        app.selectbox[1].select("minutes").run()
        assert run_approval(app).value is False
        assert find_button(app, "Run analysis").disabled is True
    finally:
        get_settings.cache_clear()


def test_column_review_needs_approval_and_applies_suggestions(monkeypatch) -> None:
    from app.core.ai_contracts import ColumnReviewV1
    from app.core.config import get_settings
    from app.core.models import AIUsageRecord
    from app.orchestration import pipeline

    calls = []

    recorded = []

    def fake_review(frame, client, note=""):
        calls.append(note)
        client.usage_records.append(
            AIUsageRecord(
                task="data_analyst", model="fake", input_tokens=900, output_tokens=200, total_tokens=1_100
            )
        )
        return (
            ColumnReviewV1(
                duration_column="wait_seconds",
                duration_unit="seconds",
                arrival_time_column="started_at",
                resource_id_column="agent_id",
            ),
            [],
        )

    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    monkeypatch.setattr(pipeline, "review_columns", fake_review)
    monkeypatch.setattr(
        pipeline,
        "record_column_review_usage",
        lambda frame, usage, settings, note="", completed=False: recorded.append((len(usage), completed)),
    )
    get_settings.cache_clear()
    try:
        app = AppTest.from_file(APP_PATH, default_timeout=10).run()
        find_button(app, "Analysis workspace").click().run()
        find_button(app, "Start workspace").click().run()
        app.selectbox[2].select("OpenAI").run()

        assert find_button(app, "Review columns with AI").disabled is True
        next(box for box in app.checkbox if "column review" in box.label).check().run()
        find_button(app, "Review columns with AI").click().run()
        assert calls == [""]
        assert recorded == [(1, True)]

        find_button(app, "Apply suggestions").click().run()

        assert not app.exception
        assert app.selectbox[0].value == "wait_seconds"
        assert app.number_input[0].value > 0
        assert app.number_input[1].value == 30
        assert app.session_state.input_sources == {"arrival_rate": "derived", "resource_count": "derived"}
        assert set(app.session_state.input_notes) == {"arrival_rate", "resource_count"}

        app.number_input[0].set_value(12.0).run()
        assert app.session_state.input_sources["arrival_rate"] == "entered"
        assert set(app.session_state.input_notes) == {"resource_count"}
    finally:
        get_settings.cache_clear()


def test_openai_run_starts_with_the_column_review_and_shares_its_call_limit(monkeypatch) -> None:
    from app.core.ai_contracts import ColumnReviewV1
    from app.core.config import get_settings
    from app.core.models import AIUsageRecord
    from app.orchestration import pipeline

    real_run_pipeline = pipeline.run_pipeline
    review_clients, run_calls = [], []

    def fake_review(frame, client, note=""):
        review_clients.append(client)
        client.call_count += 1
        client.usage_records.append(
            AIUsageRecord(task="data_analyst", model="fake", input_tokens=900, output_tokens=200, total_tokens=1_100)
        )
        return ColumnReviewV1(duration_column="handle_seconds", duration_unit="seconds"), []

    def fake_run(frame, column, unit, ai_client=None, inputs=None, exclusions_confirmed=False, column_review=None):
        run_calls.append((ai_client, column_review))
        # Offline analysis only: no model is called in this test.
        return real_run_pipeline(
            frame, column, unit, None, inputs, exclusions_confirmed, column_review
        )

    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    monkeypatch.setattr(pipeline, "review_columns", fake_review)
    monkeypatch.setattr(pipeline, "run_pipeline", fake_run)
    monkeypatch.setattr(pipeline, "record_column_review_usage", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "record_pipeline_usage", lambda *args, **kwargs: None)
    get_settings.cache_clear()
    try:
        app = AppTest.from_file(APP_PATH, default_timeout=10).run()
        find_button(app, "Analysis workspace").click().run()
        find_button(app, "Start workspace").click().run()
        app.selectbox[2].select("OpenAI").run()
        assert any("Step 1 · AI column review" in e.label for e in app.expander)

        next(box for box in app.checkbox if "column review" in box.label).check().run()
        find_button(app, "Review columns with AI").click().run()
        # After the review, the skip box is gone; the run needs the exclusions and the tokens.
        assert not any(box.label.startswith("Run without") for box in app.checkbox)
        confirm_exclusions(app)
        run_approval(app).check().run()
        find_button(app, "Run analysis").click().run()

        assert not app.exception
        assert len(run_calls) == 1
        client, review = run_calls[0]
        assert client is review_clients[0] and client.call_count == 1
        assert review.duration_column == "handle_seconds"
        summary = app.session_state.pipeline_result.final_report.data_quality.summary
        assert "AI 1 suggested the duration column 'handle_seconds' in seconds; the user reviewed and kept it." in summary
        # The page shows it too, not only the JSON download.
        assert any(summary == caption.value for caption in app.caption)
        # The review belonged to that run: the next run starts again at step 1.
        assert app.session_state.column_review is None and app.session_state.run_client is None
    finally:
        get_settings.cache_clear()


def test_quick_fill_sets_both_inputs_and_clears_them() -> None:
    app = AppTest.from_file(APP_PATH, default_timeout=10).run()
    find_button(app, "Analysis workspace").click().run()
    find_button(app, "Start workspace").click().run()
    preset = next(box for box in app.selectbox if box.label == "Quick fill")

    preset.set_value("Example: 60 per hour, 5 resources").run()

    assert not app.exception
    assert app.session_state.arrival_rate_input == 60.0
    assert app.session_state.resource_count_input == 5
    assert next(box for box in app.selectbox if box.label == "Quick fill").value.startswith("Fill")

    confirm_exclusions(app)
    find_button(app, "Run analysis").click().run()
    inputs = app.session_state.pipeline_result.evidence.operational_inputs
    assert (inputs.arrival_rate_per_hour, inputs.resource_count) == (60.0, 5)
    assert (inputs.arrival_rate_source, inputs.resource_count_source) == ("example", "example")

    app.number_input[1].set_value(4).run()
    assert app.session_state.input_sources["resource_count"] == "entered"
    assert app.session_state.input_sources["arrival_rate"] == "example"

    next(box for box in app.selectbox if box.label == "Quick fill").set_value("Clear both inputs").run()
    assert app.session_state.arrival_rate_input is None
    assert app.session_state.resource_count_input is None


def test_simulation_input_card_shows_copy_ready_expressions() -> None:
    app = AppTest.from_file(APP_PATH, default_timeout=10).run()
    find_button(app, "Analysis workspace").click().run()
    find_button(app, "Start workspace").click().run()
    confirm_exclusions(app)
    find_button(app, "Run analysis").click().run()

    find_button(app, "Open Simulation input").click().run()

    assert not app.exception
    leader = app.session_state.pipeline_result.evidence.simulation_inputs[0]
    shown = [block.value for block in app.code]
    assert leader.arena in shown
    assert any(leader.numpy in block and "default_rng" in block for block in shown)
    # The sample has no arrival rate or resources, so the card must not say it is ready.
    assert any("Not ready for simulation input" in item.value for item in app.warning)


def test_run_needs_the_exclusions_confirmed_and_records_it() -> None:
    app = AppTest.from_file(APP_PATH, default_timeout=10).run()
    find_button(app, "Analysis workspace").click().run()
    find_button(app, "Start workspace").click().run()

    assert find_button(app, "Run analysis").disabled is True
    assert any("105 of 800 rows will be excluded" in item.value for item in app.warning)
    assert exclusion_box(app).label == "I confirm the unit is seconds and the rows to exclude"

    confirm_exclusions(app)
    assert find_button(app, "Run analysis").disabled is False
    # A different unit needs a new confirmation.
    app.selectbox[1].select("minutes").run()
    assert exclusion_box(app).value is False
    assert find_button(app, "Run analysis").disabled is True

    confirm_exclusions(app)
    find_button(app, "Run analysis").click().run()
    evidence = app.session_state.pipeline_result.evidence
    assert evidence.exclusions_confirmed is True
    assert any(fact.startswith("Before the run, the user confirmed") for fact in evidence.known_facts)


def test_report_chat_dock_sets_readable_colours_for_its_widgets() -> None:
    """The dock is dark in either theme; its text, input and button must not inherit the
    light theme's colours (dark answers on the dark dock, pale typed text on a white input)."""
    css = (APP_PATH.parent / "workspace.css").read_text(encoding="utf-8")
    dock_rules = [line for line in css.splitlines() if ".st-key-chat_dock" in line]
    joined = "\n".join(dock_rules)
    for selector in ('[data-testid="stMarkdownContainer"]', '[data-testid="stChatInput"] textarea',
                     "textarea::placeholder", 'button[kind="secondary"]', '[data-testid="stAlert"]'):
        assert selector in joined, selector
    textarea_block = css.split('.st-key-chat_dock [data-testid="stChatInput"] textarea {', 1)[1]
    assert "color: #f8fafc" in textarea_block.split("}", 1)[0]
    # The dark category view's Close button gets the same treatment.
    assert '[class*="st-key-detail_"] button[kind="secondary"] {' in css
