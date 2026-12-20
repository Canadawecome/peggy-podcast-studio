import csv
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from openpyxl import load_workbook

import batch
import download
import peggy_doc
import source_registry as registry

EP = "a" * 22
SHOW = "B" * 22
URL = "https://open.spotify.com/episode/" + EP


def good_plan():
    return dict(peggy_version=2, cold_open="move", opening_seconds=4, seconds=64,
                opening_profile=dict(required=True, sections=1, source_frames=[900, 1020]),
                spans=[[900, 1020], [0, 900], [1020, 1920]], caption_style="peggy-original",
                score=dict(total=91), caption_max_words=6, portrait=dict(style="Peggy", phrases=42))


class Batch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "queue.csv"

    def jobs(self, lines):
        self.path.write_text("channel,source,min_score,topic\n" + lines, encoding="utf-8-sig")
        return batch.read_jobs(self.path)

    def test_template_custom_channels(self):
        template = batch.ROOT / "examples" / "channels.csv"
        with template.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        lines = "".join(f"{row['channel']},spotify:episode:{i:022},{row['min_score']},\n"
                        for i, row in enumerate(rows, 1))
        jobs = self.jobs(lines)
        self.assertEqual([j.channel for j in jobs], ["Podcast A", "Podcast B"])
        self.assertEqual({j.min_score for j in jobs}, {70})

    def test_no_channel_required(self):
        self.path.write_text("source\n" + URL + "\n", encoding="utf8")
        job, = batch.read_jobs(self.path)
        self.assertEqual((job.channel, job.min_score), ("Video-01", 70))

    def test_labels(self):
        job, = self.jobs(f"Chuyện đêm,{URL},,\n")
        self.assertEqual(job.channel,"Chuyện đêm")
        for name in ("..", "CON", "aux.csv", "track.", "a/b", "NUL", "a:b"):
            with self.assertRaises(ValueError):
                self.jobs(f"{name},{URL},,\n")

    def test_duplicate_episode(self):
        with self.assertRaisesRegex(ValueError, "trùng tập"):
            self.jobs(f"K25,{URL}?si=1,1,\nK56,spotify:episode:{EP},3,\n")

    def test_duplicate_code(self):
        with self.assertRaisesRegex(ValueError, "trùng mã"):
            self.jobs(f"k45,{URL},1,\nK45,spotify:episode:{SHOW},1,\n")

    def test_refuse_unsafe_channel_or_invalid_score(self):
        for channel, n in [("../K10", 1), ("K25", -1), ("K45", 101)]:
            with self.assertRaises(ValueError):
                self.jobs(f"{channel},{URL},{n},\n")

    def test_local_mp4(self):
        (self.root / "episode.mp4").touch()
        with self.assertRaisesRegex(ValueError, "SRT"):
            self.jobs("K56,episode.mp4,,\n")
        (self.root / "episode.en.srt").touch()
        job, = self.jobs("K56,episode.mp4,,\nK17,,9,\n")
        self.assertEqual(job.min_score, 70)
        self.assertEqual(Path(job.source), self.root / "episode.mp4")

    def test_registry_tab_and_ids(self):
        shared = "https://docs.google.com/spreadsheets/d/demoID/edit?gid=0#gid=81"
        content = f"spotify:show:{SHOW}\n{URL}?si=123\n"
        response = Mock(headers={"Content-Type": "text/csv"}, content=content.encode())
        with patch.object(registry.requests, "get", return_value=response) as get:
            used = registry.load(shared)
        self.assertEqual(get.call_args.args[0],
                         "https://docs.google.com/spreadsheets/d/demoID/export?format=csv&gid=81")
        self.assertTrue(used.contains(show="spotify:show:" + SHOW))
        self.assertTrue(used.contains(episode=EP))
        self.assertFalse(used.contains(episode=SHOW))

    def test_registry_fails_closed(self):
        with self.assertRaises(ValueError):
            registry.load("https://example.org/spreadsheets/d/demoID")
        with patch.object(registry.requests, "get", return_value=Mock(headers={"Content-Type": "text/html"})):
            with self.assertRaisesRegex(ValueError, "đăng nhập"):
                registry.load("https://docs.google.com/spreadsheets/d/demoID/edit")
        self.jobs(f"K54,{URL},1,\n")
        existing = self.root / "existing.csv"
        existing.write_text(URL, encoding="utf8")
        with self.assertRaisesRegex(ValueError, "đã có"):
            batch.read_jobs(self.path, existing)

    def test_filter_show_before_manifest(self):
        state = {"entity": {"relatedEntityUri": "spotify:show:" + SHOW}}
        page = '<script id="__NEXT_DATA__">' + json.dumps(
            {"props": {"pageProps": {"state": {"data": state}}}}) + "</script>"
        with patch.object(download, "fetch", return_value=page.encode()) as fetch:
            with self.assertRaisesRegex(ValueError, "đã có trong kho"):
                download.episode_info(URL, registry=registry.Registry(frozenset([SHOW])))
            self.assertEqual(fetch.call_count, 1)

    def test_reject_repeat_or_wrong_style(self):
        batch.validate_plan(good_plan())
        for changes in [dict(cold_open="keep"), dict(opening_seconds=11), dict(seconds=60),
                        dict(caption_style="peggy-compact"), dict(spans=[[900, 1020], [0, 920]])]:
            with self.assertRaises(ValueError):
                batch.validate_plan({**good_plan(), **changes})

    def test_resume_and_progress(self):
        self.jobs(f"K56,{URL},1,\n")
        out = self.root / "result"
        def render(cmd, **kwargs):
            self.assertIn("--check-speakers", cmd)
            self.assertNotIn("--count", cmd)
            self.assertIn("--min-score", cmd)
            self.assertEqual(cmd[cmd.index("--captions")+1], "peggy")
            stage = Path(cmd[cmd.index("--output")+1]) / "run"
            stage.mkdir()
            (stage / "90-100").mkdir()
            (stage / "90-100/91 - A & B.mp4").write_bytes(b"mock media")
            item = dict(channel="K56", video_title="A < B", headline="=example", source_id="test",
                        studio=good_plan(), status="exported", output="90-100/91 - A & B.mp4")
            (stage / "segments.json").write_text(json.dumps([item]), encoding="utf8")
            return Mock(returncode=0)
        with patch.object(sys, "argv", ["batch.py", str(self.path), "--output", str(out)]):
            with patch.object(batch.subprocess, "run", side_effect=render) as call:
                self.assertEqual(batch.main(), 0)
                self.assertEqual(batch.main(), 0)
                self.assertEqual(call.call_count, 1)
        self.assertEqual(len(list((out / "K56").rglob("*.mp4"))), 1)
        self.assertIn("A &lt; B", (out / "progress.html").read_text("utf8"))
        book = load_workbook(out / "progress.xlsx")
        self.assertEqual(book["Clip"]["C2"].data_type, "s")
        self.assertEqual(book["Clip"]["H2"].hyperlink.target, "K56/90-100/91 - A & B.mp4")
        book.close()

    def test_no_overwrite(self):
        first, second = self.root / "1.mp4", self.root / "2.mp4"
        first.write_bytes(b"hello")
        second.write_bytes(b"world")
        with self.assertRaises(FileExistsError):
            batch.expose(first, second)
        self.assertEqual(second.read_bytes(), b"world")

    def test_gui_check_before_render(self):
        self.jobs(f"K25,{URL},9,\n")
        argv, target = peggy_doc.command(peggy_doc.BATCH, str(self.path), str(self.root),
                                        "2", "", "", "Peggy", True, True)
        self.assertIn("--check", argv)
        self.assertIn("batch.py", argv)
        self.assertIsNone(target)

    def test_profiles_without_download(self):
        content = dict(profiles=[
            dict(video_codec="avc1", video_width=1920, video_height=1080, video_bitrate=20),
            dict(video_codec="avc1", video_width=3840, video_height=2160, video_bitrate=10),
            dict(video_codec="vp09", video_width=7680, video_height=4320, video_bitrate=100),
            dict(audio_codec="mp4a", audio_bitrate=192000)])
        with patch.object(download, "episode_info", return_value=(EP, "Test", {}, content)), \
                patch.object(sys, "argv", ["download.py", URL, "--list-quality"]), \
                patch.object(sys, "stdout", new_callable=StringIO) as stdout, \
                patch.object(download, "download") as save:
            download.main()
            self.assertIn("* 3840x2160 avc1", stdout.getvalue())
            save.assert_not_called()
