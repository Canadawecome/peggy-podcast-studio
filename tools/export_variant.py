"""Create an optional delivery variant without modifying the source video."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.media_transform import TransformOptions, export


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--codec", choices=("hevc_nvenc", "libx265"), default="hevc_nvenc")
    p.add_argument("--fps", help="Output rate, for example 30000/1001")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--crop", type=float, default=0.0, help="Symmetric fraction per edge, 0 to 0.10")
    p.add_argument("--mirror", action="store_true")
    p.add_argument("--fade", type=float, default=0.0)
    p.add_argument("--eq", help="FFmpeg eq parameters")
    p.add_argument("--unsharp", type=float, default=0.0)
    p.add_argument("--grain", type=float, default=0.0)
    p.add_argument("--audio-pitch", type=float, default=1.0)
    p.add_argument("--audio-eq", help="FFmpeg equalizer parameters")
    p.add_argument("--ambience", type=Path)
    p.add_argument("--ambience-db", type=float, default=-18.0)
    p.add_argument("--gop", type=int, default=60)
    a = p.parse_args()
    try:
        print(export(a.source, a.output, TransformOptions(codec=a.codec, fps=a.fps, speed=a.speed,
            crop=a.crop, mirror=a.mirror, fade=a.fade, eq=a.eq, unsharp=a.unsharp, grain=a.grain,
            audio_pitch=a.audio_pitch, audio_eq=a.audio_eq, ambience=a.ambience,
            ambience_db=a.ambience_db, gop=a.gop)))
    except (ValueError, OSError, RuntimeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
