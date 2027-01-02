import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from ai_jianji import (
    FUYING,
    LocalJianyingBackend,
    TimelineValidator,
    build_keyword_captions_timeline,
    execute_jianying_plan,
    keyword_captions_summary,
    load_keyword_captions,
    to_jianying_plan,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
RUN_SCRIPT = REPO_ROOT / "skills" / "fuying-captions" / "scripts" / "run.py"


def load_run_module():
    spec = importlib.util.spec_from_file_location("fuying_captions_run", RUN_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sample_transcript() -> dict:
    return {
        "segments": [
            {
                "start": 0.0,
                "end": 1.5,
                "text": "有一位老师，整整努力了三年。",
                "keyword": "整整努力了三年",
                "color": "blue",
            },
            {
                "start": 1.6,
                "end": 3.0,
                "text": "但是他没有放弃，最后成了辅导老师。",
                "keyword": "辅导老师",
                "color": "yellow",
            },
        ]
    }


def make_sample_video(path: Path, duration: float = 3.2) -> bool:
    if not shutil.which("ffmpeg"):
        return False
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x334155:s=360x480:d={duration}:r=30",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


class FuyingCaptionsTests(unittest.TestCase):
    def build(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "transcript.json"
            path.write_text(
                json.dumps(sample_transcript(), ensure_ascii=False),
                encoding="utf-8",
            )
            captions = load_keyword_captions(path, 4.0)
        timeline = build_keyword_captions_timeline(
            source="source.mp4",
            captions=captions,
            duration=4.0,
            theme=FUYING,
        )
        return timeline, captions

    def test_theme_uses_arial_with_yahei_fallback_and_three_colors(self) -> None:
        self.assertEqual(FUYING.font, "Arial")
        self.assertEqual(FUYING.font_fallbacks, ("微软雅黑", "经典雅黑"))
        timeline, captions = self.build()
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "正文", "强调词"],
        )
        body_track, emphasis_track = timeline.tracks[1], timeline.tracks[2]
        self.assertEqual(len(body_track.clips), len(emphasis_track.clips))
        for clip in body_track.clips:
            self.assertEqual(clip.style.font, "Arial")
            self.assertEqual(clip.style.font_fallbacks, ("微软雅黑", "经典雅黑"))
            self.assertEqual(clip.style.size, 12.0)
            self.assertEqual(clip.style.color.value, "#FFFFFF")
            self.assertEqual(clip.style.stroke.color.value, "#000000")
            self.assertEqual(clip.style.transform_y, -0.82)
        expected = {"blue": "#4DA3FF", "yellow": "#FFD400", "red": "#FF5A4A"}
        for clip, caption in zip(emphasis_track.clips, captions):
            self.assertEqual(clip.style.font, "Arial")
            self.assertEqual(clip.style.size, 14.0)
            self.assertEqual(clip.style.transform_y, -0.58)
            self.assertEqual(clip.style.color.value, expected[caption.color_role])
            self.assertIsNone(clip.style.animation)
        self.assertLessEqual(len(keyword_captions_summary(captions)["colors_used"]), 3)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_cli_dry_run_outputs_font_fallback_plan(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"not-a-real-video")
            transcript = root / "transcript.json"
            transcript.write_text(
                json.dumps(sample_transcript(), ensure_ascii=False),
                encoding="utf-8",
            )
            report_path = root / "report.json"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--transcript",
                        str(transcript),
                        "--project-name",
                        "扶鹰字幕测试",
                        "--duration",
                        "4",
                        "--report",
                        str(report_path),
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["theme"], "fuying")
            self.assertEqual(payload["font"], "Arial")
            self.assertEqual(payload["font_fallbacks"], ["微软雅黑", "经典雅黑"])
            self.assertEqual(payload["tracks"], ["原视频", "正文", "强调词"])
            self.assertTrue(payload["validation"]["ok"])
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["theme"]["name"], "fuying")
            self.assertEqual(report["theme"]["font"], "Arial")

    def test_cli_rejects_missing_transcript(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"x")
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as context:
                    run_module.main(
                        [
                            "--source",
                            str(source),
                            "--project-name",
                            "扶鹰字幕测试",
                            "--duration",
                            "4",
                            "--dry-run",
                        ]
                    )
            self.assertEqual(context.exception.code, 2)

    def test_real_draft_records_font_fallback(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source):
                self.skipTest("ffmpeg 生成测试视频失败")
            transcript = root / "transcript.json"
            transcript.write_text(
                json.dumps(sample_transcript(), ensure_ascii=False),
                encoding="utf-8",
            )
            captions = load_keyword_captions(transcript, 4.0)
            timeline = build_keyword_captions_timeline(
                source=str(source),
                captions=captions,
                duration=4.0,
                theme=FUYING,
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(
                drafts_root,
                process_checker=lambda: False,
            )
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="扶鹰字幕测试草稿"),
                backend,
            )["saved"]

            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "正文", "强调词"],
            )
            self.assertEqual(len(content["materials"]["texts"]), 4)
            text_operations = [
                op for op in saved["operations"] if op["kind"] == "add_text"
            ]
            self.assertEqual(len(text_operations), 4)
            for operation in text_operations:
                self.assertEqual(operation["font"], "Arial")
                self.assertIn(operation["font_resolved"], FUYING.font_fallbacks)
                self.assertTrue(operation["font_fallback_used"])


if __name__ == "__main__":
    unittest.main()
