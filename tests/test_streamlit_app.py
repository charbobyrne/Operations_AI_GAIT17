from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "ui" / "streamlit_app.py"


def find_button(app: AppTest, label: str):
    return next(button for button in app.button if button.label == label)


def test_guided_offline_flow() -> None:
    app = AppTest.from_file(APP_PATH, default_timeout=10).run()

    assert [(button.label, button.disabled) for button in app.button] == [
        ("Overview", True),
        ("Simulations", True),
        ("Reports", True),
        ("Analysis workspace", False),
    ]

    find_button(app, "Analysis workspace").click().run()
    assert find_button(app, "Start workspace").disabled is False

    find_button(app, "Start workspace").click().run()
    assert app.radio[0].value == "Included call-center sample"
    assert app.selectbox[0].value == "handle_seconds"
    assert app.selectbox[2].value == "Offline"

    find_button(app, "Run analysis").click().run()

    assert not app.exception
    assert [metric.value for metric in app.metric[-5:]] == ["800", "695", "105", "196.00", "217.39"]
    assert [tab.label for tab in app.tabs] == [
        "Executive view",
        "Distribution fit",
        "Data quality",
        "Agent review",
        "Ask report",
        "Technical details",
    ]
