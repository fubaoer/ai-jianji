import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from ai_jianji import (
    Canvas,
    KeywordCaption,
    KeywordCaptionInputError,
    LocalJianyingBackend,
    TimelineValidator,
    YANBO_THREE_COLOR,
    build_keyword_captions_timeline,
    classify_keyword,
    execute_jianying_plan,
    extract_keyword,
    infer_color_role,
    keyword_captions_summary,
    load_keyword_captions,
    load_keyword_list,
    to_jianying_plan,
)
from ai_jianji.compositions.keyword_captions import (
    parse_script_text,
    parse_transcript_data,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
RUN_SCRIPT = REPO_ROOT / "skills" / "keyword-captions" / "scripts" / "run.py"


def load_run_module():
    spec = importlib.util.spec_from_file_location("keyword_captions_run", RUN_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sample_transcript() -> dict:
    return {
        "segments": [
            {
                "start": 0.0,
                "end": 3.1,
                "text": "有一位老师，整整努力了三年。",
                "keyword": "整整努力了三年",
                "color": "blue",
            },
            {
                "start": 3.2,
                "end": 6.0,
                "text": "三年的时间，他才成为一个辅导老师。",
                "keywords": [{"text": "辅导老师", "color": "yellow"}],
            },
            {
                "start": 6.0,
                "end": 8.0,
                "text": "但是他没有放弃，最后拿到了结果。",
                "keyword": "没有放弃",
                "color": "red",
            },
        ]
    }


def write_transcript(directory: Path, data: dict | None = None) -> Path:
    path = directory / "transcript.json"
    path.write_text(
        json.dumps(data or sample_transcript(), ensure_ascii=False),
        encoding="utf-8",
    )
    return path


class RecordingBackend:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def create_project(self, payload: dict):
        self.calls.append(("create_project", payload))
        return {"project_name": payload["name"]}

    def add_video(self, payload: dict):
        self.calls.append(("add_video", payload))
        return payload

    def add_audio(self, payload: dict):
        self.calls.append(("add_audio", payload))
        return payload

    def add_text(self, payload: dict):
        self.calls.append(("add_text", payload))
        return payload

    def save(self, payload: dict):
        self.calls.append(("save", payload))
        return {"project_name": payload["project_name"], "operations": []}


class KeywordCaptionsTests(unittest.TestCase):
    def build_sample_timeline(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript = write_transcript(Path(temp_dir))
            captions = load_keyword_captions(transcript, 10.0)
        return build_keyword_captions_timeline(
            source="source.mp4",
            captions=captions,
            duration=10.0,
        ), captions

    def test_transcript_builds_separate_body_and_emphasis_tracks(self) -> None:
        timeline, captions = self.build_sample_timeline()

        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "正文", "强调词"],
        )
        self.assertEqual(
            [track.role for track in timeline.tracks],
            ["source", "body", "emphasis"],
        )

        body_track, emphasis_track = timeline.tracks[1], timeline.tracks[2]
        self.assertEqual(
            [clip.text for clip in body_track.clips],
            [
                "有一位老师，整整努力了三年。",
                "三年的时间，他才成为一个辅导老师。",
                "但是他没有放弃，最后拿到了结果。",
            ],
        )
        self.assertEqual(
            [clip.text for clip in emphasis_track.clips],
            ["整整努力了三年", "辅导老师", "没有放弃"],
        )

        for clip in body_track.clips:
            self.assertEqual(clip.style.font, "烟波宋")
            self.assertEqual(clip.style.size, 12.0)
            self.assertEqual(clip.style.color.value, "#FFFFFF")
            self.assertEqual(clip.style.stroke.color.value, "#000000")
            self.assertEqual(clip.style.transform_y, -0.82)

        expected_colors = {"blue": "#4DA3FF", "yellow": "#FFD400", "red": "#FF5A4A"}
        for clip, caption in zip(emphasis_track.clips, captions):
            self.assertEqual(clip.style.font, "烟波宋")
            self.assertEqual(clip.style.size, 14.0)
            self.assertEqual(
                clip.style.color.value,
                expected_colors[caption.color_role],
            )
            self.assertEqual(clip.style.transform_y, -0.58)
            self.assertIsNone(clip.style.animation)
            self.assertEqual(clip.metadata["body_cue_id"], f"body:{caption.id}")
            self.assertEqual(clip.metadata["keyword_source"], "explicit")

    def test_keyword_count_matches_body_count_and_times_align(self) -> None:
        timeline, captions = self.build_sample_timeline()
        body_track, emphasis_track = timeline.tracks[1], timeline.tracks[2]

        self.assertEqual(len(captions), 3)
        self.assertEqual(len(body_track.clips), len(emphasis_track.clips))
        self.assertEqual(
            keyword_captions_summary(captions)["keyword_count"],
            len(body_track.clips),
        )
        for body_clip, emphasis_clip in zip(body_track.clips, emphasis_track.clips):
            self.assertEqual(emphasis_clip.start, body_clip.start)
            self.assertEqual(emphasis_clip.end, body_clip.end)
            self.assertIn(emphasis_clip.text, body_clip.text)

    def test_tracks_do_not_overlap_and_validation_passes(self) -> None:
        timeline, _ = self.build_sample_timeline()
        for track in timeline.tracks:
            clips = sorted(track.clips, key=lambda item: item.start)
            for previous, current in zip(clips, clips[1:]):
                self.assertGreaterEqual(current.start, previous.end, track.name)

        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])

    def test_overlapping_transcript_segments_are_clamped_not_duplicated(self) -> None:
        raw = parse_transcript_data(
            {
                "segments": [
                    {"start": 0.0, "end": 2.0, "text": "第一句，重点在这里。"},
                    {"start": 1.0, "end": 3.0, "text": "第二句，继续往下说。"},
                ]
            },
            10.0,
        )
        self.assertEqual(raw[0].end, 2.0)
        self.assertEqual(raw[1].start, 2.0)

    def test_emphasis_colors_never_exceed_three(self) -> None:
        timeline, captions = self.build_sample_timeline()
        colors = {clip.style.color.value for clip in timeline.tracks[2].clips}
        self.assertEqual(len(colors), 3)
        self.assertLessEqual(
            len(keyword_captions_summary(captions)["colors_used"]),
            YANBO_THREE_COLOR.max_emphasis_colors,
        )

    def test_invalid_color_role_is_rejected(self) -> None:
        with self.assertRaises(KeywordCaptionInputError):
            KeywordCaption(
                id="1",
                text="正文里有紫色关键词",
                start=0.0,
                end=1.0,
                keyword="紫色关键词",
                color_role="purple",
            )

    def test_keyword_must_be_substring_of_body_text(self) -> None:
        with self.assertRaises(KeywordCaptionInputError) as context:
            KeywordCaption(
                id="1",
                text="正文里没有那个词。",
                start=0.0,
                end=1.0,
                keyword="凭空编造",
                color_role="blue",
            )
        self.assertIn("关键词", str(context.exception))

    def test_multiple_keywords_for_one_caption_are_rejected(self) -> None:
        with self.assertRaises(KeywordCaptionInputError):
            parse_transcript_data(
                {
                    "segments": [
                        {
                            "start": 0.0,
                            "end": 1.0,
                            "text": "一句正文里有两个关键词。",
                            "keywords": ["一句正文", "两个关键词"],
                        }
                    ]
                },
                10.0,
            )

    def test_auto_keywords_fill_every_caption_with_three_color_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript = write_transcript(
                Path(temp_dir),
                {
                    "segments": [
                        {"start": 0.0, "end": 2.0, "text": "有一位老师，整整努力了三年。"},
                        {"start": 2.0, "end": 4.0, "text": "三年的时间，他才成为一个辅导老师。"},
                        {"start": 4.0, "end": 6.0, "text": "但是项目最终失败了。"},
                    ]
                },
            )
            captions = load_keyword_captions(transcript, 10.0)

        self.assertEqual(len(captions), 3)
        for caption in captions:
            self.assertEqual(caption.keyword_source, "auto")
            self.assertIn(caption.keyword, caption.text)
            self.assertIn(caption.color_role, ("blue", "red", "yellow"))
        self.assertEqual(
            [caption.keyword for caption in captions],
            ["整整努力了三年", "他才成为一个辅导老师", "但是项目最终失败了"],
        )
        self.assertEqual(
            [caption.color_role for caption in captions],
            ["blue", "yellow", "red"],
        )
        summary = keyword_captions_summary(captions)
        self.assertEqual(summary["caption_count"], summary["keyword_count"])
        self.assertLessEqual(len(summary["colors_used"]), 3)

    def test_no_auto_keywords_requires_explicit_keyword(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            transcript = write_transcript(
                Path(temp_dir),
                {"segments": [{"start": 0.0, "end": 1.0, "text": "没有关键词的正文。"}]},
            )
            with self.assertRaises(KeywordCaptionInputError) as context:
                load_keyword_captions(transcript, 10.0, auto_keywords=False)
        self.assertIn("关键词", str(context.exception))

    def test_timed_script_parses_annotations_and_auto_keyword(self) -> None:
        content = "\n".join(
            [
                "# 带时间戳的口播稿",
                "[00:00-00:03] 有一位老师，整整努力了三年。 | 整整努力了三年=blue",
                "00:03-00:06 三年的时间，他才成为一个辅导老师。 | 辅导老师=yellow",
                "00:06-00:09 最后拿到了结果。",
            ]
        )
        raw = parse_script_text(content, 10.0)
        self.assertEqual(len(raw), 3)
        self.assertEqual(raw[0].keyword, "整整努力了三年")
        self.assertEqual(raw[0].color_role, "blue")
        self.assertEqual(raw[2].keyword, None)

        captions = load_keyword_captions_from_text(content, 10.0)
        self.assertEqual(captions[2].keyword_source, "auto")
        self.assertEqual(captions[2].keyword, "最后拿到了结果")

    def test_untimed_script_requires_transcript(self) -> None:
        with self.assertRaises(KeywordCaptionInputError) as context:
            parse_script_text(
                "有一句口播，没有时间戳。\n另一句也没有时间戳。",
                10.0,
            )
        message = str(context.exception)
        self.assertIn("时间戳", message)
        self.assertIn("转写", message)

    def test_keywords_file_uses_longest_match(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            transcript = write_transcript(
                root,
                {
                    "segments": [
                        {"start": 0.0, "end": 3.0, "text": "有一位老师，整整努力了三年。"},
                        {"start": 3.0, "end": 6.0, "text": "他后来成了辅导老师。"},
                    ]
                },
            )
            keyword_file = root / "keywords.txt"
            keyword_file.write_text(
                "三年\n整整努力了三年=blue\n辅导老师\n",
                encoding="utf-8",
            )
            captions = load_keyword_captions(
                transcript,
                10.0,
                keywords_path=keyword_file,
            )

        self.assertEqual(captions[0].keyword, "整整努力了三年")
        self.assertEqual(captions[0].color_role, "blue")
        self.assertEqual(captions[0].keyword_source, "keywords-file")
        self.assertEqual(captions[1].keyword, "辅导老师")
        self.assertEqual(captions[1].color_role, "yellow")
        self.assertEqual(captions[1].keyword_source, "keywords-file")

    def test_keyword_list_supports_json_and_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            json_path = root / "keywords.json"
            json_path.write_text(
                json.dumps(
                    [{"text": "整整努力了三年", "color": "蓝"}],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                load_keyword_list(json_path),
                (("整整努力了三年", "blue"),),
            )

    def test_extract_keyword_and_infer_color_heuristics(self) -> None:
        self.assertEqual(extract_keyword("有一位老师，整整努力了三年。"), "整整努力了三年")
        self.assertEqual(infer_color_role("整整努力了三年"), "blue")
        self.assertEqual(infer_color_role("但是失败了"), "red")
        self.assertEqual(infer_color_role("辅导老师"), "yellow")

    def test_plan_is_understood_by_backend_protocol(self) -> None:
        timeline, captions = self.build_sample_timeline()
        plan = to_jianying_plan(timeline, project_name="关键词字幕测试")
        backend = RecordingBackend()
        result = execute_jianying_plan(plan, backend)

        kinds = [kind for kind, _ in backend.calls]
        self.assertEqual(kinds[0], "create_project")
        self.assertEqual(kinds[1], "add_video")
        self.assertEqual(kinds[-1], "save")
        self.assertEqual(kinds.count("add_text"), len(captions) * 2)
        self.assertIn("saved", result)

        text_payloads = [
            payload for kind, payload in backend.calls if kind == "add_text"
        ]
        body_payloads = [p for p in text_payloads if p["track_name"] == "正文"]
        emphasis_payloads = [p for p in text_payloads if p["track_name"] == "强调词"]
        self.assertEqual(len(body_payloads), len(captions))
        self.assertEqual(len(emphasis_payloads), len(captions))
        for payload in text_payloads:
            for key in ("track_name", "track_role", "text", "start_time_us", "duration_us", "style"):
                self.assertIn(key, payload)
            self.assertGreater(payload["duration_us"], 0)
        self.assertEqual(
            {payload["track_role"] for payload in body_payloads},
            {"body"},
        )
        self.assertEqual(
            {payload["track_role"] for payload in emphasis_payloads},
            {"emphasis"},
        )

    def test_dry_run_cli_outputs_plan_and_report_without_writing(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"not-a-real-video")
            transcript = write_transcript(root)
            drafts_root = root / "drafts"
            report_path = root / "report" / "keyword_captions.json"

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--transcript",
                        str(transcript),
                        "--drafts-root",
                        str(drafts_root),
                        "--project-name",
                        "关键词字幕测试",
                        "--duration",
                        "10",
                        "--report",
                        str(report_path),
                        "--dry-run",
                    ]
                )

            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["mode"], "dry-run")
            self.assertEqual(payload["tracks"], ["原视频", "正文", "强调词"])
            self.assertEqual(payload["caption_count"], 3)
            self.assertEqual(payload["keyword_count"], 3)
            self.assertEqual(payload["colors_used"], ["blue", "red", "yellow"])
            self.assertTrue(payload["validation"]["ok"])
            self.assertFalse(drafts_root.exists())

            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["mode"], "dry-run")
            self.assertIn("timeline", report)
            self.assertIn("plan", report)
            self.assertIn("validation", report)
            operation_kinds = [op["kind"] for op in report["plan"]["operations"]]
            self.assertEqual(operation_kinds.count("add_text"), 6)
            self.assertEqual(operation_kinds[-1], "save")

    def test_long_segment_is_auto_split_with_proportional_timing(self) -> None:
        raw = parse_transcript_data(
            {
                "segments": [
                    {
                        "id": "seg1",
                        "start": 0.0,
                        "end": 4.0,
                        "text": "有一位老师，整整努力了三年。后来他成功了，成了辅导老师。",
                        "keyword": "成了辅导老师",
                        "color": "yellow",
                    }
                ]
            },
            10.0,
            max_chars=10,
        )
        self.assertEqual(
            [cue.text for cue in raw],
            ["有一位老师，", "整整努力了三年。", "后来他成功了，", "成了辅导老师。"],
        )
        self.assertEqual(
            [cue.id for cue in raw],
            ["seg1.1", "seg1.2", "seg1.3", "seg1.4"],
        )
        # 时间按字符占比分配：6/8/7/7 字共 28 字，总时长 4 秒。
        self.assertAlmostEqual(raw[0].start, 0.0)
        self.assertAlmostEqual(raw[0].end, round(4.0 * 6 / 28, 3))
        self.assertAlmostEqual(raw[1].end, round(4.0 * 14 / 28, 3))
        self.assertAlmostEqual(raw[2].end, round(4.0 * 21 / 28, 3))
        self.assertAlmostEqual(raw[3].end, 4.0)
        for previous, current in zip(raw, raw[1:]):
            self.assertEqual(previous.end, current.start)
        self.assertEqual("".join(cue.text for cue in raw), "有一位老师，整整努力了三年。后来他成功了，成了辅导老师。")

        # 关键词只保留在包含它的分句上，其余分句回退到自动提取。
        self.assertEqual([cue.keyword for cue in raw], [None, None, None, "成了辅导老师"])
        self.assertEqual(raw[3].color_role, "yellow")
        self.assertIsNone(raw[0].color_role)

        captions = load_keyword_captions_from_data(
            {
                "segments": [
                    {
                        "id": "seg1",
                        "start": 0.0,
                        "end": 4.0,
                        "text": "有一位老师，整整努力了三年。后来他成功了，成了辅导老师。",
                        "keyword": "成了辅导老师",
                        "color": "yellow",
                    }
                ]
            },
            10.0,
            max_chars=10,
        )
        self.assertEqual(len(captions), 4)
        self.assertEqual(
            [caption.keyword_source for caption in captions],
            ["auto", "auto", "auto", "explicit"],
        )
        for caption in captions:
            self.assertIn(caption.keyword, caption.text)
            self.assertIn(caption.color_role, ("blue", "red", "yellow"))
        timeline = build_keyword_captions_timeline(
            source="source.mp4",
            captions=captions,
            duration=10.0,
        )
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_max_chars_zero_disables_auto_split(self) -> None:
        raw = parse_transcript_data(
            {
                "segments": [
                    {
                        "start": 0.0,
                        "end": 4.0,
                        "text": "有一位老师，整整努力了三年。后来他成功了，成了辅导老师。",
                    }
                ]
            },
            10.0,
            max_chars=0,
        )
        self.assertEqual(len(raw), 1)
        self.assertEqual(raw[0].id, "1")
        self.assertEqual(raw[0].end, 4.0)

    def test_timed_script_supports_auto_split(self) -> None:
        content = (
            "[00:00-00:04] 有一位老师，整整努力了三年。后来他成功了，成了辅导老师。 "
            "| 成了辅导老师=yellow\n"
        )
        raw = parse_script_text(content, 10.0, max_chars=10)
        self.assertEqual(len(raw), 4)
        self.assertEqual(raw[3].keyword, "成了辅导老师")
        self.assertEqual(raw[0].id, "s1.1")
        self.assertEqual(raw[3].id, "s1.4")

    def test_semantic_classification_maps_to_three_colors(self) -> None:
        cases = {
            "整整努力了三年": ("number", "blue"),
            "拿到了结果": ("result", "blue"),
            "但是失败了": ("conflict", "red"),
            "崩溃大哭": ("emotion", "red"),
            "辅导老师": ("entity", "yellow"),
            "《剪映》": ("entity", "yellow"),
            "AI剪辑": ("entity", "yellow"),
            "每天坚持学习": ("topic", "yellow"),
        }
        for keyword, expected in cases.items():
            with self.subTest(keyword=keyword):
                self.assertEqual(classify_keyword(keyword), expected)
                self.assertEqual(infer_color_role(keyword), expected[1])

    def test_extract_keyword_prefers_semantic_clauses(self) -> None:
        self.assertEqual(
            extract_keyword("我跟你讲，这件事让我赚到了三万块。"),
            "这件事让我赚到了三万块",
        )
        self.assertEqual(
            extract_keyword("很多方法，但是真正有效的是这个。"),
            "但是真正有效的是这个",
        )

    def test_cli_max_chars_splits_captions_in_dry_run(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"not-a-real-video")
            transcript = write_transcript(
                root,
                {
                    "segments": [
                        {
                            "start": 0.0,
                            "end": 4.0,
                            "text": "有一位老师，整整努力了三年。后来他成功了，成了辅导老师。",
                        }
                    ]
                },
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
                        "关键词字幕测试",
                        "--duration",
                        "10",
                        "--max-chars",
                        "10",
                        "--report",
                        str(report_path),
                        "--dry-run",
                    ]
                )

            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["caption_count"], 4)
            self.assertEqual(payload["keyword_count"], 4)
            self.assertTrue(payload["validation"]["ok"])
            for entry in payload["keywords"]:
                self.assertIn("semantic_category", entry)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["max_chars"], 10)
            self.assertEqual(len(report["summary"]["captions"]), 4)
            self.assertTrue(report["summary"]["semantic_categories"])

    def test_cli_rejects_missing_transcript_and_script(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"not-a-real-video")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as context:
                    run_module.main(
                        [
                            "--source",
                            str(source),
                            "--drafts-root",
                            str(root / "drafts"),
                            "--project-name",
                            "关键词字幕测试",
                            "--duration",
                            "10",
                            "--dry-run",
                        ]
                    )
            self.assertEqual(context.exception.code, 2)
            self.assertIn("转写", stderr.getvalue())

    def test_cli_reports_untimed_script_clearly(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"not-a-real-video")
            script = root / "script.txt"
            script.write_text("只有纯口播稿，没有时间戳。\n", encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stdout(io.StringIO()):
                with redirect_stderr(stderr):
                    code = run_module.main(
                        [
                            "--source",
                            str(source),
                            "--script",
                            str(script),
                            "--drafts-root",
                            str(root / "drafts"),
                            "--project-name",
                            "关键词字幕测试",
                            "--duration",
                            "10",
                            "--dry-run",
                        ]
                    )
            self.assertEqual(code, 2)
            self.assertIn("转写", stderr.getvalue())

    def test_plan_is_written_by_local_backend(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, duration=1.0):
                self.skipTest("需要 ffmpeg 才能生成测试视频")
            transcript = write_transcript(
                root,
                {
                    "segments": [
                        {
                            "start": 0.0,
                            "end": 0.4,
                            "text": "第一句，重点在这里。",
                            "keyword": "重点在这里",
                            "color": "blue",
                        },
                        {
                            "start": 0.5,
                            "end": 0.9,
                            "text": "第二句，继续往下说。",
                            "keyword": "继续往下说",
                            "color": "yellow",
                        },
                    ]
                },
            )
            captions = load_keyword_captions(transcript, 0.9)
            timeline = build_keyword_captions_timeline(
                source=str(source),
                captions=captions,
                duration=0.9,
                canvas=Canvas(1080, 1440, 30),
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(
                drafts_root,
                process_checker=lambda: False,
            )
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="关键词字幕测试草稿"),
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
            body_track, emphasis_track = content["tracks"][1], content["tracks"][2]
            self.assertEqual(len(body_track["segments"]), 2)
            self.assertEqual(len(emphasis_track["segments"]), 2)
            self.assertEqual(len(content["materials"]["texts"]), 4)
            self.assertAlmostEqual(
                body_track["segments"][0]["clip"]["transform"]["y"],
                -0.82,
                places=4,
            )
            self.assertAlmostEqual(
                emphasis_track["segments"][0]["clip"]["transform"]["y"],
                -0.58,
                places=4,
            )


def load_keyword_captions_from_data(data: dict, duration: float, **kwargs):
    with tempfile.TemporaryDirectory() as temp_dir:
        path = write_transcript(Path(temp_dir), data)
        return load_keyword_captions(path, duration, **kwargs)


def load_keyword_captions_from_text(content: str, duration: float):
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "script.txt"
        path.write_text(content, encoding="utf-8")
        return load_keyword_captions(path, duration)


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
            f"color=c=0x334155:s=360x480:d={duration}:r=30",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


if __name__ == "__main__":
    unittest.main()
