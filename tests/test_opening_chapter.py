import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ai_jianji import (
    LocalJianyingBackend,
    TimelineValidator,
    build_chapter_title_timeline,
    build_opening_hook_timeline,
    execute_jianying_plan,
    to_jianying_plan,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


def load_run_module(name: str):
    path = REPO_ROOT / "skills" / name / "scripts" / "run.py"
    spec = importlib.util.spec_from_file_location(f"{name}_run", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_sample_video(path: Path, duration: float = 8.0) -> bool:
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
            f"color=c=0x334155:s=360x640:d={duration}:r=30",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


class OpeningHookTests(unittest.TestCase):
    def test_overlay_keeps_source_track_untouched(self) -> None:
        timeline = build_opening_hook_timeline(
            "source.mp4",
            10.0,
            hook="三秒学会剪辑",
            subhook="新手也能上手",
            tag="干货",
            hook_duration=3.0,
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "开场遮罩", "开场钩子", "开场副标题", "开场标签"],
        )
        base = timeline.tracks[0].clips[0]
        self.assertEqual(base.src, "source.mp4")
        self.assertEqual((base.start, base.duration), (0.0, 10.0))
        self.assertEqual(base.volume, 1.0)
        self.assertEqual(base.speed, 1.0)
        self.assertIsNone(base.crop)
        self.assertEqual(base.keyframes, ())

        scrim = timeline.tracks[1].clips[0]
        self.assertEqual(scrim.src, "solid:#000000")
        self.assertAlmostEqual(scrim.transform.alpha, 0.42)
        self.assertEqual((scrim.start, scrim.duration), (0.0, 3.0))
        hook_cue = timeline.tracks[2].clips[0]
        self.assertEqual(hook_cue.text, "三秒学会剪辑")
        self.assertEqual((hook_cue.start, hook_cue.end), (0.0, 3.0))
        self.assertEqual(hook_cue.style.size, 18.0)
        self.assertTrue(hook_cue.style.bold)
        self.assertEqual(timeline.metadata["source_preserved"], True)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_cli_dry_run(self) -> None:
        run_module = load_run_module("opening-hook")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"x")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--hook",
                        "三秒学会剪辑",
                        "--subhook",
                        "新手也能上手",
                        "--project-name",
                        "开场钩子测试",
                        "--duration",
                        "10",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertTrue(payload["source_preserved"])
            self.assertEqual(payload["hook_duration_seconds"], 3.0)
            self.assertEqual(
                payload["tracks"],
                ["原视频", "开场遮罩", "开场钩子", "开场副标题"],
            )

    def test_real_draft_structure(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, 8.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_opening_hook_timeline(
                str(source),
                8.0,
                hook="三秒学会剪辑",
                subhook="新手也能上手",
                tag="干货",
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="开场钩子测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "开场遮罩", "开场钩子", "开场副标题", "开场标签"],
            )
            self.assertEqual(len(content["materials"]["videos"]), 2)
            self.assertEqual(len(content["materials"]["texts"]), 3)
            self.assertEqual(content["duration"], 8_000_000)
            self.assertIn("三秒学会剪辑", json.dumps(content, ensure_ascii=False))


class ChapterTitleTests(unittest.TestCase):
    def chapters(self):
        return [
            {"start": 0.0, "end": 4.0, "title": "开场", "subtitle": "先抛问题"},
            {"start": 4.0, "end": 10.0, "title": "方法"},
        ]

    def test_builds_bar_and_switching_titles(self) -> None:
        timeline = build_chapter_title_timeline(
            "source.mp4",
            10.0,
            self.chapters(),
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "栏目条", "章节标题", "章节副标题"],
        )
        bar = timeline.tracks[1].clips[0]
        self.assertEqual(bar.src, "solid:#000000")
        self.assertAlmostEqual(bar.transform.y, 0.62)
        self.assertAlmostEqual(bar.transform.scale_y, 0.16)
        self.assertAlmostEqual(bar.transform.alpha, 0.62)
        titles = timeline.tracks[2].clips
        self.assertEqual([(clip.text, clip.start, clip.end) for clip in titles], [
            ("开场", 0.0, 4.0),
            ("方法", 4.0, 10.0),
        ])
        subtitles = timeline.tracks[3].clips
        self.assertEqual(len(subtitles), 1)
        self.assertEqual(subtitles[0].text, "先抛问题")
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_rejects_overlapping_chapters(self) -> None:
        with self.assertRaises(ValueError):
            build_chapter_title_timeline(
                "source.mp4",
                10.0,
                [
                    {"start": 0.0, "end": 5.0, "title": "A"},
                    {"start": 4.0, "end": 8.0, "title": "B"},
                ],
            )

    def test_cli_chapter_argument_and_dry_run(self) -> None:
        run_module = load_run_module("chapter-title")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"x")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--chapter",
                        "00:00-00:04|开场|先抛问题",
                        "--chapter",
                        "00:04-00:10|方法",
                        "--project-name",
                        "章节标题测试",
                        "--duration",
                        "10",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["chapter_count"], 2)
            self.assertTrue(payload["has_bar"])
            self.assertTrue(payload["validation"]["ok"])
            self.assertEqual(payload["tracks"], ["原视频", "栏目条", "章节标题", "章节副标题"])

    def test_real_draft_structure(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, 8.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_chapter_title_timeline(
                str(source),
                8.0,
                [
                    {"start": 0.0, "end": 3.0, "title": "开场", "subtitle": "先抛问题"},
                    {"start": 3.0, "end": 8.0, "title": "方法"},
                ],
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="章节标题测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "栏目条", "章节标题", "章节副标题"],
            )
            title_track = content["tracks"][2]
            self.assertEqual(len(title_track["segments"]), 2)
            self.assertEqual(len(content["materials"]["texts"]), 3)
            self.assertEqual(len(content["materials"]["videos"]), 2)


if __name__ == "__main__":
    unittest.main()
