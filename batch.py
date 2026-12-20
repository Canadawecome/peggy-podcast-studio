"""Render a CSV queue with Peggy V2, verify the results and resume incomplete channels."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
import filecmp
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import quote

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

import ranking
from core.catalog import project_channel
from download import episode_info
from source_registry import LINK, load

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Job:
    channel: str
    source: str
    min_score: int
    topic: str


def read_jobs(path, registry=None, minimum=ranking.DEFAULT_MIN):
    jobs, channels, seen = [], set(), set()
    used = load(registry)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        header = stream.readline()
        stream.seek(0)
        rows = csv.DictReader(stream, delimiter=";" if header.count(";") > header.count(",") else ",")
        if "source" not in (rows.fieldnames or []):
            raise ValueError("Cần cột source. Xem examples/channels.csv.")
        if "count" in rows.fieldnames:
            print("CSV cũ · bỏ qua cột count. Chọn theo min_score.", flush=True)
        for i, row in enumerate(rows, 2):
            if None in row or row.get("source") is None:
                raise ValueError(f"Dòng {i} sai số cột.")
            source = row["source"].strip()
            if not source:
                continue
            channel = project_channel((row.get("channel") or "").strip() or f"Video-{len(jobs)+1:02}")
            floor = ranking.threshold((row.get("min_score") or "").strip() or minimum)
            if channel.casefold() in channels:
                raise ValueError(f"Dòng {i} trùng mã kênh.")
            if "://" in source or source.startswith("spotify:"):
                match = LINK.match(source)
                if (not match or match[1] != "episode" or
                        not re.fullmatch(r"(?:/video)?/?(?:[?#].*)?", source[match.end():])):
                    raise ValueError(f"Dòng {i} cần link tập Spotify cụ thể.")
                code = match[2]
                source = "https://open.spotify.com/episode/" + code
                key = ("spotify", code)
                if used.contains(episode=code):
                    raise ValueError(f"{channel} đã có trong kho nguồn.")
                if used.shows:
                    episode_info(source, registry=used)
            else:
                video = (path.parent / Path(source).expanduser()).resolve()
                if not video.is_file() or video.suffix.lower() != ".mp4":
                    raise ValueError(f"Dòng {i} không tìm thấy MP4.")
                if not any(p.is_file() and p.name.casefold().startswith(video.stem.casefold() + ".")
                           and p.suffix.lower() == ".srt" for p in video.parent.iterdir()):
                    raise ValueError(f"Dòng {i} thiếu SRT cùng tên.")
                source = str(video)
                key = ("local", video.stat().st_dev, video.stat().st_ino)
            if key in seen:
                raise ValueError(f"Dòng {i} trùng tập với kênh khác.")
            seen.add(key)
            channels.add(channel.casefold())
            jobs.append(Job(channel, source, floor, (row.get("topic") or "").strip()))
    if not jobs:
        raise ValueError("Hãy điền ít nhất một nguồn vào cột source.")
    return jobs


def validate_plan(plan):
    opening = plan["opening_profile"]
    a, b = opening["source_frames"]
    n = opening["sections"]
    spans = plan["spans"]
    if not (plan["peggy_version"] == 2 and plan["cold_open"] == "move"
            and opening["required"] and 2 <= plan["opening_seconds"] <= 10
            and 0 < n < len(spans) and all(a <= i < j <= b for i, j in spans[:n])
            and all(j <= a or i >= b for i, j in spans[n:])
            and plan["caption_style"] == "peggy-original" and 1 <= plan["caption_max_words"] <= 6
            and plan["portrait"]["style"] == "Peggy" and plan["portrait"]["phrases"] > 0
            and 61 <= plan["seconds"] <= 89):
        raise ValueError("Clip chưa đạt yêu cầu Peggy V2, kiểm tra segments.json.")


def expose(source, target):
    """Keep the render and its sidecars intact. Avoid a second physical MP4 where possible."""
    if target.exists():
        if source.samefile(target) or filecmp.cmp(source, target, shallow=False):
            return
        raise FileExistsError(f"Không ghi đè {target}")
    try:
        os.link(source, target)
    except OSError:
        with source.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)


STATUS = {"exported": "Đã xuất", "preview": "Đạt điểm", "below_score": "Dưới ngưỡng",
          "hold": "Cần duyệt", "error": "Lỗi khi dựng", "selected": "Đang chờ"}


def collect(job, stage, root, preview=False):
    manifests = sorted(stage.glob("*/segments.json"), key=lambda p: p.parent.name[-22:])
    results, names, ids = [], set(), set()
    for manifest in manifests:
        for pick in json.loads(manifest.read_text("utf8")):
            status = pick.get("status")
            if status != "exported" and manifest != manifests[-1]:
                continue
            if pick["channel"] != job.channel or pick["source_id"] in ids:
                raise ValueError("Sai mã kênh hoặc có đoạn đã xuất hai lần.")
            ids.add(pick["source_id"])
            plan = pick["studio"]
            score = plan["score"]
            points = ranking.threshold(score["total"])
            label = ranking.band(points)
            row = [job.channel, pick["video_title"], pick["headline"], plan["seconds"],
                   plan["opening_seconds"], points, " · ".join(plan.get("review", [])),
                   "", label, STATUS.get(status, ""), ranking.breakdown(score)]
            results.append(row)
            if status != "exported":
                continue
            if preview or points < job.min_score or plan.get("hold"):
                raise ValueError("Clip chưa đạt điều kiện giao.")
            validate_plan(plan)
            src = (manifest.parent / pick["output"]).resolve()
            if (src.parent != (manifest.parent / label.replace("–", "-")).resolve() or src.suffix.lower() != ".mp4"
                    or not src.is_file() or not src.stat().st_size):
                raise ValueError("Thiếu MP4 gốc trong thư mục làm việc.")
            name = src.name if src.name.startswith(f"{points} - ") else f"{points} - {src.name}"
            index = 1
            while name.casefold() in names:
                index += 1
                name = f"{src.stem} ({index}).mp4"
            names.add(name.casefold())
            target = root / job.channel / label.replace("–", "-") / name
            target.parent.mkdir(parents=True, exist_ok=True)
            expose(src, target)
            row[7] = target.relative_to(root).as_posix()
    return sorted(results, key=lambda row: -row[5])


def run_channel(job, root, args):
    stage = root / ".peggy-batch" / ("preview" if args.preview else "renders") / job.channel
    stage.mkdir(parents=True, exist_ok=True)
    config = stage / "plan.json"
    if config.exists():
        if not args.preview and json.loads(config.read_text("utf8")) != asdict(job):
            raise ValueError("Dữ liệu kênh đã đổi. Hãy chọn thư mục xuất mới.")
    else:
        if not args.preview and (root / job.channel).exists():
            raise ValueError("Thư mục kênh đã có sẵn. Hãy chọn thư mục xuất mới.")
        with config.open("x", encoding="utf8") as f:
            json.dump(asdict(job), f, ensure_ascii=False)
    finished = stage / "finished.json"
    if finished.exists() and not args.preview:
        results = collect(job, stage, root)
        if sorted(row[7] for row in results if row[7]) != json.loads(finished.read_text("utf8")):
            raise ValueError("Kết quả đã thay đổi. Kiểm tra lại danh sách MP4.")
        return results, "Hoàn tất"
    cmd = [sys.executable, "-u", str(ROOT / "shorts.py"), job.source, "--output", str(stage),
           "--channel", job.channel, "--min-score", str(job.min_score), "--peggy-version", "2",
           "--captions", "peggy", "--bleep", args.bleep]
    if job.source.startswith("https://"):
        cmd += ["--source-cache", str(root / ".peggy-batch" / "sources")]
    if not args.allow_stills:
        cmd += ["--check-speakers"]
    if job.topic:
        cmd.append("--topic=" + job.topic)
    if args.preview:
        cmd += ["--preview"]
    if args.no_grade:
        cmd += ["--no-grade"]
    if args.span:
        cmd += ["--span"]
    if args.font:
        cmd += ["--font", str(args.font.resolve())]
    if args.srt_only:
        cmd += ["--srt-only"]
    print(f"{job.channel} · từ {job.min_score} điểm · {stage / 'render.log'}", flush=True)
    with (stage / "render.log").open("ab") as log:
        child = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                               env={**os.environ, "PYTHONUTF8": "1", "OPENCV_LOG_LEVEL": "ERROR"})
    if child.returncode != 0 and args.preview:
        return [], "Lỗi, xem render.log"
    results = collect(job, stage, root, args.preview)
    if child.returncode != 0:
        return results, "Lỗi, xem render.log và Kiem tra.html"
    if args.preview:
        return results, "Đã lập kế hoạch"
    if not any(stage.glob("*/segments.json")) or any(
            row[9] not in ("Đã xuất", "Dưới ngưỡng", "Cần duyệt") for row in results):
        raise ValueError("Chưa xử lý xong mọi đoạn.")
    tmp = finished.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(row[7] for row in results if row[7])), encoding="utf8")
    tmp.replace(finished)
    return results, "Hoàn tất"


def write_report(root, jobs, state):
    book = Workbook()
    summary = book.active
    summary.title = "Tiến độ"
    summary.append(["Kênh", "Điểm sàn", "Đã xuất", "90–100", "80–89", "70–79", "0–69", "Chưa chọn", "Trạng thái"])
    sheet = book.create_sheet("Clip")
    sheet.append(["Kênh", "Tiêu đề", "Headline", "Giây", "Mở đầu (s)", "Điểm", "Cần duyệt", "Video", "Nhóm điểm", "Trạng thái", "Chi tiết điểm"])
    page = ['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Peggy V2</title>',
            '<style>body{font:16px system-ui;max-width:950px;margin:3em auto;padding:0 1em}'
            'h2,a{color:#00645d}li{margin:.7em 0}small{color:#865412}</style><h1>Peggy V2</h1>']
    all_rows = []
    for job in jobs:
        rows, status = state.get(job.channel, ([], "Đang chờ"))
        all_rows.extend(rows)
        eligible = [r for r in rows if r[9] in ("Đã xuất", "Đạt điểm")]
        groups = {key: [r for r in eligible if r[8] == key] for key in ranking.BANDS}
        excluded = [r for r in rows if r[9] not in ("Đã xuất", "Đạt điểm")]
        summary.append([job.channel, job.min_score, sum(bool(r[7]) for r in rows),
                        *(len(group) for group in groups.values()), len(excluded), status])
        page.append(f"<h2>{job.channel} · {len(eligible)} clip đạt từ {job.min_score} điểm</h2><p>{html.escape(status)}</p>")
        for label, group in [*groups.items(), ("Chưa chọn", excluded)]:
            if not group and label not in ranking.BANDS[:3]:
                continue
            expand = "" if label == "Chưa chọn" else " open"
            page.append(f"<details{expand}><summary>{label} · {len(group)} clip</summary><ol>")
            for row in group:
                title = html.escape(row[1])
                if row[7]:
                    title = f'<a href="{quote(row[7])}">{title}</a>'
                page.append(f'<li><b>{row[5]}/100</b> · {title} · {row[3]:.2f}s · Cold Open {row[4]:.2f}s'
                            f'<br>{html.escape(row[9])} · {html.escape(row[10])}'
                            f'<br><small>{html.escape(row[6])}</small></li>')
            page.append("</ol></details>")
    for row in sorted(all_rows, key=lambda r: (-r[5], r[0])):
        sheet.append([*row[:7], "Mở video" if row[7] else "", *row[8:]])
        for cell in sheet[sheet.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"
        if row[7]:
            sheet.cell(sheet.max_row, 8).hyperlink = row[7]
            sheet.cell(sheet.max_row, 8).style = "Hyperlink"
    for tab, widths in ((summary, [12, 14, 12, 12, 12, 12, 12, 16, 52]),
                        (sheet, [10, 55, 42, 12, 14, 10, 65, 16, 14, 18, 95])):
        tab.freeze_panes = "B2"
        tab.auto_filter.ref = tab.dimensions
        for cell, width in zip(tab[1], widths):
            tab.column_dimensions[cell.column_letter].width = width
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="005F59")
    temp = root / ".peggy-batch"
    temp.mkdir(exist_ok=True)
    (temp / "progress.html").write_text("\n".join(page) + "</html>", encoding="utf8")
    (temp / "progress.html").replace(root / "progress.html")
    book.save(temp / "progress.xlsx")
    (temp / "progress.xlsx").replace(root / "progress.xlsx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, default=Path("batch-output"))
    parser.add_argument("--registry", help="CSV or viewable Google Sheets tab to exclude")
    parser.add_argument("--min-score", type=ranking.threshold, default=ranking.DEFAULT_MIN,
                        help="Default minimum when CSV min_score is blank (70)")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--bleep", choices=["beep", "mute", "off"], default="beep")
    parser.add_argument("--font", type=Path)
    style = parser.add_mutually_exclusive_group()
    style.add_argument("--span", action="store_true")
    style.add_argument("--no-grade", action="store_true")
    parser.add_argument("--allow-stills", action="store_true", help="Skip motion and face screening")
    parser.add_argument("--srt-only", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Validate queue without rendering")
    mode.add_argument("--preview", action="store_true", help="Prepare plans only, may download sources")
    args = parser.parse_args()
    jobs = read_jobs(args.csv.resolve(), args.registry, args.min_score)
    print(f"{len(jobs)} kênh · điểm sàn {sorted({job.min_score for job in jobs})} · không giới hạn số clip", flush=True)
    if args.check:
        return 0
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if not (root / ".peggy-batch").exists() and any(root.iterdir()):
        raise ValueError("Chọn thư mục trống cho lô mới.")
    reports = root / ".peggy-batch" / "preview" if args.preview else root
    reports.mkdir(parents=True, exist_ok=True)
    state = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        tasks = {pool.submit(run_channel, job, root, args): job for job in jobs}
        for task in as_completed(tasks):
            job = tasks[task]
            try:
                rows, status = task.result()
            except (ValueError, OSError, KeyError, TypeError) as exc:
                rows, status = [], f"Lỗi {exc}"
            state[job.channel] = rows, status
            print(job.channel, status, flush=True)
            try:
                write_report(reports, jobs, state)
            except PermissionError:
                print("Đóng Excel rồi chạy lại để cập nhật báo cáo.", file=sys.stderr)
    write_report(reports, jobs, state)
    print(reports / "progress.html")
    return int(any(status not in ("Hoàn tất", "Đã lập kế hoạch") for _, status in state.values()))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
