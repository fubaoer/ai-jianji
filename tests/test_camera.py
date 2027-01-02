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
    Canvas,
    LocalJianyingBackend,
    TimelineValidator,
    build_auto_reframe_timeline,
    build_speed_ramp_timeline,
    build_zoom_emphasis_timeline,
    compute_reframe,
    execute_jianying_plan,
    to_jianying_plan,
    windows_from_transcript,
)


REPO_ROOT = Path(__file__).resolve().parents[1]


def load_run_module(name: str):
    path = REPO_ROOT / "skills" / name / "scripts" / "run.py"
    spec = importlib.util.spec_from_file_location(f"{name}_run", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_sample_video(path: Path, duration: float = 6.0, size: str = "360x640") -> bool:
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
            f"color=c=0x334155:s={size}:d={duration}:r=30",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


def run_cli_dry_run(module, source: Path, extra: list[str]) -> tuple[int, dict]:
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = module.main(
            [
                "--source",
                str(source),
                "--project-name",
                "测试草稿",
                "--duration",
                "6",
                "--dry-run",
                *extra,
            ]
        )
    return code, json.loads(stdout.getvalue()) if code == 0 else {}


class ZoomEmphasisTests(unittest.TestCase):
    def test_builds_native_keyframes_only_inside_windows(self) -> None:
        timeline = build_zoom_emphasis_timeline(
            "source.mp4",
            10.0,
            [{"start": 2.0, "end": 4.0, "scale": 1.15, "x": 0.1}],
        )
        self.assertEqual([track.name for track in timeline.tracks], ["原视频"])
        clips = timeline.tracks[0].clips
        self.assertEqual(len(clips), 3)
        self.assertEqual(
            [(clip.start, clip.duration, clip.source_start) for clip in clips],
            [(0.0, 2.0, 0.0), (2.0, 2.0, 2.0), (4.0, 6.0, 4.0)],
        )
        self.assertEqual(clips[0].keyframes, ())
        self.assertEqual(clips[2].keyframes, ())
        emphasis = clips[1]
        scale_keys = [k for k in emphasis.keyframes if k.property == "uniform_scale"]
        position_keys = [k for k in emphasis.keyframes if k.property == "position_x"]
        self.assertEqual(len(scale_keys), 4)
        self.assertEqual(len(position_keys), 4)
        self.assertEqual(
            [(k.time_offset, k.value) for k in scale_keys],
            [(0.0, 1.0), (0.18, 1.15), (1.82, 1.15), (2.0, 1.0)],
        )
        self.assertEqual(emphasis.volume, 1.0)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_windows_from_transcript_picks_number_and_result(self) -> None:
        data = {
            "segments": [
                {"start": 0.0, "end": 1.5, "text": "有一位老师，整整努力了三年。"},
                {"start": 1.6, "end": 3.0, "text": "后来他成了辅导老师。"},
                {"start": 3.1, "end": 4.5, "text": "最后拿到了结果。"},
            ]
        }
        windows = windows_from_transcript(data, 6.0)
        self.assertEqual([(w.start, w.end) for w in windows], [(0.0, 1.5), (3.1, 4.5)])
        all_windows = windows_from_transcript(data, 6.0, include_all=True)
        self.assertEqual(len(all_windows), 3)

    def test_rejects_overlapping_or_shrinking_windows(self) -> None:
        with self.assertRaises(ValueError):
            build_zoom_emphasis_timeline(
                "source.mp4",
                10.0,
                [{"start": 1, "end": 3}, {"start": 2, "end": 4}],
            )
        with self.assertRaises(ValueError):
            build_zoom_emphasis_timeline(
                "source.mp4",
                10.0,
                [{"start": 1, "end": 3, "scale": 0.9}],
            )

    def test_cli_dry_run_and_real_draft_keyframes(self) -> None:
        run_module = load_run_module("zoom-emphasis")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dummy = root / "dummy.mp4"
            dummy.write_bytes(b"x")
            code, payload = run_cli_dry_run(
                run_module,
                dummy,
                ["--focus", "1-3:1.2:0.05"],
            )
            self.assertEqual(code, 0)
            self.assertEqual(payload["window_count"], 1)
            self.assertEqual(payload["segment_count"], 3)
            self.assertTrue(payload["validation"]["ok"])
            self.assertTrue(payload["experimental"])

        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, 6.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_zoom_emphasis_timeline(
                str(source),
                6.0,
                [{"start": 1.0, "end": 3.0, "scale": 1.2}],
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="缩放强调测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            segments = content["tracks"][0]["segments"]
            self.assertEqual(len(segments), 3)
            self.assertFalse(segments[0].get("common_keyframes"))
            self.assertTrue(segments[1].get("common_keyframes"))
            self.assertFalse(segments[2].get("common_keyframes"))
            keyframe_text = json.dumps(segments[1]["common_keyframes"])
            self.assertIn("1.2", keyframe_text)
            values = [
                item["values"][0]
                for group in segments[1]["common_keyframes"]
                for item in group["keyframe_list"]
            ]
            self.assertIn(1.2, values)
            self.assertEqual(segments[1]["source_timerange"]["start"], 1_000_000)
            self.assertEqual(segments[1]["target_timerange"]["duration"], 2_000_000)


class AutoReframeTests(unittest.TestCase):
    def test_crop_math_for_horizontal_source_to_vertical_canvas(self) -> None:
        result = compute_reframe(1920, 1080, 1080, 1920)
        self.assertAlmostEqual(result.crop.upper_left_x, 0.341797, places=5)
        self.assertAlmostEqual(result.crop.upper_right_x, 0.658203, places=5)
        self.assertEqual(result.crop.upper_left_y, 0.0)
        self.assertEqual(result.crop.lower_left_y, 1.0)

        zoomed = compute_reframe(1920, 1080, 1080, 1920, zoom=1.25)
        self.assertAlmostEqual(zoomed.crop.upper_left_x, 0.373438, places=5)
        self.assertAlmostEqual(zoomed.crop.upper_right_x, 0.626562, places=5)
        self.assertAlmostEqual(zoomed.crop.upper_left_y, 0.1, places=5)
        self.assertAlmostEqual(zoomed.crop.lower_left_y, 0.9, places=5)

        edge = compute_reframe(1920, 1080, 1080, 1920, focus_x=0.02)
        self.assertEqual(edge.crop.upper_left_x, 0.0)
        self.assertAlmostEqual(edge.crop.upper_right_x, 0.316406, places=5)

        same = compute_reframe(1080, 1920, 1080, 1920)
        self.assertEqual(
            (same.crop.upper_left_x, same.crop.upper_right_x, same.crop.upper_left_y, same.crop.lower_left_y),
            (0.0, 1.0, 0.0, 1.0),
        )

    def test_timeline_keeps_source_and_native_crop(self) -> None:
        timeline = build_auto_reframe_timeline(
            "source.mp4",
            10.0,
            source_width=1920,
            source_height=1080,
            canvas=Canvas(1080, 1920, 30),
            focus_x=0.5,
            focus_y=0.5,
            zoom=1.25,
        )
        clip = timeline.tracks[0].clips[0]
        self.assertEqual(clip.src, "source.mp4")
        self.assertEqual((clip.start, clip.duration), (0.0, 10.0))
        self.assertEqual(clip.volume, 1.0)
        self.assertAlmostEqual(clip.crop.upper_left_x, 0.373438, places=5)
        self.assertEqual(clip.transform.scale_x, 1.0)
        self.assertEqual(timeline.metadata["source_preserved"], True)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())
        payload = to_jianying_plan(timeline, project_name="裁剪测试").to_dict()
        add_video = next(
            op["payload"] for op in payload["operations"] if op["kind"] == "add_video"
        )
        self.assertAlmostEqual(add_video["crop"]["upper_left_x"], 0.373438, places=5)

    def test_cli_dry_run_and_real_draft_crop(self) -> None:
        run_module = load_run_module("auto-reframe")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dummy = root / "dummy.mp4"
            dummy.write_bytes(b"x")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(dummy),
                        "--source-size",
                        "1920x1080",
                        "--zoom",
                        "1.25",
                        "--duration",
                        "6",
                        "--project-name",
                        "裁剪测试",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertAlmostEqual(payload["crop"]["upper_left_x"], 0.373438, places=5)
            self.assertTrue(payload["validation"]["ok"])

        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, 3.0, size="640x360"):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_auto_reframe_timeline(
                str(source),
                3.0,
                source_width=640,
                source_height=360,
                canvas=Canvas(1080, 1920, 30),
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="裁剪测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            material = content["materials"]["videos"][0]
            self.assertEqual(Path(material["path"]).resolve(), source.resolve())
            self.assertAlmostEqual(material["crop"]["upper_left_x"], 0.341797, places=5)
            self.assertAlmostEqual(material["crop"]["upper_right_x"], 0.658203, places=5)
            self.assertEqual(material["crop"]["upper_left_y"], 0.0)
            self.assertEqual(material["crop"]["lower_left_y"], 1.0)


class SpeedRampTests(unittest.TestCase):
    def test_builds_native_speed_segments(self) -> None:
        timeline = build_speed_ramp_timeline(
            "source.mp4",
            10.0,
            [(2.0, 4.0, 2.0), (6.0, 7.0, 0.5)],
        )
        clips = timeline.tracks[0].clips
        self.assertEqual(
            [(clip.start, clip.duration, clip.source_start, clip.speed) for clip in clips],
            [
                (0.0, 2.0, 0.0, 1.0),
                (2.0, 1.0, 2.0, 2.0),
                (3.0, 2.0, 4.0, 1.0),
                (5.0, 2.0, 6.0, 0.5),
                (7.0, 3.0, 7.0, 1.0),
            ],
        )
        self.assertEqual(timeline.duration, 10.0)
        self.assertEqual(timeline.metadata["source_duration"], 10.0)
        self.assertEqual(timeline.metadata["output_duration"], 10.0)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_rejects_overlap_and_out_of_range_speed(self) -> None:
        with self.assertRaises(ValueError):
            build_speed_ramp_timeline("source.mp4", 10.0, [(1, 3, 2.0), (2, 4, 1.5)])
        with self.assertRaises(ValueError):
            build_speed_ramp_timeline("source.mp4", 10.0, [(1, 3, 10.0)])

    def test_cli_dry_run_and_real_draft_speed(self) -> None:
        run_module = load_run_module("speed-ramp")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dummy = root / "dummy.mp4"
            dummy.write_bytes(b"x")
            code, payload = run_cli_dry_run(run_module, dummy, ["--ramp", "1-3:2.0"])
            self.assertEqual(code, 0)
            self.assertEqual(payload["output_duration_seconds"], 5.0)
            self.assertEqual(payload["segment_count"], 3)
            self.assertEqual(payload["segments"][1]["speed"], 2.0)
            self.assertTrue(payload["validation"]["ok"])

        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, 6.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_speed_ramp_timeline(
                str(source),
                6.0,
                [(1.0, 3.0, 2.0)],
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="变速测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            segments = content["tracks"][0]["segments"]
            self.assertEqual(len(segments), 3)
            fast = segments[1]
            self.assertAlmostEqual(fast["speed"], 2.0, places=2)
            self.assertEqual(fast["source_timerange"]["start"], 1_000_000)
            self.assertEqual(fast["source_timerange"]["duration"], 2_000_000)
            self.assertEqual(fast["target_timerange"]["duration"], 1_000_000)
            self.assertEqual(content["duration"], 5_000_000)


if __name__ == "__main__":
    unittest.main()
