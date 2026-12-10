"""Manual: cut the recorded demo into timed 1080p MP4 clips for the video-pitch deck.

Reads ``output/video/<scene>.webm`` and its markers from ``scripts/record_demo_video.py`` and
writes ``output/video/clips/<clip>.mp4`` plus a still ``<clip>.jpg`` (its first frame) for each, and
``demo_full.mp4`` (the main demo clips joined, for an editor). Each clip keeps only its beats and
drops the waits for the AI; it is sped up (at most 1.5x) or holds its last frame to match the
script's time slot exactly. Needs ``imageio-ffmpeg``. Calls no model.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "output" / "video"
CLIPS = VIDEO / "clips"
MAX_SPEED = 1.5

# name, scene, segments as (start marker, end marker, start offset, end offset), seconds, slot
PLAN = [
    ("01_landing", "main", [("landing_start", "open_clicked", 0, 0.6)], 10, "0:30–0:40"),
    ("02_setup", "main", [("open_clicked", "setup_end", 0, 0)], 15, "0:40–0:55"),
    ("03_column_review", "main",
     [("setup_end", "review_clicked", 0, 0.8), ("review_ready", "review_end", -0.5, 0)],
     25, "0:55–1:20"),
    ("04_apply_confirm", "main", [("review_end", "apply_end", 0, 0)], 20, "1:20–1:40"),
    ("05_run", "main",
     [("apply_end", "run_clicked", 0, 0.8), ("run_ready", "run_end", -0.3, 0)], 15, "1:40–1:55"),
    ("06_distribution", "main", [("run_end", "distribution_end", 0, 0)], 25, "1:55–2:20"),
    ("07_simulation", "main", [("distribution_end", "simulation_end", 0, 0)], 20, "2:20–2:40"),
    ("08_agents_technical", "main", [("simulation_end", "agents_end", 0, 0)], 15, "2:40–2:55"),
    ("09_report_chat", "main",
     [("agents_end", "chat_sent", 0, 0.8), ("chat_ready", "chat_end", -0.3, 0)], 15, "2:55–3:10"),
    ("10_needs_info", "needs-info",
     [("upload_start", "run_clicked", 0, 0.5), ("run_ready", "needs_end", -0.2, 0)],
     15, "3:55–4:10"),
    ("11_overview", "main", [("chat_end", "overview_end", 0, 0)], 12, "4:30–4:42"),
]
DEMO_FULL = [name for name, *_ in PLAN if name[:2] <= "09"]


def ffmpeg(*args: str) -> None:
    import imageio_ffmpeg  # optional "video" extra; imported here so the plan loads without it

    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", *args], check=True)


def cut(name: str, source: Path, spans: list[tuple[float, float]], seconds: float) -> str:
    total = sum(end - start for start, end in spans)
    speed = min(MAX_SPEED, max(1.0, total / seconds))
    parts = [
        f"[0:v]trim=start={start:.2f}:end={end:.2f},setpts=PTS-STARTPTS[s{i}]"
        for i, (start, end) in enumerate(spans)
    ]
    joined = "".join(f"[s{i}]" for i in range(len(spans)))
    graph = ";".join(parts) + (
        f";{joined}concat=n={len(spans)}:v=1:a=0[c];"
        f"[c]setpts=PTS/{speed:.4f},scale=1920:1080:flags=lanczos,fps=30,"
        f"tpad=stop_mode=clone:stop_duration={seconds}[v]"
    )
    out = CLIPS / f"{name}.mp4"
    ffmpeg("-i", str(source), "-filter_complex", graph, "-map", "[v]", "-t", str(seconds),
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", "-an", str(out))
    # The still is the clip's first frame: the deck shows it before the clip plays, so each
    # slide opens on the frame where the previous clip ended.
    ffmpeg("-i", str(out), "-frames:v", "1", "-q:v", "3",
           str(CLIPS / f"{name}.jpg"))
    note = f"{total:5.1f}s of footage at {speed:.2f}x"
    if total / speed > seconds + 0.05:
        note += f", end trimmed by {total / speed - seconds:.1f}s"
    return note


def main() -> None:
    CLIPS.mkdir(parents=True, exist_ok=True)
    timeline = []
    for name, scene, segments, seconds, slot in PLAN:
        markers = VIDEO / f"{scene}.json"
        marks = json.loads(markers.read_text())["marks"] if markers.exists() else {}
        missing = {m for start, end, *_ in segments for m in (start, end)} - marks.keys()
        if missing:
            print(f"skip {name}: no marker {', '.join(sorted(missing))}")
            continue
        spans = [(max(0.0, marks[a] + da), marks[b] + db) for a, b, da, db in segments]
        note = cut(name, VIDEO / f"{scene}.webm", spans, seconds)
        timeline.append({"clip": f"{name}.mp4", "slot": slot, "seconds": seconds})
        print(f"{name:22} {slot:10} {seconds:3}s  {note}")
    made = [name for name in DEMO_FULL if (CLIPS / f"{name}.mp4").exists()]
    if made:
        listing = CLIPS / "demo_full.txt"
        listing.write_text("".join(f"file '{name}.mp4'\n" for name in made))
        ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
               str(CLIPS / "demo_full.mp4"))
        listing.unlink()
    (CLIPS / "timeline.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False))
    print(f"Clips in {CLIPS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
