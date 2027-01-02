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
    build_broll_insert_timeline,
    build_pip_timeline,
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


def make_sample_video(path: Path, duration: float = 4.0, size: str = "360x640", color: str = "0x334155") -> bool:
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
            f"color=c={color}:s={size}:d={duration}:r=30",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


class PictureInPictureTests(unittest.TestCase):
    def test_builds_overlay_with_position_scale_mask_and_volume(self) -> None:
        timeline = build_pip_timeline(
            "main.mp4",
            10.0,
            "overlay.mp4",
            start=1.0,
            end=4.0,
            x=0.6,
            y=-0.6,
            width=0.4,
            mask="rounded",
            corner_radius=20.0,
            volume=0.0,
        )
        self.assertEqual([track.name for track in timeline.tracks], ["原视频", "画中画"])
        base = timeline.tracks[0].clips[0]
        self.assertEqual((base.start, base.duration, base.volume), (0.0, 10.0, 1.0))
        overlay = timeline.tracks[1].clips[0]
        self.assertEqual(overlay.src, "overlay.mp4")
        self.assertEqual((overlay.start, overlay.duration), (1.0, 3.0))
        self.assertEqual(overlay.volume, 0.0)
        self.assertEqual(overlay.transform.x, 0.6)
        self.assertEqual(overlay.transform.y, -0.6)
        self.assertEqual(overlay.transform.scale_x, 0.4)
        self.assertEqual(overlay.mask.type, "矩形")
        self.assertEqual(overlay.mask.round_corner, 20.0)
        self.assertTrue(timeline.metadata["muted"])
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_circle_and_no_mask_and_keep_audio(self) -> None:
        circle = build_pip_timeline(
            "main.mp4", 10.0, "overlay.png", mask="circle", volume=0.8
        )
        self.assertEqual(circle.tracks[1].clips[0].mask.type, "圆形")
        self.assertEqual(circle.tracks[1].clips[0].volume, 0.8)
        self.assertFalse(circle.metadata["muted"])
        self.assertEqual(circle.metadata["overlay_type"], "image")
        none = build_pip_timeline("main.mp4", 10.0, "overlay.mp4", mask="none")
        self.assertIsNone(none.tracks[1].clips[0].mask)
        with self.assertRaises(ValueError):
            build_pip_timeline("main.mp4", 10.0, "overlay.mp4", mask="star")

    def test_cli_dry_run_and_real_draft_structure(self) -> None:
        run_module = load_run_module("picture-in-picture")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            main = root / "main.mp4"
            overlay = root / "overlay.mp4"
            main.write_bytes(b"x")
            overlay.write_bytes(b"y")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(main),
                        "--overlay",
                        str(overlay),
                        "--start",
                        "1",
                        "--end",
                        "3",
                        "--volume",
                        "0",
                        "--project-name",
                        "画中画测试",
                        "--duration",
                        "6",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["tracks"], ["原视频", "画中画"])
            self.assertTrue(payload["muted"])
            self.assertTrue(payload["validation"]["ok"])

        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            main = root / "main.mp4"
            overlay = root / "overlay.mp4"
            if not make_sample_video(main, 4.0) or not make_sample_video(overlay, 2.0, color="0x884422"):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_pip_timeline(
                str(main),
                4.0,
                str(overlay),
                start=0.5,
                end=2.5,
                mask="rounded",
                corner_radius=20.0,
                volume=0.0,
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="画中画测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "画中画"],
            )
            self.assertEqual(len(content["materials"]["videos"]), 2)
            masks = content["materials"]["masks"]
            self.assertEqual(len(masks), 1)
            self.assertEqual(masks[0]["name"], "矩形")
            self.assertEqual(masks[0]["config"]["roundCorner"], 0.2)
            overlay_segment = content["tracks"][1]["segments"][0]
            self.assertEqual(overlay_segment["volume"], 0.0)
            self.assertEqual(overlay_segment["target_timerange"]["start"], 500_000)
            self.assertEqual(overlay_segment["target_timerange"]["duration"], 2_000_000)
            self.assertAlmostEqual(overlay_segment["clip"]["transform"]["x"], 0.72, places=3)
            self.assertAlmostEqual(overlay_segment["clip"]["transform"]["y"], -0.72, places=3)


class BrollInsertTests(unittest.TestCase):
    def test_inserts_broll_while_keeping_main_track(self) -> None:
        timeline = build_broll_insert_timeline(
            "main.mp4",
            10.0,
            [
                {"src": "broll1.mp4", "start": 2.0, "end": 4.0},
                {"src": "broll2.png", "start": 6.0, "end": 7.5, "volume": 0.5},
            ],
        )
        self.assertEqual([track.name for track in timeline.tracks], ["原视频", "补充画面"])
        base = timeline.tracks[0].clips[0]
        self.assertEqual(
            (base.start, base.duration, base.volume, base.speed, base.crop),
            (0.0, 10.0, 1.0, 1.0, None),
        )
        brolls = timeline.tracks[1].clips
        self.assertEqual(
            [(clip.src, clip.start, clip.duration, clip.volume) for clip in brolls],
            [("broll1.mp4", 2.0, 2.0, 0.0), ("broll2.png", 6.0, 1.5, 0.5)],
        )
        self.assertEqual(timeline.metadata["main_track_preserved"], True)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_rejects_overlapping_broll_windows(self) -> None:
        with self.assertRaises(ValueError):
            build_broll_insert_timeline(
                "main.mp4",
                10.0,
                [
                    {"src": "a.mp4", "start": 1.0, "end": 4.0},
                    {"src": "b.mp4", "start": 3.0, "end": 5.0},
                ],
            )
        with self.assertRaises(ValueError):
            build_broll_insert_timeline(
                "main.mp4",
                10.0,
                [{"src": "a.mp4", "start": 8.0, "end": 12.0}],
            )

    def test_cli_dry_run_and_real_draft_structure(self) -> None:
        run_module = load_run_module("broll-insert")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            main = root / "main.mp4"
            broll = root / "broll.mp4"
            main.write_bytes(b"x")
            broll.write_bytes(b"y")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(main),
                        "--broll",
                        f"2-4|{broll}",
                        "--project-name",
                        "补充画面测试",
                        "--duration",
                        "10",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["tracks"], ["原视频", "补充画面"])
            self.assertEqual(payload["broll_count"], 1)
            self.assertEqual(payload["broll_windows"], [{"start": 2.0, "end": 4.0}])
            self.assertTrue(payload["main_track_preserved"])
            self.assertTrue(payload["validation"]["ok"])

        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            main = root / "main.mp4"
            broll = root / "broll.mp4"
            if not make_sample_video(main, 4.0) or not make_sample_video(broll, 2.0, color="0x226688"):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_broll_insert_timeline(
                str(main),
                4.0,
                [{"src": str(broll), "start": 0.5, "end": 2.5}],
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="补充画面测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "补充画面"],
            )
            main_track, broll_track = content["tracks"][0], content["tracks"][1]
            main_segment = main_track["segments"][0]
            self.assertEqual(main_segment["target_timerange"]["duration"], 4_000_000)
            self.assertEqual(main_segment["volume"], 1.0)
            broll_segment = broll_track["segments"][0]
            self.assertEqual(broll_segment["target_timerange"]["start"], 500_000)
            self.assertEqual(broll_segment["target_timerange"]["duration"], 2_000_000)
            self.assertEqual(broll_segment["volume"], 0.0)
            materials = content["materials"]["videos"]
            self.assertEqual(len(materials), 2)
            self.assertEqual(
                {Path(material["path"]).resolve() for material in materials},
                {main.resolve(), broll.resolve()},
            )


if __name__ == "__main__":
    unittest.main()
