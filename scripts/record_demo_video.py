"""Manual: record the video-pitch demo of the running app as a WebM file plus beat markers.

Requires Playwright (``pip install playwright`` then ``python -m playwright install chromium``)
and the app on localhost:8501. Writes ``output/video/<scene>.webm`` and ``<scene>.json``; cut
the clips with ``scripts/cut_demo_clips.py``.

Scenes:
- ``main``: the included call-center sample, from the landing page to the report assistant.
  Without ``--live`` it runs in Offline mode and spends nothing (a rehearsal). With ``--live``
  it uses OpenAI mode: it ticks the approvals for ONE column review and ONE run, so at most
  three bounded OpenAI calls (about $0.023), and asks the local model one question. Nothing is
  retried; any failure stops the recording.
- ``needs-info``: an Offline run of ``loan_review_hours_small.csv`` that ends at "Needs more
  information". Spends nothing.
"""

import argparse
import json
import time
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "video"
QUESTION = "Why is lognormal ranked first, and how confident is that?"
LOAN_FILE = ROOT / "sample_data" / "test_scenarios" / "loan_review_hours_small.csv"
AI_WAIT_MS = 180_000

# A visible pointer: browser recordings do not show the system cursor.
CURSOR_SCRIPT = """
addEventListener('DOMContentLoaded', () => {
  const dot = document.createElement('div');
  dot.id = 'demo-cursor';
  dot.style.cssText = 'position:fixed;left:-50px;top:-50px;width:26px;height:26px;'
    + 'margin:-13px 0 0 -13px;border-radius:50%;background:rgba(255,255,255,.55);'
    + 'border:3px solid #f59e0b;box-shadow:0 0 0 2px rgba(0,0,0,.35);'
    + 'pointer-events:none;z-index:2147483647;transition:transform .12s';
  document.body.append(dot);
  addEventListener('mousemove', e => {
    dot.style.left = e.clientX + 'px'; dot.style.top = e.clientY + 'px';
  }, true);
  addEventListener('mousedown', () => dot.style.transform = 'scale(.7)', true);
  addEventListener('mouseup', () => dot.style.transform = '', true);
});
"""


class Demo:
    """Human-paced pointer, scrolling and typing, with timestamped beat markers."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.t0 = time.monotonic()
        self.marks: dict[str, float] = {}
        self.x, self.y = 960.0, 540.0

    def mark(self, name: str) -> None:
        self.marks[name] = round(time.monotonic() - self.t0, 2)
        print(f"{self.marks[name]:7.2f}s  {name}")

    def pause(self, seconds: float) -> None:
        self.page.wait_for_timeout(int(seconds * 1000))

    def glide(self, x: float, y: float, seconds: float = 0.7) -> None:
        steps = max(8, int(seconds * 30))
        for i in range(1, steps + 1):
            t = i / steps
            ease = t * t * (3 - 2 * t)
            self.page.mouse.move(self.x + (x - self.x) * ease, self.y + (y - self.y) * ease)
            self.page.wait_for_timeout(33)
        self.x, self.y = x, y

    def show(self, locator, settle: float = 1.0) -> None:
        locator.wait_for(state="visible", timeout=30_000)
        locator.evaluate("e => e.scrollIntoView({behavior: 'smooth', block: 'center'})")
        self.pause(settle)

    def point(self, locator, settle: float = 1.0) -> tuple[float, float]:
        self.show(locator, settle)
        box = locator.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.glide(x, y)
        return x, y

    def click(self, locator, settle: float = 1.0) -> None:
        x, y = self.point(locator, settle)
        self.pause(0.3)
        self.page.mouse.click(x, y)

    def idle(self) -> None:
        """Wait until Streamlit finishes its rerun, so nothing on screen is still dimmed."""
        status = self.page.locator('[data-testid="stStatusWidget"]')
        try:
            status.wait_for(state="hidden", timeout=30_000)
        except PlaywrightError:
            print("The app was still running after 30 s; holding anyway.")
        self.pause(0.5)

    def text(self, text: str, exact: bool = False):
        """Visible elements holding the text; Streamlit keeps hidden copies of many labels."""
        return self.page.get_by_text(text, exact=exact).filter(visible=True)

    def button(self, name: str):
        return self.page.get_by_role("button", name=name, exact=True).filter(visible=True).first

    def label(self, text: str):
        return self.page.locator("label").filter(has_text=text).filter(visible=True).first

    def sweep(self, chart, path: list[tuple[float, float]], step: float = 0.9,
              dwell: float = 1.6) -> None:
        """Move slowly across a chart, holding wherever its tooltip card shows the data."""
        self.show(chart, settle=0.8)
        box = chart.bounding_box()
        tip = self.page.locator("#vg-tooltip-element.visible")
        for point in path:
            if len(point) == 2:
                fx, fy = point
                self.glide(box["x"] + fx * box["width"], box["y"] + fy * box["height"], step)
            else:
                # Home in on a thin line: move down a column until its own card shows.
                fx, top, bottom, word = point
                x = box["x"] + fx * box["width"]
                self.glide(x, box["y"] + top * box["height"], step)
                y = self.y
                while y < box["y"] + bottom * box["height"]:
                    y += 1
                    self.page.mouse.move(x, y)
                    self.page.wait_for_timeout(12)
                    if tip.count() and word in (tip.first.text_content() or ""):
                        break
                self.x, self.y = x, y
            self.pause(dwell if tip.count() else 0.3)

    def choose(self, select_label: str, option: str) -> None:
        self.click(self.page.get_by_role("combobox", name=select_label).first)
        self.pause(0.6)
        self.click(self.page.get_by_role("option", name=option, exact=True).first, settle=0.2)


def run_landing_and_setup(demo: Demo, live: bool) -> None:
    page = demo.page
    page.get_by_role("button", name="Open workspace").wait_for(timeout=30_000)
    demo.pause(1.0)
    demo.mark("landing_start")
    demo.glide(700, 300, 1.2)
    demo.pause(3.5)
    demo.point(demo.button("Open workspace"))
    demo.pause(1.5)
    demo.page.mouse.click(demo.x, demo.y)
    demo.mark("open_clicked")
    demo.click(demo.button("Start workspace"))
    demo.pause(1.5)
    demo.point(demo.text("Included call-center sample").first)
    demo.pause(1.5)
    if live:
        demo.choose("Pipeline mode", "OpenAI")
        demo.pause(1.0)
        demo.point(demo.text("The whole run (AI 1, AI 2 and AI 3)", exact=False).first)
        demo.pause(5.0)
    else:
        demo.point(demo.text("Estimated API cost", exact=False).first)
        demo.pause(5.0)
    demo.mark("setup_end")


def run_column_review(demo: Demo) -> None:
    page = demo.page
    demo.click(demo.label("I approve one OpenAI call for the column review"))
    demo.pause(1.0)
    demo.click(demo.button("Review columns with AI"))
    demo.mark("review_clicked")
    # The app collapses step 1 once the review is done; reopen it to show the suggestions.
    done = page.locator("summary").filter(has_text="AI column review").filter(has_text="done")
    failed = demo.text("Column review failed", exact=False)
    done.or_(failed).first.wait_for(timeout=AI_WAIT_MS)
    if failed.count():
        raise SystemExit("The column review failed; stopping without another call.")
    demo.idle()
    demo.click(done.first, settle=0.5)
    page.get_by_role("button", name="Apply suggestions").wait_for(timeout=30_000)
    demo.pause(0.5)
    demo.mark("review_ready")
    demo.point(demo.text("Duration column:", exact=False).first)
    demo.pause(5.0)
    # The AI's questions vary by run; fall back to the column table when it asks none.
    questions = demo.text("Please confirm:", exact=False)
    table = page.locator('[data-testid="stDataFrame"]').first
    demo.point(questions.first if questions.count() else table)
    demo.pause(6.0)
    demo.mark("review_end")


def run_apply_and_confirm(demo: Demo, live: bool) -> None:
    if live:
        demo.click(demo.button("Apply suggestions"))
        demo.pause(1.5)
        demo.point(demo.text("Arrival rate (per hour, optional)").first)
        demo.pause(3.5)
    demo.point(demo.text("rows will be excluded", exact=False).first)
    demo.pause(3.0)
    demo.click(demo.label("I confirm the unit"))
    demo.pause(1.5)
    if live:
        demo.click(demo.label("I approve up to"))
        demo.pause(2.0)
    demo.mark("apply_end")


def run_analysis(demo: Demo) -> None:
    page = demo.page
    demo.click(demo.button("Run analysis"))
    demo.mark("run_clicked")
    demo.text("3 · Review the result").wait_for(timeout=AI_WAIT_MS)
    demo.idle()
    demo.mark("run_ready")
    demo.point(page.locator('[data-testid="stMetric"]').filter(has_text="Valid rows").first)
    demo.pause(6.0)
    demo.mark("run_end")


def run_results_tour(demo: Demo, live: bool) -> None:
    page = demo.page
    card = page.locator(".st-key-preview_distribution")
    demo.point(card, settle=1.5)
    demo.pause(2.5)
    demo.click(demo.button("Open Distribution fit"))
    demo.pause(1.5)
    # Hover the real data: histogram bins (range and record count), then the fitted curves.
    charts = page.locator('.st-key-detail_distribution [data-testid="stVegaLiteChart"]').filter(
        visible=True)
    density, cumulative = charts.nth(0), charts.nth(1)
    demo.sweep(density, [(0.16, 0.8), (0.24, 0.6), (0.33, 0.75),
                         (0.29, 0.15, 0.5, "Lognormal")])
    demo.sweep(cumulative, [(0.25, 0.1, 0.9, "cumulative"), (0.40, 0.1, 0.9, "cumulative")],
               dwell=1.6)
    demo.click(demo.button("Close category"), settle=0.3)
    demo.pause(0.8)
    demo.mark("distribution_end")

    demo.click(demo.button("Open Simulation input"))
    demo.pause(16.0)
    demo.click(demo.button("Close category"), settle=0.3)
    demo.pause(1.0)
    demo.mark("simulation_end")

    demo.click(demo.button("Open Agent review"))
    demo.pause(6.0)
    demo.click(demo.button("Close category"), settle=0.3)
    demo.click(demo.button("Open Technical details"))
    demo.pause(4.0)
    if live:
        demo.point(page.locator(".st-key-detail_technical").get_by_text("API usage").first)
        demo.pause(2.0)
    demo.click(demo.button("Close category"), settle=0.3)
    demo.mark("agents_end")


def run_chat(demo: Demo, live: bool) -> None:
    page = demo.page
    dock = page.locator(".st-key-chat_dock")
    demo.point(dock, settle=0.3)
    demo.pause(1.0)
    demo.click(demo.label("Keep open"), settle=0.3)
    demo.pause(1.0)
    demo.click(page.locator('[data-testid="stChatInput"] textarea').first, settle=0.3)
    page.keyboard.type(QUESTION, delay=45)
    demo.pause(0.6)
    page.keyboard.press("Enter")
    demo.mark("chat_sent")
    page.locator('[data-testid="stChatMessage"]').nth(1).wait_for(timeout=AI_WAIT_MS)
    demo.idle()
    demo.mark("chat_ready")
    demo.pause(9.0)
    demo.mark("chat_end")
    demo.click(demo.label("Keep open"), settle=0.3)
    demo.glide(700, 300, 0.8)
    demo.point(demo.text("Your report at a glance").first)
    demo.pause(0.8)
    # Open the finished report itself, not just its overview.
    demo.click(demo.button("Open Executive view"), settle=0.5)
    demo.pause(2.0)
    detail = page.locator(".st-key-detail_executive")
    demo.point(detail.get_by_text("What the evidence supports").first, settle=0.3)
    demo.pause(2.5)
    demo.point(detail.get_by_text("Recommended next actions").first, settle=0.3)
    demo.pause(1.5)
    demo.mark("overview_end")


def run_needs_info(demo: Demo) -> None:
    page = demo.page
    page.get_by_role("button", name="Open workspace").wait_for(timeout=30_000)
    demo.page.mouse.click(*demo.point(demo.button("Open workspace"), settle=0.2))
    demo.click(demo.button("Start workspace"))
    demo.pause(1.0)
    demo.mark("upload_start")
    demo.click(demo.label("Upload my own CSV"))
    page.locator('input[type="file"]').set_input_files(str(LOAN_FILE))
    demo.idle()
    demo.click(demo.label("I confirm the unit"))
    demo.pause(1.0)
    demo.click(demo.button("Run analysis"))
    demo.mark("run_clicked")
    demo.text("3 · Review the result").wait_for(timeout=60_000)
    demo.idle()
    demo.mark("run_ready")
    demo.click(demo.button("Open Executive view"))
    demo.pause(1.0)
    demo.point(demo.text("Before making an operational claim").first)
    demo.pause(5.0)
    demo.mark("needs_end")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scene", choices=["main", "needs-info"])
    parser.add_argument("--live", action="store_true",
                        help="main scene only: one bounded OpenAI run (about $0.023)")
    parser.add_argument("--url", default="http://localhost:8501")
    args = parser.parse_args()
    live = args.live and args.scene == "main"
    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / "raw"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(
            # Recorded at the page's own size; cut_demo_clips.py scales it to 1920x1080.
            viewport={"width": 1600, "height": 900},
            record_video_dir=str(raw),
            record_video_size={"width": 1600, "height": 900},
        )
        context.add_init_script(CURSOR_SCRIPT)
        page = context.new_page()
        demo = Demo(page)
        try:
            page.goto(args.url)
            if args.scene == "main":
                run_landing_and_setup(demo, live)
                if live:
                    run_column_review(demo)
                run_apply_and_confirm(demo, live)
                run_analysis(demo)
                # The calls are spent by now: a beat that fails is skipped, not the take.
                for beat in (run_results_tour, run_chat):
                    try:
                        beat(demo, live)
                    except PlaywrightError as exc:
                        print(f"Skipped the rest of {beat.__name__}: {exc}")
            else:
                run_needs_info(demo)
            demo.pause(1.0)
        finally:
            video = page.video
            context.close()
            browser.close()
            # Saved even after a failure, so footage of a paid run can still be cut.
            target = OUT / f"{args.scene}.webm"
            Path(video.path()).replace(target)
            (OUT / f"{args.scene}.json").write_text(
                json.dumps({"scene": args.scene, "live": live, "marks": demo.marks}, indent=2)
            )
            print(f"Saved {target.relative_to(ROOT)} and its markers.")


if __name__ == "__main__":
    main()
