"""The demo clip plan must match the video script's time slots; no recording is made."""

import importlib.util
from itertools import pairwise
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "cut_demo_clips.py"


def load_plan():
    spec = importlib.util.spec_from_file_location("cut_demo_clips", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.PLAN


def seconds(stamp: str) -> int:
    minutes, secs = stamp.split(":")
    return int(minutes) * 60 + int(secs)


def test_each_clip_lasts_exactly_its_slot() -> None:
    for name, _scene, segments, length, slot in load_plan():
        start, end = (seconds(part) for part in slot.split("–"))
        assert end - start == length, name
        assert segments, name


def test_live_demo_clips_run_back_to_back_from_0_30_to_3_10() -> None:
    demo = [slot for name, _scene, _segments, _length, slot in load_plan() if name[:2] <= "09"]
    bounds = [tuple(seconds(part) for part in slot.split("–")) for slot in demo]
    assert bounds[0][0] == seconds("0:30")
    assert bounds[-1][1] == seconds("3:10")
    assert all(left[1] == right[0] for left, right in pairwise(bounds))
