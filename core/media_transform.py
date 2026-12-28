"""Optional, quality-conscious FFmpeg export variants.

This module deliberately keeps the source untouched.  It provides a small,
auditable set of transforms for delivery and accessibility workflows.  The
default profile only removes container metadata and re-encodes the streams.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess


@dataclass(frozen=True)
class TransformOptions:
    codec: str = "hevc_nvenc"
    fps: str | None = None
    speed: float = 1.0
    crop: float = 0.0
    mirror: bool = False
    fade: float = 0.0
    eq: str | None = None
    unsharp: float = 0.0
    grain: float = 0.0
    audio_pitch: float = 1.0
    audio_eq: str | None = None
    ambience: Path | None = None
    ambience_db: float = -18.0
    gop: int = 60

    def validate(self) -> None:
        if self.codec not in {"hevc_nvenc", "libx265"}:
            raise ValueError("codec must be hevc_nvenc or libx265")
        if self.fps is not None:
            rate = Fraction(self.fps)
            if rate <= 0 or rate > 240:
                raise ValueError("fps must be between 0 and 240")
        if not 0.97 <= self.speed <= 1.03:
            raise ValueError("speed must be between 0.97 and 1.03")
        if not 0 <= self.crop <= 0.10:
            raise ValueError("crop must be between 0 and 0.10")
        if self.fade < 0 or self.fade > 5:
            raise ValueError("fade must be between 0 and 5 seconds")
        if not 0.95 <= self.audio_pitch <= 1.05:
            raise ValueError("audio_pitch must be between 0.95 and 1.05")
        if self.gop < 1:
            raise ValueError("gop must be positive")
        if self.ambience is not None and not self.ambience.is_file():
            raise ValueError(f"ambience file not found: {self.ambience}")


def _video_filters(o: TransformOptions, duration: float | None = None) -> list[str]:
    filters: list[str] = []
    if o.crop:
        # Crop symmetrically, then scale back to the original frame size.
        p = 1 - 2 * o.crop
        filters.extend([f"crop=iw*{p}:ih*{p}:iw*{o.crop}:ih*{o.crop}",
                        f"scale=ceil(iw/{p}/2)*2:ceil(ih/{p}/2)*2"])
    if o.mirror:
        filters.append("hflip")
    if o.eq:
        filters.append(f"eq={o.eq}")
    if o.unsharp:
        amount = max(0.01, min(2.0, o.unsharp))
        filters.append(f"unsharp=5:5:{amount}:5:5:0")
    if o.grain:
        filters.append(f"noise=alls={max(0, min(20, o.grain))}:allf=t+u")
    if o.fade:
        filters.append(f"fade=t=in:st=0:d={o.fade:g}")
        if duration is not None and duration > o.fade:
            filters.append(f"fade=t=out:st={duration-o.fade:g}:d={o.fade:g}")
    if o.speed != 1:
        filters.append(f"setpts=PTS/{o.speed:.8f}")
    if o.fps:
        filters.append(f"fps={o.fps}")
    return filters


def _audio_filters(o: TransformOptions) -> list[str]:
    filters: list[str] = []
    if o.speed != 1:
        filters.append(f"atempo={o.speed:.8f}")
    if o.audio_pitch != 1:
        filters.extend([f"asetrate=48000*{o.audio_pitch:.8f}", "aresample=48000"])
    if o.audio_eq:
        filters.append(f"equalizer={o.audio_eq}")
    return filters


def build_command(source: Path, target: Path, options: TransformOptions, duration: float | None = None) -> list[str]:
    options.validate()
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", str(source)]
    if options.ambience:
        cmd += ["-stream_loop", "-1", "-i", str(options.ambience)]
    vf = _video_filters(options, duration)
    af = _audio_filters(options)
    if options.ambience:
        cmd += ["-filter_complex", "[0:a]" + (",".join(af) + "," if af else "") + "aformat=sample_rates=48000[voice];"
                f"[1:a]volume={options.ambience_db:g}dB,aresample=48000[amb];[voice][amb]amix=inputs=2:duration=first:dropout_transition=2[aout]"]
    elif af:
        cmd += ["-af", ",".join(af)]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-map", "0:v:0", "-map", "[aout]" if options.ambience else "0:a?",
            "-map_metadata", "-1", "-map_chapters", "-1", "-sn", "-dn",
            "-c:v", options.codec, "-g", str(options.gop), "-keyint_min", str(options.gop),
            "-sc_threshold", "0"]
    if options.codec == "hevc_nvenc":
        cmd += ["-preset", "p5", "-cq", "20", "-rc", "vbr"]
    else:
        cmd += ["-preset", "medium", "-crf", "20"]
    cmd += ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(target)]
    return cmd


def export(source: Path, target: Path, options: TransformOptions) -> Path:
    source, target = Path(source).resolve(), Path(target).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if source == target:
        raise ValueError("Choose a new output path")
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg is required")
    target.parent.mkdir(parents=True, exist_ok=True)
    duration = None
    if options.fade and shutil.which("ffprobe"):
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=noprint_wrappers=1:nokey=1", str(source)],
                               check=True, capture_output=True, text=True)
        try:
            duration = float(probe.stdout.strip()) / options.speed
        except ValueError:
            duration = None
    subprocess.run(build_command(source, target, options, duration), check=True)
    return target
