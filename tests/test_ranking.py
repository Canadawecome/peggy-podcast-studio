import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace

from openpyxl import load_workbook
import batch
import peggy_doc
import ranking
import shorts


def candidate(score, index=0, hold=False):
    return (None, None, dict(start=90 * index, end=90 * index+65, studio=dict(
        hold=hold, score=dict(total=score, hook=20, ending=15))), None)


class RankingTests(unittest.TestCase):
    def test_every_qualifying_clip_can_pass(self):
        jobs = [candidate(82, i) for i in range(23)] + [candidate(94, i+23) for i in range(12)]
        result = ranking.order(jobs, 80)
        self.assertEqual(len(result), 35)
        self.assertTrue(all(j[2]["status"] == "selected" for j in result))
        self.assertEqual([j[2]["studio"]["score"]["total"] for j in result], [94]*12+[82]*23)

    def test_edges(self):
        scores = [0, 69, 70, 79, 80, 89, 90, 100]
        self.assertEqual([ranking.band(s) for s in scores],
                         ["0–69", "0–69", "70–79", "70–79", "80–89", "80–89", "90–100", "90–100"])
        result = ranking.order([candidate(s) for s in scores], ranking.DEFAULT_MIN)
        self.assertEqual([j[2]["status"] for j in result], ["selected"]*6+["below_score"]*2)
        self.assertEqual(ranking.order([], 80), [])
        for s in ("80.1", -1, 101, ""):
            with self.assertRaises(ValueError):
                ranking.threshold(s)

    def test_sample_after_score_and_review(self):
        result = ranking.order([candidate(84), candidate(93), candidate(99, hold=True)], 80, 1)
        self.assertEqual([j[2]["status"] for j in result], ["hold", "selected", "over_limit"])
        self.assertEqual(result[1][2]["studio"]["score"]["total"], 93)

    def test_gui_no_count(self):
        url = "https://open.spotify.com/episode/" + "X"*22
        cmd, _ = peggy_doc.command(peggy_doc.AUTO, url, ".", "90", "", "", "Peggy", True, False)
        self.assertNotIn("--sample", cmd)
        self.assertNotIn("--preview", cmd)
        self.assertNotIn("--count", cmd)
        self.assertEqual(cmd[cmd.index("--min-score")+1], "90")

    def test_legacy_and_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"queue.csv"
            path.write_text("channel,source,count,topic\nK25,spotify:episode:"+"A"*22+",9,\n", "utf8")
            self.assertEqual(batch.read_jobs(path)[0].min_score, 70)
            self.assertEqual(batch.read_jobs(path, minimum=92)[0].min_score, 92)
            path.write_text("channel,source,min_score,topic\nK25,spotify:episode:"+"A"*22+",0,\n","utf8")
            self.assertEqual(batch.read_jobs(path, minimum=92)[0].min_score, 0)

    def test_grade_uses_context_and_penalty(self):
        text = ("Why is divorce so expensive? You lose your house because of the money. "
                "I remember my family arguing about money every night. "
                "But the real problem was fear. That's why I stopped arguing about money.")
        plan = dict(opening="Why is divorce so expensive?", opening_seconds=3,
                    closing="That's why I stopped arguing about money.")
        score = ranking.grade(text, plan, shorts.editor.evaluate(text))
        self.assertEqual(score["total"], sum(score[k] for k in ranking.WEIGHTS)-score["penalty"])
        self.assertTrue(0 <= score["total"] <= 100)
        flat = ranking.grade(text, dict(plan, opening="Yeah."), shorts.editor.evaluate(text))
        self.assertGreater(score["hook"], flat["hook"])
        self.assertLess(ranking.grade(text, dict(plan, reading=dict(percent=50)),
                                     shorts.editor.evaluate(text))["total"], score["total"])

    def test_one_link_exports_scored_folders_without_approval(self):
        opts = SimpleNamespace(bleep="off", preview=False, sample=False, short=False,
                               include_review=False, ledger=Mock(), feedback=Mock())
        jobs = []
        for i, n in enumerate([69, 70, 72, 80, 90, 100]):
            _, _, p, _ = candidate(n, i)
            p.update(video_title="Example", headline="", channel="", source_id=str(i))
            p["studio"].update(frames=1950, opening_seconds=3, opening_profile={},
                               cold_open="move", seconds=65, opening="A question?", pacing=[])
            jobs.append(("episode.mp4", [], p, shorts.Timed([])))
        def encode(video, audio, words, pick, target, args):
            target.write_bytes(b"video")
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(shorts.studio,"Audio"), patch.object(shorts.studio,"reports"), \
                patch.object(shorts.speech_filter,"report"),patch.object(shorts.pacing,"report"), \
                patch.object(shorts.insights,"write_template"),patch.object(shorts.subtitles,"generate_srt"), \
                patch.object(shorts,"render_studio",side_effect=encode):
            out = Path(temp)
            shorts.studio_batch(ranking.order(jobs, ranking.DEFAULT_MIN), opts, set(), out)
            files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.mp4"))
            self.assertEqual(files, ["70-79/70 - Example.mp4", "70-79/72 - Example.mp4",
                                     "80-89/80 - Example.mp4", "90-100/100 - Example.mp4",
                                     "90-100/90 - Example.mp4"])
            self.assertEqual(opts.ledger.commit.call_count, 5)
            self.assertFalse((out/"0-69").exists())

    def test_no_qualifying_clips_is_complete_even_on_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp)/"jobs.csv"
            plan.write_text("channel,source,count,topic\nK17,spotify:episode:"+"x"*22+",9,\n","utf8")
            output = Path(tmp)/"out"

            def run(cmd, **kwargs):
                stage = Path(cmd[cmd.index("--output")+1])/"test"
                stage.mkdir()
                item = dict(channel="K17", video_title="Try", headline="Test", source_id="example",
                            studio=dict(score=dict(total=69),seconds=61,opening_seconds=3), status="below_score")
                (stage/"segments.json").write_text(json.dumps([item]),"utf8")
                return Mock(returncode=0)

            with patch.object(sys, "argv", ["batch.py", str(plan), "--output", str(output)]):
                with patch.object(batch.subprocess,"run",side_effect=run) as renderer:
                    self.assertEqual(batch.main(), 0)
                    self.assertEqual(batch.main(), 0)
                    self.assertEqual(renderer.call_count, 1)
            self.assertFalse(list(output.rglob("*.mp4")))
            book = load_workbook(output/"progress.xlsx")
            self.assertEqual(book["Tiến độ"]["C2"].value, 0)
            self.assertEqual(book["Clip"]["J2"].value, "Dưới ngưỡng")
            self.assertIsNone(book["Clip"]["H2"].hyperlink)
            book.close()
