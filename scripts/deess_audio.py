"""Manual: soften harsh "s" sounds (sibilance) in the recorded voiceover video.

Splits the audio at 4.8 kHz, compresses only the high band when it spikes, mixes the bands back
and limits peaks. The picture is copied untouched and the source file is never overwritten.
These are the settings chosen for the final video (S peaks about 6.5 dB lower, no lisp); the
stronger first try (about 12.5 dB) sounded lispy and a gentler one (about 5 dB) left the S too
loud. Needs ``imageio-ffmpeg``. Calls no model.

    python scripts/deess_audio.py <input.mp4> [<output.mp4>]
"""

import argparse
import subprocess
from pathlib import Path

SPLIT_HZ = 4800
THRESHOLD = 0.006
RATIO = 10
ATTACK_MS = 0.3
RELEASE_MS = 60
KNEE = 2
LIMIT = 0.89


def audio_filter() -> str:
    """The ffmpeg filter graph: compress only the band above SPLIT_HZ, then limit peaks."""
    return (
        f"[0:a]acrossover=split={SPLIT_HZ}:order=8th[lo][hi];"
        f"[hi]acompressor=threshold={THRESHOLD}:ratio={RATIO}:attack={ATTACK_MS}"
        f":release={RELEASE_MS}:knee={KNEE}:makeup=1[hic];"
        f"[lo][hic]amix=inputs=2:normalize=0,alimiter=limit={LIMIT}:level=false[a]"
    )


def output_path(source: Path) -> Path:
    return source.with_name(f"{source.stem}_deessed{source.suffix}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    output = args.output or output_path(args.source)
    if output.resolve() == args.source.resolve():
        raise SystemExit("Output must differ from the source; the original is kept.")

    import imageio_ffmpeg  # optional "video" extra

    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-i", str(args.source),
            "-filter_complex", audio_filter(), "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(output),
        ],
        check=True,
    )
    print(output)


if __name__ == "__main__":
    main()
