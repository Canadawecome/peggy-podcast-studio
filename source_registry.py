"""Read Spotify IDs from a local CSV or a viewable Google Sheets tab, without credentials."""
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import requests

LINK = re.compile(
    r"(?:https://open\.spotify\.com/(?:intl-[\w-]+/|embed/)?|spotify:)"
    r"(show|episode)[/:]([a-zA-Z0-9]{22})(?![a-zA-Z0-9])"
)


@dataclass(frozen=True)
class Registry:
    shows: frozenset = frozenset()
    episodes: frozenset = frozenset()

    def contains(self, show="", episode=""):
        return show.removeprefix("spotify:show:") in self.shows or episode in self.episodes


def export_url(source):
    url = urlsplit(source)
    match = re.fullmatch(r"/spreadsheets/d/([A-Za-z0-9_-]+)(?:/(?:edit|view|export))?/?", url.path)
    if url.scheme != "https" or url.netloc != "docs.google.com" or not match:
        raise ValueError("Cần đường dẫn Google Sheets hoặc tệp CSV trên máy.")
    args = {**parse_qs(url.query), **parse_qs(url.fragment)}
    gid = args.get("gid", ["0"])[0]
    if not re.fullmatch(r"[0-9]+", gid):
        raise ValueError("gid không hợp lệ.")
    return f"https://docs.google.com/spreadsheets/d/{match[1]}/export?format=csv&gid={gid}"


def load(source):
    if not source:
        return Registry()
    if "://" in str(source):
        url = export_url(str(source))
        try:
            response = requests.get(url, timeout=25)
            response.raise_for_status()
        except requests.RequestException:
            raise ValueError("Không đọc được kho chung. Kiểm tra quyền xem hoặc dùng CSV cục bộ.") from None
        if "text/html" in response.headers.get("Content-Type", "").lower():
            raise ValueError("Kho yêu cầu đăng nhập. Hãy xuất tab tổng ra CSV trên máy.")
        text = response.content.decode("utf-8-sig")
    else:
        text = Path(source).expanduser().read_text(encoding="utf-8-sig")
    pairs = LINK.findall(text)
    if not pairs:
        raise ValueError("Kho chưa có link Spotify hợp lệ. Dừng để tránh bỏ sót nguồn trùng.")
    return Registry(frozenset(code for t, code in pairs if t == "show"),
                    frozenset(code for t, code in pairs if t == "episode"))
