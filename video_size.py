"""Shared output dimensions for finished videos."""
PORTRAIT_HD = (1080, 1920)
PORTRAIT_4K = (2160, 3840)


def dimensions(w, h, size):
    """Fit the long side, preserving orientation and even dimensions for YUV420."""
    if size == "source":
        return w, h
    long_edge = {"4k": 3840, "1080p": 1920}[size]
    scale = long_edge / max(w, h)
    result = tuple(2 * round(d * scale / 2) for d in (w, h))
    if min(result) < 64:
        raise ValueError("Unsupported aspect ratio")
    return result
