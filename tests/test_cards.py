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
    build_comparison_card_timeline,
    build_key_point_popup_timeline,
    build_progress_indicator_timeline,
    build_quote_card_timeline,
    build_step_card_timeline,
    build_summary_card_timeline,
    execute_jianying_plan,
    summary_from_transcript,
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


def make_sample_video(path: Path, duration: float = 6.0) -> bool:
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


class SummaryCardTests(unittest.TestCase):
    def test_builds_black_board_and_native_text_tracks(self) -> None:
        timeline = build_summary_card_timeline(
            "source.mp4",
            10.0,
            title="三句话讲清楚",
            summary="这是一段摘要。",
            points=["要点一", "要点二", "要点三"],
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "卡片背景板", "标题", "摘要", "要点1", "要点2", "要点3"],
        )
        board = timeline.tracks[1].clips[0]
        self.assertEqual(board.src, "solid:#000000")
        self.assertEqual(board.metadata["solid_width"], 1080)
        self.assertEqual(board.duration, 10.0)
        for track in timeline.tracks[2:]:
            self.assertEqual(track.kind, "text")
            self.assertEqual(track.clips[0].style.font, "烟波宋")
            self.assertEqual(track.clips[0].start, 0.0)
            self.assertEqual(track.clips[0].end, 10.0)
        self.assertEqual(timeline.tracks[-1].clips[0].text, "• 要点三")
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_image_background_and_window(self) -> None:
        timeline = build_summary_card_timeline(
            "source.mp4",
            10.0,
            title="标题",
            points=["要点一", "要点二"],
            start=2.0,
            end=6.0,
            background_image="bg.png",
        )
        board = timeline.tracks[1].clips[0]
        self.assertEqual(board.src, "bg.png")
        self.assertEqual(board.start, 2.0)
        self.assertEqual(board.duration, 4.0)
        self.assertEqual(timeline.tracks[2].clips[0].start, 2.0)
        self.assertEqual(timeline.tracks[2].clips[0].end, 6.0)

    def test_extracts_title_summary_and_points_from_transcript(self) -> None:
        data = {
            "segments": [
                {"start": 0.0, "end": 1.0, "text": "今天讲三个剪辑技巧。"},
                {"start": 1.0, "end": 2.0, "text": "第一，先收紧停顿。"},
                {"start": 2.0, "end": 3.5, "text": "第二，把关键词单独强调出来。"},
                {"start": 3.5, "end": 4.5, "text": "第三，结尾加关注片尾。"},
            ]
        }
        extracted = summary_from_transcript(data, 10.0)
        self.assertEqual(extracted["title"], "今天讲三个剪辑技巧")
        self.assertEqual(extracted["summary"], "今天讲三个剪辑技巧")
        self.assertGreaterEqual(len(extracted["points"]), 2)
        self.assertLessEqual(len(extracted["points"]), 4)
        self.assertTrue(all(point for point in extracted["points"]))

    def test_rejects_more_than_four_points(self) -> None:
        with self.assertRaises(ValueError):
            build_summary_card_timeline(
                "source.mp4",
                10.0,
                title="标题",
                points=["1", "2", "3", "4", "5"],
            )

    def test_cli_dry_run_with_transcript_auto_extract(self) -> None:
        run_module = load_run_module("summary-card")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"x")
            transcript = root / "transcript.json"
            transcript.write_text(
                json.dumps(
                    {
                        "segments": [
                            {"start": 0.0, "end": 1.0, "text": "今天讲三个剪辑技巧。"},
                            {"start": 1.0, "end": 2.0, "text": "第一，先收紧停顿。"},
                            {"start": 2.0, "end": 3.5, "text": "第二，把关键词单独强调出来。"},
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--transcript",
                        str(transcript),
                        "--project-name",
                        "摘要卡片测试",
                        "--duration",
                        "5",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["tracks"][0], "原视频")
            self.assertIn("卡片背景板", payload["tracks"])
            self.assertIn("标题", payload["tracks"])
            self.assertTrue(payload["validation"]["ok"])
            self.assertGreaterEqual(payload["point_count"], 2)


class QuoteAndPopupTests(unittest.TestCase):
    def test_quote_card_tracks_and_window(self) -> None:
        timeline = build_quote_card_timeline(
            "source.mp4",
            10.0,
            quote="坚持就是胜利",
            attribution="某位老师",
            start=2.0,
            end=6.0,
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "金句底板", "金句强调线", "金句", "金句出处"],
        )
        board = timeline.tracks[1].clips[0]
        self.assertEqual(board.src, "solid:#000000")
        self.assertEqual(board.start, 2.0)
        self.assertEqual(board.duration, 4.0)
        quote_cue = timeline.tracks[3].clips[0]
        self.assertIn("坚持就是胜利", quote_cue.text)
        self.assertEqual((quote_cue.start, quote_cue.end), (2.0, 6.0))
        self.assertEqual(timeline.tracks[4].clips[0].text, "—— 某位老师")
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_key_point_popup_uses_native_mask_and_keyframes(self) -> None:
        timeline = build_key_point_popup_timeline(
            "source.mp4",
            10.0,
            keyword="三年",
            start=1.0,
            end=3.0,
            label="数字",
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "强调底板", "强调文字", "强调标签"],
        )
        plate = timeline.tracks[1].clips[0]
        self.assertIsNotNone(plate.mask)
        self.assertEqual(plate.mask.type, "矩形")
        self.assertEqual(plate.mask.round_corner, 50.0)
        self.assertEqual(plate.metadata["solid_width"], 620)
        self.assertEqual(len(plate.keyframes), 2)
        self.assertEqual(plate.keyframes[0].property, "uniform_scale")
        text_cue = timeline.tracks[2].clips[0]
        self.assertEqual(text_cue.style.color.value, "#111111")
        self.assertEqual(text_cue.text, "三年")
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

        payload = to_jianying_plan(timeline, project_name="弹窗测试").to_dict()
        add_videos = [
            op["payload"]
            for op in payload["operations"]
            if op["kind"] == "add_video"
        ]
        plate_payload = next(item for item in add_videos if item["clip_id"] == "key_point_plate")
        self.assertEqual(plate_payload["mask"]["type"], "矩形")
        self.assertEqual(len(plate_payload["keyframes"]), 2)
        self.assertEqual(plate_payload["keyframes"][1]["time_offset_us"], 180_000)


class ComparisonStepProgressTests(unittest.TestCase):
    def test_comparison_card_builds_two_columns(self) -> None:
        timeline = build_comparison_card_timeline(
            "source.mp4",
            10.0,
            left_title="之前",
            left_items=["没有字幕", "节奏拖沓"],
            right_title="之后",
            right_items=["双轨字幕", "节奏紧凑", "有重点弹窗"],
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "左侧底板", "右侧底板", "左侧标题", "右侧标题", "左侧要点", "右侧要点", "对比标识"],
        )
        left_plate = timeline.tracks[1].clips[0]
        right_plate = timeline.tracks[2].clips[0]
        self.assertEqual(left_plate.transform.x, -0.5)
        self.assertEqual(right_plate.transform.x, 0.5)
        self.assertIn("• 没有字幕", timeline.tracks[5].clips[0].text)
        self.assertIn("• 节奏拖沓", timeline.tracks[5].clips[0].text)
        right_text = timeline.tracks[6].clips[0].text
        self.assertEqual(right_text.count("•"), 3)
        self.assertEqual(timeline.tracks[7].clips[0].text, "VS")
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_step_card_builds_rows_and_text_tracks(self) -> None:
        timeline = build_step_card_timeline(
            "source.mp4",
            10.0,
            steps=[("写脚本", "先定主题"), ("拍素材", "注意收音"), ("加字幕", "")],
            title="三步搞定",
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            [
                "原视频",
                "步骤底板1",
                "步骤标题1",
                "步骤说明1",
                "步骤底板2",
                "步骤标题2",
                "步骤说明2",
                "步骤底板3",
                "步骤标题3",
                "步骤卡片标题",
            ],
        )
        self.assertEqual(
            [timeline.tracks[index].clips[0].text for index in (2, 5, 8)],
            ["1. 写脚本", "2. 拍素材", "3. 加字幕"],
        )
        self.assertEqual(
            [timeline.tracks[index].clips[0].text for index in (3, 6)],
            ["先定主题", "注意收音"],
        )
        self.assertEqual(timeline.tracks[-1].clips[0].text, "三步搞定")
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_progress_indicator_static_and_chapters(self) -> None:
        static = build_progress_indicator_timeline(
            "source.mp4",
            10.0,
            progress=0.5,
        )
        self.assertEqual(
            [track.name for track in static.tracks],
            ["原视频", "进度条底", "进度条填充", "进度标签"],
        )
        fill = static.tracks[2].clips[0]
        self.assertEqual(fill.metadata["solid_width"], 450)
        self.assertAlmostEqual(fill.transform.x, round((-450 + 225) / 540, 4))
        self.assertEqual(static.tracks[3].clips[0].text, "50%")

        chapters = build_progress_indicator_timeline(
            "source.mp4",
            9.0,
            chapters=[
                {"start": 0.0, "end": 3.0, "title": "开场"},
                {"start": 3.0, "end": 6.0, "title": "方法"},
                {"start": 6.0, "end": 9.0, "title": "结尾"},
            ],
        )
        self.assertEqual(chapters.metadata["mode"], "chapters")
        self.assertEqual(len(chapters.tracks[2].clips), 3)
        self.assertEqual(
            [clip.metadata["solid_width"] for clip in chapters.tracks[2].clips],
            [300, 300, 300],
        )
        self.assertEqual(
            [clip.text for clip in chapters.tracks[3].clips],
            ["开场（1/3）", "方法（2/3）", "结尾（3/3）"],
        )
        report = TimelineValidator().validate(chapters)
        self.assertTrue(report.ok, report.to_dict())


class CardDraftStructureTests(unittest.TestCase):
    def test_real_drafts_contain_native_plates_and_text_tracks(self) -> None:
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
            drafts_root = root / "drafts"
            drafts_root.mkdir()

            timelines = {
                "summary-card": build_summary_card_timeline(
                    str(source),
                    6.0,
                    title="三句话讲清楚",
                    summary="摘要",
                    points=["要点一", "要点二"],
                ),
                "quote-card": build_quote_card_timeline(
                    str(source),
                    6.0,
                    quote="坚持就是胜利",
                    attribution="某位老师",
                    start=1.0,
                    end=4.0,
                ),
                "key-point-popup": build_key_point_popup_timeline(
                    str(source),
                    6.0,
                    keyword="三年",
                    start=1.0,
                    end=3.0,
                    label="数字",
                ),
                "comparison-card": build_comparison_card_timeline(
                    str(source),
                    6.0,
                    left_title="之前",
                    left_items=["没有字幕"],
                    right_title="之后",
                    right_items=["双轨字幕", "重点弹窗"],
                ),
                "step-card": build_step_card_timeline(
                    str(source),
                    6.0,
                    steps=[("写脚本", "先定主题"), ("拍素材", "注意收音")],
                    title="三步搞定",
                ),
                "progress-indicator": build_progress_indicator_timeline(
                    str(source),
                    6.0,
                    progress=0.65,
                ),
            }
            for project_name, timeline in timelines.items():
                backend = LocalJianyingBackend(
                    drafts_root,
                    process_checker=lambda: False,
                )
                saved = execute_jianying_plan(
                    to_jianying_plan(timeline, project_name=project_name),
                    backend,
                )["saved"]
                content = json.loads(
                    (Path(saved["draft_path"]) / "draft_content.json").read_text(
                        encoding="utf-8"
                    )
                )
                self.assertEqual(
                    [track["name"] for track in content["tracks"]],
                    [track.name for track in timeline.tracks],
                    project_name,
                )
                self.assertEqual(
                    len(content["materials"]["texts"]),
                    sum(
                        1
                        for track in timeline.tracks
                        if track.kind == "text"
                        for _ in track.clips
                    ),
                    project_name,
                )
                # 纯色底板是草稿 Resources 内的原生图片素材，文字仍是独立文字轨。
                photo_materials = [
                    material
                    for material in content["materials"]["videos"]
                    if material.get("type") == "photo"
                ]
                solid_clip_count = sum(
                    1
                    for track in timeline.tracks
                    if track.kind == "video"
                    for clip in track.clips
                    if str(clip.src).startswith("solid:")
                )
                self.assertEqual(len(photo_materials), solid_clip_count, project_name)
                for material in photo_materials:
                    self.assertTrue(Path(material["path"]).is_file(), project_name)

            # 重点弹窗写入原生蒙版与缩放关键帧。
            keypoint_dir = drafts_root / "key-point-popup"
            keypoint = json.loads(
                (keypoint_dir / "draft_content.json").read_text(encoding="utf-8")
            )
            masks = keypoint["materials"]["masks"]
            self.assertEqual(len(masks), 1)
            self.assertEqual(masks[0]["name"], "矩形")
            self.assertEqual(masks[0]["config"]["roundCorner"], 0.5)
            plate_track = keypoint["tracks"][1]
            self.assertTrue(plate_track["segments"][0]["common_keyframes"])

    def test_quote_card_cli_dry_run(self) -> None:
        run_module = load_run_module("quote-card")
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
                        "--quote",
                        "坚持就是胜利",
                        "--attribution",
                        "某位老师",
                        "--start",
                        "1",
                        "--end",
                        "4",
                        "--project-name",
                        "金句卡片测试",
                        "--duration",
                        "6",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["window_start"], 1.0)
            self.assertEqual(payload["window_end"], 4.0)
            self.assertTrue(payload["validation"]["ok"])


if __name__ == "__main__":
    unittest.main()
