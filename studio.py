"""Finish an SDR video locally with the Peggy film look and word-timed captions."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from peggy_camera import Camera
from peggy_look import finish_frame
from peggy_span import Span2x
from studio_models import CACHE, models
from video_size import dimensions, PORTRAIT_HD, PORTRAIT_4K
from style_subs import render, position


class PortraitLayout:
    """A scene map on a 30 Hz sampling grid, queried by source PTS, including VFR."""
    def __init__(self, video, start, duration, mode):
        self.start = start
        self.mode = mode
        self.points = {0: []}
        if mode == "auto":
            from shorts import layouts, probe
            _, _, length = probe(video)
            seconds = min(length - start, duration if duration else length)
            if seconds <= 0:
                raise ValueError("Start exceeds video duration")
            print("Analysing speaker positions...", flush=True)
            self.points = layouts(video, start, seconds)
            if not self.points:
                raise ValueError("No video frames in range")
        elif mode == "center":
            self.points = {0: [[320, 153, 70]]}
        self.keys = sorted(self.points)

    def at(self, t):
        index = bisect_right(self.keys, (t-self.start)*30+1e-6) - 1
        return self.points[self.keys[max(0, index)]]

    def frame(self, image, t):
        from portrait import compose
        size = PORTRAIT_4K if max(image.shape[:2]) > 1920 else PORTRAIT_HD
        if image.shape[1] > image.shape[0] and len(self.at(t)) == 1:
            size = (612,1088) if image.shape[0] <= 1080 else PORTRAIT_HD
        return compose(image, self.at(t), size=size)


class Studio:
    def __init__(self, *, size="4k", plan=None, no_subs=False, ai=True, provider="auto",
                 tile=512, model_dir=CACHE, max_zoom=1.09, portrait=None, span=True,
                 pip_overlay=None, pip_opacity=0.0, light_sweep=0.0,
                 brightness_amp=0.0, brightness_period=8.0, subtitle_blur=None):
        self.size = size
        self.plan = plan
        self.no_subs = no_subs
        self.ai = ai
        self.provider = provider
        self.tile = tile
        self.model_dir = model_dir
        self.max_zoom = max_zoom
        self.sr = None
        self.portrait = portrait
        self.span = span
        self.pip_overlay = Path(pip_overlay) if pip_overlay else None
        self.pip_opacity = float(pip_opacity)
        self.light_sweep = float(light_sweep)
        self.brightness_amp = float(brightness_amp)
        self.brightness_period = float(brightness_period)
        self.subtitle_blur = subtitle_blur
        self._pip = None

    def captions(self):
        if self.no_subs:
            return dict(version=1, style="peggy", clock="source seconds", cues=[])
        if self.plan is None:
            return None
        data = json.loads(Path(self.plan).read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or not isinstance(data.get("cues"), list) or not data["cues"]:
            raise ValueError("A Peggy plan must include a nonempty cues list")
        if data.get("clock", "source seconds") != "source seconds":
            raise ValueError("Use original source timestamps in seconds")
        return data

    def prepare(self, w, h, cues):
        self.output = dimensions(w, h, self.size)
        if self.portrait:
            self.output = PORTRAIT_4K if self.size == "4k" else PORTRAIT_HD
            for c in cues:
                if c.get('y')==.69 and len(self.portrait.at((c['start']+c['end'])/2))==2:
                    c['y']=.50
        self.frames = self.tracked = 0
        if not 0 <= self.pip_opacity <= .03:
            raise ValueError("PiP opacity must be between 0 and 0.03")
        if not 0 <= self.light_sweep <= .10:
            raise ValueError("Light sweep opacity must be between 0 and 0.10")
        if not 0 <= self.brightness_amp <= .10 or self.brightness_period <= 0:
            raise ValueError("Brightness amplitude must be 0..0.10 and period positive")
        if self.subtitle_blur is not None:
            if len(self.subtitle_blur) != 4 or any(not 0 <= float(x) <= 1 for x in self.subtitle_blur):
                raise ValueError("subtitle_blur must be x,y,w,h in normalized coordinates")
        if self.pip_overlay:
            self._pip = cv.imread(str(self.pip_overlay), cv.IMREAD_UNCHANGED)
            if self._pip is None:
                raise ValueError(f"PiP overlay not found or unreadable: {self.pip_overlay}")
        face = None
        # Avoid downsampling a large source just to upscale it again.
        if self.ai and self.span and max(w, h) <= 1920:
            model, face = models(self.model_dir)
            self.sr = Span2x(model, provider=self.provider, tile=self.tile)
        elif self.ai:
            from studio_models import fetch, YUNET, YUNET_SHA256
            face = fetch(self.model_dir, YUNET, YUNET_SHA256)
            print("Keeping native detail, skipping SPAN.")
        self.camera = Camera(cues, face_model=face, max_zoom=self.max_zoom)
        backend = self.sr.provider if self.sr else "native luma"
        print(f"Studio {w}x{h} -> {self.output[0]}x{self.output[1]} · {backend}", flush=True)
        return self.output

    def draw(self, frame, t):
        if self.portrait:
            frame = self.portrait.frame(frame,t)
        eyes, pulse, zoom, ax, ay = self.camera.step(frame, t)
        if self.portrait and len(self.portrait.at(t))!=1:
            zoom = 1.
        self.frames += 1
        self.tracked += int(eyes is not None)
        y = self.sr(frame) if self.sr else cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        image = finish_frame(frame, y, eyes, pulse)
        w, h = self.output
        if zoom != 1 or image.shape[:2] != (h, w):
            sx, sy = w * zoom / image.shape[1], h * zoom / image.shape[0]
            transform = np.float32([[sx, 0, (1-zoom)*w*ax + (sx-1)/2],
                                    [0, sy, (1-zoom)*h*ay + (sy-1)/2]])
            image = cv.warpAffine(image, transform, (w, h), flags=cv.INTER_CUBIC,
                                  borderMode=cv.BORDER_REPLICATE)
        if self._pip is not None and self.pip_opacity:
            overlay = self._pip
            if overlay.shape[2] == 4:
                alpha = overlay[:, :, 3].astype(np.float32) / 255 * self.pip_opacity
                overlay = overlay[:, :, :3]
            else:
                alpha = np.full(overlay.shape[:2], self.pip_opacity, np.float32)
            ow = max(16, int(w * .28))
            oh = max(16, round(overlay.shape[0] * ow / overlay.shape[1]))
            overlay = cv.resize(overlay, (ow, oh), interpolation=cv.INTER_AREA)
            alpha = cv.resize(alpha, (ow, oh), interpolation=cv.INTER_AREA)
            x, y0 = w - ow - max(12, w // 40), h - oh - max(12, h // 40)
            x, y0 = max(0, x), max(0, y0)
            roi = image[y0:y0+oh, x:x+ow].astype(np.float32)
            a = alpha[:roi.shape[0], :roi.shape[1], None]
            image[y0:y0+roi.shape[0], x:x+roi.shape[1]] = (roi * (1-a) + overlay[:roi.shape[0], :roi.shape[1]] * a).astype(np.uint8)
        if self.light_sweep:
            phase = (t % 4.0) / 4.0
            center = int((w + h) * phase - h)
            yy, xx = np.indices((h, w))
            band = np.exp(-((xx + yy - center) / max(32, w * .08)) ** 2).astype(np.float32)
            image = np.clip(image.astype(np.float32) * (1 + band[..., None] * self.light_sweep), 0, 255).astype(np.uint8)
        if self.brightness_amp:
            gain = 1 + self.brightness_amp * math.sin(2 * math.pi * t / self.brightness_period)
            image = np.clip(image.astype(np.float32) * gain, 0, 255).astype(np.uint8)
        if self.subtitle_blur:
            nx, ny, nw, nh = map(float, self.subtitle_blur)
            x0, y0 = int(w*nx), int(h*ny)
            x1, y1 = min(w, int(w*(nx+nw))), min(h, int(h*(ny+nh)))
            if x1 > x0 and y1 > y0:
                roi = image[y0:y1, x0:x1]
                image[y0:y1, x0:x1] = cv.GaussianBlur(roi, (0, 0), max(2, min(w, h)*.006))
        return image

    def report(self):
        return dict(width=self.output[0], height=self.output[1], frames=self.frames,
                    portrait=self.portrait.mode if self.portrait else None,
                    frames_with_eyes=self.tracked, provider=self.sr.provider if self.sr else None,
                    span=bool(self.sr), yunet=self.ai, max_zoom=self.max_zoom,
                    pip_overlay=str(self.pip_overlay) if self.pip_overlay else None,
                    pip_opacity=self.pip_opacity, light_sweep=self.light_sweep,
                    brightness_amp=self.brightness_amp, brightness_period=self.brightness_period,
                    subtitle_blur=self.subtitle_blur)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="New MP4 path")
    parser.add_argument("--size", choices=("4k", "1080p", "source"), default="4k")
    parser.add_argument("--portrait", action="store_true", help="Recompose into 9:16, default 2160x3840")
    parser.add_argument("--framing", choices=("auto","center","fit"),
                        help="Portrait layout. Auto follows faces, fit preserves the whole picture")
    parser.add_argument("--span", action="store_true", help="Also run SPAN for portrait clips")
    parser.add_argument("--start", type=float, default=0., help="Source seconds")
    parser.add_argument("--duration", type=float, help="Preview length in seconds")
    captions = parser.add_mutually_exclusive_group()
    captions.add_argument("--srt", type=Path, help="Default: matching SRT if present, else speech")
    captions.add_argument("--plan", type=Path, help="Reuse a previous Peggy JSON, on the source clock")
    captions.add_argument("--no-subs", action="store_true", help="Picture only, preserve audio")
    parser.add_argument("--font", type=Path, help="Local TTF or OTF font")
    parser.add_argument("--y", type=position, help="New caption position as fraction of frame height")
    parser.add_argument("--timing", choices=("auto", "speech", "srt"), default="auto")
    parser.add_argument("--speech-model", default="base")
    parser.add_argument("--language", help="Spoken language, e.g. en or vi")
    parser.add_argument("--max-zoom", type=float, default=1.09, help="1 disables camera moves")
    parser.add_argument("--no-ai", action="store_true", help="Disable SPAN and YuNet, keep grade")
    parser.add_argument("--provider", choices=("auto", "cpu", "cuda", "dml"), default="auto")
    parser.add_argument("--tile", type=int, default=512, help="Max SPAN tile edge in pixels")
    parser.add_argument("--model-dir", type=Path, default=CACHE)
    parser.add_argument("--pip-overlay", type=Path, help="Overlay image/video frame in the lower-right")
    parser.add_argument("--pip-opacity", type=float, default=0.0, help="PiP opacity, 0..0.03")
    parser.add_argument("--light-sweep", type=float, default=0.0, help="Moving light opacity, 0..0.10")
    parser.add_argument("--brightness-amp", type=float, default=0.0, help="Brightness oscillation amplitude, 0..0.10")
    parser.add_argument("--brightness-period", type=float, default=8.0, help="Brightness cycle in seconds")
    parser.add_argument("--subtitle-blur", help="Normalized x,y,w,h region to blur before captions")
    args = parser.parse_args()
    if args.portrait and args.size == "source":
        parser.error("Use 1080p or 4k for portrait mode")
    if (args.span or args.framing) and not args.portrait:
        parser.error("--framing and --span require --portrait")
    if args.no_ai and (args.span or args.framing == "auto"):
        parser.error("Auto framing and SPAN require AI")
    if args.portrait and not args.plan and not args.no_subs and args.y is None:
        args.y = .69
    if not math.isfinite(args.max_zoom) or not 1 <= args.max_zoom <= 1.5:
        parser.error("--max-zoom must be between 1 and 1.5")
    if args.tile < 64:
        parser.error("--tile must be at least 64")
    if (args.no_subs or args.plan) and (args.timing != "auto" or args.language or args.y is not None):
        parser.error("--timing, --language and --y apply to new captions only")
    srt = args.srt
    if not (srt or args.plan or args.no_subs):
        sibling = args.video.with_suffix(".srt")
        if sibling.is_file():
            srt = sibling
    blur = tuple(args.subtitle_blur.split(',')) if args.subtitle_blur else None
    studio = Studio(size=args.size, plan=args.plan, no_subs=args.no_subs, ai=not args.no_ai,
                    provider=args.provider, tile=args.tile, model_dir=args.model_dir,
                    max_zoom=args.max_zoom, pip_overlay=args.pip_overlay,
                    pip_opacity=args.pip_opacity, light_sweep=args.light_sweep,
                    brightness_amp=args.brightness_amp, brightness_period=args.brightness_period,
                    subtitle_blur=blur)
    suffix = "portrait" if args.portrait else "studio"
    output = args.output or args.video.with_suffix(f".{suffix}-{args.size}.mp4")
    try:
        if args.portrait:
            if not math.isfinite(args.start) or args.start < 0 or (args.duration is not None and
                    (not math.isfinite(args.duration) or args.duration<=0)):
                raise ValueError("Invalid start or duration")
            studio.portrait = PortraitLayout(args.video, args.start, args.duration,
                                             args.framing or ("center" if args.no_ai else "auto"))
            studio.span = args.span
        path = render(args.video, srt, style="peggy", font=args.font, y=args.y,
                      output=output, start=args.start, duration=args.duration,
                      timing=args.timing, model=args.speech_model, language=args.language,
                      studio=studio)
    except (ValueError, OSError, subprocess.CalledProcessError, RuntimeError, ImportError,
            cv.error, KeyError, TypeError) as error:
        parser.exit(1, f"Studio error: {error}\n")
    print(path)


if __name__ == "__main__":
    main()
