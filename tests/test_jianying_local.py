import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from ai_jianji import (
    Canvas,
    ClipTransform,
    Color,
    Cue,
    JianyingProcessRunningError,
    LocalJianyingBackend,
    SplitPane,
    SplitScreen,
    StackSplit,
    Stroke,
    TextBlock,
    TextPane,
    TextStyle,
    TranscriptPane,
    TimelineBuilder,
    VideoCrop,
    execute_jianying_plan,
    to_jianying_plan,
)


def make_sample_video(path: Path, duration: float = 0.5) -> bool:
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


def make_sample_image(path: Path) -> bool:
    try:
        from PIL import Image
    except ImportError:
        return False
    Image.new("RGB", (360, 640), (40, 100, 200)).save(path)
    return path.is_file()


class LocalJianyingBackendTests(unittest.TestCase):
    def test_refuses_to_write_while_jianying_is_running(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "drafts"
            root.mkdir()
            backend = LocalJianyingBackend(
                root,
                process_checker=lambda: True,
            )
            with self.assertRaises(JianyingProcessRunningError):
                backend.create_project(
                    {
                        "name": "不该写入",
                        "width": 1080,
                        "height": 1920,
                        "fps": 30,
                    }
                )

    def test_writes_real_stack_split_draft_and_backup(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")

        with tempfile.TemporaryDirectory() as temp_dir:
            root_path = Path(temp_dir)
            source = root_path / "source.mp4"
            if not make_sample_video(source):
                self.skipTest("需要 ffmpeg 才能生成测试视频")

            drafts_root = root_path / "drafts"
            drafts_root.mkdir()
            backup_root = root_path / "backups"
            project_name = "StackSplit_测试草稿"

            def build(volume: float) -> dict:
                timeline = (
                    TimelineBuilder(
                        "StackSplit 测试",
                        Canvas(1080, 1920, 30),
                    )
                    .add(
                        StackSplit.same_source_5x5(
                            str(source),
                            duration=0.4,
                            bottom_volume=volume,
                        )
                    )
                    .build(duration=0.4)
                )
                backend = LocalJianyingBackend(
                    drafts_root,
                    allow_replace=True,
                    backup_root=backup_root,
                    process_checker=lambda: False,
                )
                plan = to_jianying_plan(
                    timeline,
                    project_name=project_name,
                    overwrite=True,
                )
                return execute_jianying_plan(plan, backend)["saved"]

            first = build(0.0)
            draft_path = Path(first["draft_path"])
            content_path = draft_path / "draft_content.json"
            content = json.loads(content_path.read_text(encoding="utf-8"))

            self.assertEqual(len(content["tracks"]), 2)
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["下方人物-裁剪", "上方人物-裁剪"],
            )
            bottom, top = [track["segments"][0] for track in content["tracks"]]
            self.assertEqual(bottom["clip"]["transform"]["y"], -0.5)
            self.assertEqual(top["clip"]["transform"]["y"], 0.5)
            self.assertEqual(bottom["volume"], 0.0)
            self.assertEqual(top["volume"], 1.0)

            materials = content["materials"]["videos"]
            self.assertEqual(len(materials), 2)
            for material in materials:
                self.assertEqual(material["crop"]["upper_left_y"], 0.04)
                self.assertEqual(material["crop"]["lower_left_y"], 0.54)

            second = build(0.25)
            self.assertIsNotNone(second["backup_path"])
            self.assertTrue(Path(second["backup_path"]).is_dir())
            replaced = json.loads(
                (Path(second["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                replaced["tracks"][0]["segments"][0]["volume"],
                0.25,
            )

    def test_writes_left_right_video_image_split(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")

        with tempfile.TemporaryDirectory() as temp_dir:
            root_path = Path(temp_dir)
            source = root_path / "source.mp4"
            image = root_path / "bottom.png"
            if not make_sample_video(source) or not make_sample_image(image):
                self.skipTest("需要 ffmpeg 和 Pillow 才能生成测试素材")

            drafts_root = root_path / "drafts"
            drafts_root.mkdir()
            crop = VideoCrop.vertical(
                left=0.25,
                right=0.75,
                top=0.0,
                bottom=1.0,
            )
            component = SplitScreen(
                direction="left-right",
                first=SplitPane(
                    str(source),
                    "左方视频",
                    "split_left",
                    crop,
                    ClipTransform(x=-0.5),
                    duration=0.4,
                ),
                second=SplitPane(
                    str(image),
                    "右方图片",
                    "split_right",
                    crop,
                    ClipTransform(x=0.5),
                    volume=0.0,
                    duration=0.4,
                ),
            )
            timeline = (
                TimelineBuilder("左右视频图片测试", Canvas(1080, 1920, 30))
                .add(component)
                .build(duration=0.4)
            )
            backend = LocalJianyingBackend(
                drafts_root,
                process_checker=lambda: False,
            )
            saved = execute_jianying_plan(
                to_jianying_plan(
                    timeline,
                    project_name="左右视频图片测试",
                ),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )

            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["右方图片", "左方视频"],
            )
            right, left = [
                track["segments"][0] for track in content["tracks"]
            ]
            self.assertEqual(right["clip"]["transform"]["x"], 0.5)
            self.assertEqual(left["clip"]["transform"]["x"], -0.5)
            self.assertEqual(
                sorted(material.get("type") for material in content["materials"]["videos"]),
                ["photo", "video"],
            )

    def test_writes_video_text_split_with_black_board(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")

        with tempfile.TemporaryDirectory() as temp_dir:
            root_path = Path(temp_dir)
            source = root_path / "source.mp4"
            if not make_sample_video(source):
                self.skipTest("需要 ffmpeg 才能生成测试视频")

            drafts_root = root_path / "drafts"
            drafts_root.mkdir()
            style = TextStyle(
                font="烟波宋",
                size=10.0,
                color=Color("#FFFFFF"),
                stroke=Stroke(Color("#000000"), 24.0),
                transform_y=0.0,
            )
            text_pane = TextPane(
                blocks=(TextBlock("main", "黑色背景板上的文字", style),),
                duration=0.4,
            )
            component = SplitScreen(
                direction="top-bottom",
                first=SplitPane(
                    str(source),
                    "上方视频",
                    "split_top",
                    VideoCrop.vertical(top=0.04, bottom=0.54),
                    ClipTransform(y=0.5),
                    duration=0.4,
                ),
                second=text_pane,
            )
            timeline = (
                TimelineBuilder("视频文字测试", Canvas(1080, 1920, 30))
                .add(component)
                .build(duration=0.4)
            )
            backend = LocalJianyingBackend(
                drafts_root,
                process_checker=lambda: False,
            )
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="视频文字测试"),
                backend,
            )["saved"]
            draft_path = Path(saved["draft_path"])
            content_text = (draft_path / "draft_content.json").read_text(
                encoding="utf-8"
            )
            content = json.loads(content_text)

            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["文字背景板", "text_pane-main", "上方视频"],
            )
            self.assertEqual(len(content["materials"]["texts"]), 1)
            self.assertIn("黑色背景板上的文字", content_text)
            self.assertEqual(
                sorted(m.get("type") for m in content["materials"]["videos"]),
                ["photo", "video"],
            )

            background_materials = [
                material
                for material in content["materials"]["videos"]
                if material.get("type") == "photo"
            ]
            self.assertEqual(len(background_materials), 1)
            background_path = Path(background_materials[0]["path"])
            self.assertTrue(background_path.is_file())
            self.assertTrue(
                str(draft_path).lower() in str(background_path).lower()
            )

    def test_writes_timed_transcript_pane(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")

        with tempfile.TemporaryDirectory() as temp_dir:
            root_path = Path(temp_dir)
            source = root_path / "source.mp4"
            if not make_sample_video(source, duration=1.0):
                self.skipTest("需要 ffmpeg 才能生成测试视频")

            drafts_root = root_path / "drafts"
            drafts_root.mkdir()
            style = TextStyle(
                font="烟波宋",
                size=10.0,
                color=Color("#FFFFFF"),
                stroke=Stroke(Color("#000000"), 24.0),
                transform_y=0.0,
            )
            transcript_pane = TranscriptPane(
                cues=(
                    Cue("c1", "第一句口播", 0.0, 0.4),
                    Cue("c2", "第二句口播", 0.5, 0.9),
                ),
                style=style,
                duration=0.9,
            )
            component = SplitScreen(
                direction="top-bottom",
                first=SplitPane(
                    str(source),
                    "上方视频",
                    "split_top",
                    VideoCrop.vertical(top=0.04, bottom=0.54),
                    ClipTransform(y=0.5),
                    duration=0.9,
                ),
                second=transcript_pane,
            )
            timeline = (
                TimelineBuilder("口播文字测试", Canvas(1080, 1920, 30))
                .add(component)
                .build(duration=0.9)
            )
            backend = LocalJianyingBackend(
                drafts_root,
                process_checker=lambda: False,
            )
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="口播文字测试"),
                backend,
            )["saved"]
            draft_path = Path(saved["draft_path"])
            content_text = (draft_path / "draft_content.json").read_text(
                encoding="utf-8"
            )
            content = json.loads(content_text)

            text_track = next(
                track for track in content["tracks"]
                if track["name"] == "口播文字"
            )
            self.assertEqual(len(text_track["segments"]), 2)
            self.assertEqual(len(content["materials"]["texts"]), 2)
            self.assertIn("第一句口播", content_text)
            self.assertIn("第二句口播", content_text)


if __name__ == "__main__":
    unittest.main()
