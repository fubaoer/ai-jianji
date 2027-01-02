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
    AutoCoverError,
    LocalJianyingBackend,
    PrivacyMaskError,
    TimelineValidator,
    build_dialogue_captions_timeline,
    build_privacy_box_timeline,
    detect_scene_times,
    execute_jianying_plan,
    extract_cover,
    redact_video,
    select_cover_time,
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


def make_sample_video(path: Path, duration: float = 4.0, source: str = "color=c=0x334155:s=360x640") -> bool:
    if not shutil.which("ffmpeg"):
        return False
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"{source}:d={duration}:r=30",
            "-pix_fmt", "yuv420p", str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


def make_noisy_testsrc(path: Path, duration: float = 2.0) -> bool:
    if not shutil.which("ffmpeg"):
        return False
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"testsrc=size=320x240:duration={duration}:r=30",
            "-vf", "noise=alls=40:allf=t", "-pix_fmt", "yuv420p", str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


def extract_frame(video: Path, time: float, output: Path) -> bool:
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-ss", f"{time}", "-i", str(video), "-frames:v", "1", str(output),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and output.is_file()


def distinct_colors(image_path: Path, box: tuple[int, int, int, int]) -> int:
    from PIL import Image

    with Image.open(image_path) as image:
        region = image.convert("RGB").crop(box)
        pixels = (
            region.get_flattened_data()
            if hasattr(region, "get_flattened_data")
            else region.getdata()
        )
        return len(set(pixels))


class PrivacyMaskTests(unittest.TestCase):
    def test_box_mode_builds_native_occlusion_layers(self) -> None:
        timeline = build_privacy_box_timeline(
            "source.mp4",
            4.0,
            [{"x": 0.0, "y": 0.0, "w": 0.5, "h": 0.5}, {"x": 0.5, "y": 0.5, "w": 0.25, "h": 0.25}],
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "遮挡1", "遮挡2"],
        )
        first = timeline.tracks[1].clips[0]
        self.assertEqual(first.src, "solid:#000000")
        self.assertEqual(first.metadata["solid_width"], 540)
        self.assertEqual(first.metadata["solid_height"], 960)
        self.assertAlmostEqual(first.transform.x, -0.5)
        self.assertAlmostEqual(first.transform.y, 0.5)
        self.assertTrue(timeline.metadata["reversible"])
        self.assertTrue(TimelineValidator().validate(timeline).ok)
        with self.assertRaises(PrivacyMaskError):
            build_privacy_box_timeline("source.mp4", 4.0, [{"x": 0.9, "y": 0.9, "w": 0.5, "h": 0.2}])

    def test_mosaic_fallback_pixelates_box_and_keeps_source(self) -> None:
        try:
            from PIL import Image  # noqa: F401
        except ImportError:
            self.skipTest("需要 Pillow 检查像素结果")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "testsrc.mp4"
            if not make_noisy_testsrc(source, 2.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            before_bytes = source.read_bytes()
            output = root / "redacted.mp4"
            result = redact_video(
                source,
                output,
                [{"x": 0.25, "y": 0.25, "w": 0.5, "h": 0.5}],
                block_size=16,
                width=320,
                height=240,
            )
            self.assertTrue(output.is_file())
            self.assertTrue(result["fallback"])
            self.assertIn("FFmpeg", result["fallback_reason"])
            self.assertEqual(source.read_bytes(), before_bytes)

            original_frame = root / "before.png"
            redacted_frame = root / "after.png"
            self.assertTrue(extract_frame(source, 1.0, original_frame))
            self.assertTrue(extract_frame(output, 1.0, redacted_frame))
            box = (80, 60, 240, 180)
            original_colors = distinct_colors(original_frame, box)
            redacted_colors = distinct_colors(redacted_frame, box)
            self.assertGreater(original_colors, 1000)
            self.assertLess(redacted_colors, original_colors / 4)

    def test_cli_mosaic_dry_run_and_box_dry_run(self) -> None:
        run_module = load_run_module("privacy-mask")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"x")
            output = root / "redacted.mp4"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source", str(source),
                        "--box", "0.2,0.2,0.3,0.3",
                        "--mode", "mosaic",
                        "--output", str(output),
                        "--source-size", "320x240",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["mode"], "dry-run")
            self.assertTrue(payload["fallback"])
            self.assertIn("crop=", payload["filter_complex"])
            self.assertIn("FFmpeg", payload["fallback_reason"])
            self.assertFalse(output.exists())

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source", str(source),
                        "--box", "0.2,0.2,0.3,0.3",
                        "--mode", "box",
                        "--project-name", "隐私遮挡测试",
                        "--duration", "4",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["mode"], "box")
            self.assertTrue(payload["reversible"])
            self.assertEqual(payload["tracks"], ["原视频", "遮挡1"])
            self.assertTrue(payload["validation"]["ok"])


class DialogueCaptionsTests(unittest.TestCase):
    def transcript(self) -> dict:
        return {
            "segments": [
                {"id": "a1", "start": 0.0, "end": 1.0, "text": "你先说。", "speaker": "A"},
                {"id": "b1", "start": 1.1, "end": 2.0, "text": "好的，我先说。", "speaker": "B"},
                {"id": "a2", "start": 2.1, "end": 3.0, "text": "我补充一点。", "speaker": "A"},
            ]
        }

    def test_left_right_and_top_bottom_layouts(self) -> None:
        left_right = build_dialogue_captions_timeline(
            "source.mp4", 4.0, self.transcript(), layout="left-right"
        )
        self.assertEqual(
            [track.name for track in left_right.tracks],
            ["原视频", "说话人A字幕", "说话人B字幕"],
        )
        self.assertEqual(
            [len(track.clips) for track in left_right.tracks[1:]],
            [2, 1],
        )
        style_a = left_right.tracks[1].clips[0].style
        style_b = left_right.tracks[2].clips[0].style
        self.assertEqual((style_a.transform_x, style_a.transform_y), (-0.48, -0.82))
        self.assertEqual((style_b.transform_x, style_b.transform_y), (0.48, -0.82))
        self.assertEqual(style_a.color.value, "#FFFFFF")
        self.assertEqual(style_b.color.value, "#FFD400")
        self.assertLessEqual(style_a.max_line_width, 0.42)
        report = TimelineValidator().validate(left_right)
        self.assertTrue(report.ok, report.to_dict())

        stacked = build_dialogue_captions_timeline(
            "source.mp4", 4.0, self.transcript(), layout="top-bottom"
        )
        top_style = stacked.tracks[1].clips[0].style
        bottom_style = stacked.tracks[2].clips[0].style
        self.assertEqual((top_style.transform_x, top_style.transform_y), (0.0, 0.16))
        self.assertEqual((bottom_style.transform_x, bottom_style.transform_y), (0.0, -0.82))

    def test_rejects_more_than_two_speakers(self) -> None:
        data = {
            "segments": [
                {"start": 0.0, "end": 1.0, "text": "A说。", "speaker": "A"},
                {"start": 1.0, "end": 2.0, "text": "B说。", "speaker": "B"},
                {"start": 2.0, "end": 3.0, "text": "C说。", "speaker": "C"},
            ]
        }
        with self.assertRaises(ValueError):
            build_dialogue_captions_timeline("source.mp4", 4.0, data)

    def test_cli_dry_run_and_real_draft(self) -> None:
        run_module = load_run_module("dialogue-captions")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"x")
            transcript = root / "transcript.json"
            transcript.write_text(json.dumps(self.transcript(), ensure_ascii=False), encoding="utf-8")
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source", str(source),
                        "--transcript", str(transcript),
                        "--layout", "left-right",
                        "--project-name", "对话字幕测试",
                        "--duration", "4",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["speakers"], ["A", "B"])
            self.assertEqual(payload["caption_count"], 3)
            self.assertEqual(payload["tracks"], ["原视频", "说话人A字幕", "说话人B字幕"])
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
            if not make_sample_video(source, 4.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            timeline = build_dialogue_captions_timeline(
                str(source), 4.0, self.transcript(), layout="left-right"
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="对话字幕测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "说话人A字幕", "说话人B字幕"],
            )
            self.assertEqual(len(content["materials"]["texts"]), 3)
            self.assertEqual(len(content["tracks"][1]["segments"]), 2)
            self.assertEqual(len(content["tracks"][2]["segments"]), 1)


class AutoCoverTests(unittest.TestCase):
    def test_select_cover_time_modes(self) -> None:
        self.assertEqual(select_cover_time(10.0, time=2.5), (2.5, "explicit"))
        self.assertEqual(
            select_cover_time(10.0, scene_times=(1.0, 2.5, 8.0)),
            (2.5, "scene"),
        )
        self.assertEqual(select_cover_time(10.0), (1.0, "fallback"))
        with self.assertRaises(AutoCoverError):
            select_cover_time(10.0, time=12.0)

    def test_extract_cover_and_cli(self) -> None:
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("需要 Pillow 检查封面")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 生成测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "testsrc.mp4"
            if not make_sample_video(source, 3.0, source="testsrc=size=320x240"):
                self.skipTest("ffmpeg 生成测试视频失败")
            cover = root / "cover.jpg"
            result = extract_cover(source, cover, 1.0)
            self.assertTrue(cover.is_file())
            with Image.open(cover) as image:
                self.assertEqual(image.size, (320, 240))
            self.assertEqual(result["time"], 1.0)

            scenes = detect_scene_times(source, threshold=0.99)
            self.assertIsInstance(scenes, tuple)

            run_module = load_run_module("auto-cover")
            dry_output = root / "dry_cover.jpg"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source", str(source),
                        "--output", str(dry_output),
                        "--time", "1.5",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["mode"], "dry-run")
            self.assertEqual(payload["selected_time"], 1.5)
            self.assertEqual(payload["method"], "explicit")
            self.assertFalse(dry_output.exists())

            real_output = root / "real_cover.jpg"
            with redirect_stdout(io.StringIO()):
                code = run_module.main(
                    [
                        "--source", str(source),
                        "--output", str(real_output),
                        "--no-scene-detect",
                    ]
                )
            self.assertEqual(code, 0)
            self.assertTrue(real_output.is_file())

            auto_output = root / "auto_cover.jpg"
            with redirect_stdout(io.StringIO()) as stdout:
                code = run_module.main(
                    [
                        "--source", str(source),
                        "--output", str(auto_output),
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertIn(payload["method"], ("scene", "fallback"))
            self.assertGreater(payload["selected_time"], 0.0)


class FollowEndCardSkillTests(unittest.TestCase):
    def make_avatar(self, path: Path) -> bool:
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return False
        image = Image.new("RGB", (200, 200), (40, 80, 160))
        draw = ImageDraw.Draw(image)
        draw.ellipse((30, 30, 170, 170), fill=(240, 200, 120))
        image.save(path)
        return path.is_file()

    def test_cli_dry_run_and_render(self) -> None:
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("需要 Pillow 才能生成头像与片尾")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能渲染片尾")
        run_module = load_run_module("follow-end-card")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            avatar = root / "avatar.png"
            if not self.make_avatar(avatar):
                self.skipTest("生成头像失败")
            report_path = root / "report.json"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--avatar", str(avatar),
                        "--line1", "关注我",
                        "--line2", "学剪辑超简单",
                        "--duration", "0.6",
                        "--width", "360",
                        "--height", "640",
                        "--fps", "20",
                        "--report", str(report_path),
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["mode"], "dry-run")
            self.assertEqual(payload["frame_count"], 12)
            self.assertEqual(payload["card"]["line1"], "关注我")
            self.assertEqual(payload["card"]["style"]["text_color"], "#F6D403")
            self.assertFalse((root / "end_card.mp4").exists())

            output = root / "end_card.mp4"
            with redirect_stdout(io.StringIO()):
                code = run_module.main(
                    [
                        "--avatar", str(avatar),
                        "--line1", "关注我",
                        "--line2", "学剪辑超简单",
                        "--duration", "0.6",
                        "--width", "360",
                        "--height", "640",
                        "--fps", "20",
                        "--output", str(output),
                        "--report", str(report_path),
                    ]
                )
            self.assertEqual(code, 0)
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 1000)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["mode"], "write")
            self.assertEqual(report["result"]["frame_count"], 12)


if __name__ == "__main__":
    unittest.main()
