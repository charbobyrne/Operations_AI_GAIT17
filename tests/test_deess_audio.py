"""The de-esser keeps its chosen settings and never overwrites the source; no audio is processed."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "deess_audio.py"


def load():
    spec = importlib.util.spec_from_file_location("deess_audio", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_filter_compresses_only_the_high_band_and_limits_peaks() -> None:
    graph = load().audio_filter()
    assert "acrossover=split=4800" in graph
    assert "[hi]acompressor=threshold=0.006:ratio=10" in graph
    assert "[lo][hic]amix=inputs=2:normalize=0" in graph
    assert graph.endswith("alimiter=limit=0.89:level=false[a]")


def test_default_output_is_a_new_file_next_to_the_source() -> None:
    source = Path("recordings/video.mp4")
    assert load().output_path(source) == Path("recordings/video_deessed.mp4")
