"""Sample a candidate before rendering. A moving face is a heuristic, not speaker identification."""
from functools import lru_cache

import cv2
import numpy as np

from studio_models import face_path


@lru_cache(maxsize=1)
def detector():
    return cv2.FaceDetectorYN.create(str(face_path()), "", (640, 360), .67)


def screen(path, start, end):
    video = cv2.VideoCapture(str(path))
    frames = faces = motion = 0
    prev = None
    try:
        for ts in np.linspace(start + .55, end - .55, 11):
            video.set(cv2.CAP_PROP_POS_MSEC, float(ts * 1000))
            ok, frame = video.read()
            if not ok:
                continue
            frames += 1
            small = cv2.resize(frame, (216, 122))
            if prev is not None and cv2.absdiff(small, prev).mean() > 1.5:
                motion += 1
            prev = small
            boxes = detector().detect(cv2.resize(frame, (640, 360)))[1]
            if boxes is not None and any(w > 21 and h > 27 for _, _, w, h, *_ in boxes):
                faces += 1
    finally:
        video.release()
    return dict(frames=frames, faces=faces, motion=motion,
                ok=frames >= 10 and faces >= 6 and motion >= 5)
