import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
import wave
import math
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from ai_jianji import (
    Canvas,
    LocalJianyingBackend,
    MediaClip,
    PauseTighteningError,
    TimelineValidator,
    build_pause_tightening_timeline,
    detect_silences,
    execute_jianying_plan,
    is_filler_only,
    load_pause_plan,
    normalize_text,
    pause_tightening_summary,
    plan_from_audio,
    plan_from_silences,
    plan_from_transcript,
    to_jianying_plan,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
RUN_SCRIPT = REPO_ROOT / "skills" / "pause-tightening" / "scripts" / "run.py"


def load_run_module():
    spec = importlib.util.spec_from_file_location("pause_tightening_run", RUN_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_sample_video(path: Path, duration: float = 4.0) -> bool:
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


def make_silence_tone_video(path: Path, workdir: Path) -> bool:
    """生成 3 秒视频：0-1s 静音、1-2s 440Hz 音调、2-3s 静音。"""
    if not shutil.which("ffmpeg"):
        return False
    audio_path = workdir / "tone.wav"
    sample_rate = 16000
    frames = bytearray()
    for index in range(sample_rate * 3):
        second = index / sample_rate
        if 1.0 <= second < 2.0:
            value = int(0.6 * 32767 * math.sin(2 * math.pi * 440 * second))
        else:
            value = 0
        frames += int(value).to_bytes(2, byteorder="little", signed=True)
    with wave.open(str(audio_path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(bytes(frames))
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
            "color=c=0x334155:s=360x480:d=3:r=30",
            "-i",
            str(audio_path),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "pcm_s16le",
            "-shortest",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


def write_transcript(directory: Path, data: dict) -> Path:
    path = directory / "transcript.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


class PauseTighteningTests(unittest.TestCase):
    def sample_transcript(self) -> dict:
        return {
            "segments": [
                {"id": "s1", "start": 0.0, "end": 2.0, "text": "第一句口播。"},
                {"id": "s2", "start": 2.5, "end": 4.0, "text": "第二句口播。"},
                {"id": "s3", "start": 5.5, "end": 7.0, "text": "第三句口播。"},
            ]
        }

    def test_transcript_plan_trims_pauses_and_remaps_captions(self) -> None:
        plan = plan_from_transcript(
            "source.mp4",
            7.5,
            self.sample_transcript(),
        )

        self.assertEqual(plan.keep_pause, 0.2)
        self.assertEqual([cut.reason for cut in plan.cuts], ["breath", "pause", "breath"])
        self.assertEqual(
            [(cut.start, cut.end) for cut in plan.cuts],
            [(2.1, 2.4), (4.1, 5.4), (7.2, 7.5)],
        )
        self.assertEqual(
            [(keep.start, keep.end, keep.timeline_start) for keep in plan.keep_ranges],
            [(0.0, 2.1, 0.0), (2.4, 4.1, 2.1), (5.4, 7.2, 3.8)],
        )
        self.assertEqual(plan.total_duration, 5.6)
        self.assertEqual(plan.removed_duration, 1.9)
        self.assertEqual(
            [(cue.id, cue.text, cue.start, cue.end) for cue in plan.cues],
            [
                ("s1", "第一句口播。", 0.0, 2.0),
                ("s2", "第二句口播。", 2.2, 3.7),
                ("s3", "第三句口播。", 3.9, 5.4),
            ],
        )
        # 每处停顿都保留了 keep_pause 秒，不吞字。
        self.assertAlmostEqual(plan.keep_ranges[0].end - plan.cues[0].end, 0.1)
        self.assertAlmostEqual(plan.cues[1].start - plan.keep_ranges[1].timeline_start, 0.1)
        self.assertAlmostEqual(
            plan.keep_ranges[1].end - plan.cues[1].end, 0.4
        )  # 停顿 0.5s 保留 0.2s：前 0.1s 后 0.4s（到下一段开头 0.1s + 0.1s 余量）

        summary = pause_tightening_summary(plan)
        self.assertEqual(summary["cut_count"], 3)
        self.assertEqual(summary["cuts_by_reason"], {"breath": 2, "pause": 1})
        self.assertEqual(summary["tightened_duration_seconds"], 5.6)
        self.assertEqual(summary["caption_count"], 3)

    def test_filler_and_repeat_start_segments_are_removed(self) -> None:
        transcript = {
            "segments": [
                {"id": "a", "start": 0.0, "end": 0.4, "text": "嗯，那个。"},
                {"id": "b", "start": 0.5, "end": 0.9, "text": "今天我们"},
                {"id": "c", "start": 1.0, "end": 2.4, "text": "今天我们来讲剪映。"},
                {"id": "d", "start": 2.5, "end": 3.5, "text": "第二句话。"},
            ]
        }
        plan = plan_from_transcript("source.mp4", 4.0, transcript)

        reasons = [cut.reason for cut in plan.cuts]
        self.assertIn("filler", reasons)
        self.assertIn("repeat_start", reasons)
        filler_cut = next(cut for cut in plan.cuts if cut.reason == "filler")
        repeat_cut = next(cut for cut in plan.cuts if cut.reason == "repeat_start")
        self.assertEqual(filler_cut.text, "嗯，那个。")
        self.assertEqual(repeat_cut.text, "今天我们")
        self.assertEqual(
            [(cue.id, cue.text) for cue in plan.cues],
            [("c", "今天我们来讲剪映。"), ("d", "第二句话。")],
        )
        self.assertEqual([(keep.start, keep.end) for keep in plan.keep_ranges], [(0.9, 3.7)])
        self.assertEqual(plan.total_duration, 2.8)
        self.assertEqual(plan.removed_duration, 1.2)
        # 保留下来的文字没有被改动，也没有被吞掉。
        self.assertNotIn("今天我们来讲剪映。", [cut.text for cut in plan.cuts])
        self.assertNotIn("第二句话。", [cut.text for cut in plan.cuts])
        self.assertEqual(
            [(cue.start, cue.end) for cue in plan.cues],
            [(0.1, 1.5), (1.6, 2.6)],
        )

    def test_filler_detection_does_not_cut_real_content(self) -> None:
        self.assertTrue(is_filler_only("嗯，那个，就是。"))
        self.assertTrue(is_filler_only("然后。"))
        self.assertFalse(is_filler_only("这个很重要。"))
        self.assertFalse(is_filler_only("然后我们开始剪辑。"))
        self.assertFalse(is_filler_only("。。。"))
        self.assertEqual(normalize_text("我们，开始！"), "我们开始")

    def test_audio_silences_plan_keeps_natural_pause(self) -> None:
        plan = plan_from_silences(
            "source.mp4",
            6.0,
            [(0.0, 1.2), (3.0, 4.0), (5.5, 6.0), (1.4, 1.5)],
        )

        self.assertEqual([cut.reason for cut in plan.cuts], ["pause", "breath", "breath"])
        self.assertEqual(
            [(cut.start, cut.end) for cut in plan.cuts],
            [(0.0, 1.0), (3.1, 3.9), (5.7, 6.0)],
        )
        self.assertEqual(
            [(keep.start, keep.end, keep.timeline_start) for keep in plan.keep_ranges],
            [(1.0, 3.1, 0.0), (3.9, 5.7, 2.1)],
        )
        self.assertEqual(plan.total_duration, 3.9)
        self.assertEqual(plan.cues, ())

    def test_detects_silences_with_local_ffmpeg(self) -> None:
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成带音频测试视频")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            video = root / "silence_tone.mov"
            if not make_silence_tone_video(video, root):
                self.skipTest("ffmpeg 生成测试视频失败")

            silences = detect_silences(video, 3.0)
            self.assertTrue(
                any(start <= 0.1 and 0.8 <= end <= 1.15 for start, end in silences),
                silences,
            )
            self.assertTrue(
                any(1.85 <= start <= 2.15 and end >= 2.85 for start, end in silences),
                silences,
            )

            plan = plan_from_audio(video, 3.0)
            self.assertGreaterEqual(len(plan.cuts), 1)
            self.assertLess(plan.total_duration, 2.2)
            self.assertGreater(plan.total_duration, 0.8)
            report = TimelineValidator().validate(
                build_pause_tightening_timeline(plan)
            )
            self.assertTrue(report.ok, report.to_dict())

    def test_plan_round_trip_and_source_range_serialization(self) -> None:
        plan = plan_from_transcript("source.mp4", 7.5, self.sample_transcript())
        restored = load_pause_plan_from_dict(plan.to_dict())
        self.assertEqual(restored.to_dict(), plan.to_dict())

        timeline = build_pause_tightening_timeline(plan, include_captions=False)
        self.assertEqual([track.name for track in timeline.tracks], ["原视频"])
        clips = timeline.tracks[0].clips
        self.assertEqual(
            [(clip.start, clip.duration, clip.source_start) for clip in clips],
            [(0.0, 2.1, 0.0), (2.1, 1.7, 2.4), (3.8, 1.8, 5.4)],
        )
        self.assertEqual(clips[1].to_dict()["source_start"], 2.4)

        payload = to_jianying_plan(timeline, project_name="停顿收紧测试").to_dict()
        add_videos = [
            operation["payload"]
            for operation in payload["operations"]
            if operation["kind"] == "add_video"
        ]
        self.assertEqual(
            [item["source_start_time_us"] for item in add_videos],
            [0, 2_400_000, 5_400_000],
        )
        self.assertEqual(
            [item["duration_us"] for item in add_videos],
            [2_100_000, 1_700_000, 1_800_000],
        )
        with self.assertRaises(ValueError):
            MediaClip(id="bad", src="source.mp4", source_start=-1.0)

    def test_timeline_with_captions_passes_validator(self) -> None:
        plan = plan_from_transcript("source.mp4", 7.5, self.sample_transcript())
        timeline = build_pause_tightening_timeline(plan)
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "口播字幕"],
        )
        self.assertEqual(timeline.duration, 5.6)
        caption_track = timeline.tracks[1]
        self.assertEqual(len(caption_track.clips), 3)
        self.assertEqual(caption_track.clips[0].style.font, "烟波宋")
        self.assertEqual(caption_track.clips[0].style.transform_y, -0.82)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())
        self.assertEqual(report.errors, [])

    def test_plan_rejects_keep_pause_and_breath_max_conflicts(self) -> None:
        with self.assertRaises(PauseTighteningError):
            plan_from_transcript(
                "source.mp4",
                7.5,
                self.sample_transcript(),
                keep_pause=-0.1,
            )
        with self.assertRaises(PauseTighteningError):
            plan_from_transcript(
                "source.mp4",
                7.5,
                self.sample_transcript(),
                keep_pause=0.5,
                breath_max=0.3,
            )

    def test_cli_dry_run_outputs_cut_list_and_source_range_plan(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            source.write_bytes(b"not-a-real-video")
            transcript = write_transcript(root, self.sample_transcript())
            report_path = root / "plan_report.json"
            drafts_root = root / "drafts"

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--transcript",
                        str(transcript),
                        "--project-name",
                        "停顿收紧测试",
                        "--duration",
                        "7.5",
                        "--report",
                        str(report_path),
                        "--dry-run",
                    ]
                )

            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["mode"], "dry-run")
            self.assertEqual(payload["source_duration_seconds"], 7.5)
            self.assertEqual(payload["tightened_duration_seconds"], 5.6)
            self.assertEqual(payload["removed_seconds"], 1.9)
            self.assertEqual(payload["cut_count"], 3)
            self.assertEqual(payload["cuts_by_reason"], {"breath": 2, "pause": 1})
            self.assertEqual(payload["keep_range_count"], 3)
            self.assertEqual(payload["caption_count"], 3)
            self.assertEqual(payload["tracks"], ["原视频", "口播字幕"])
            self.assertTrue(payload["validation"]["ok"])
            self.assertFalse(drafts_root.exists())

            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertIn("plan", report)
            self.assertIn("timeline", report)
            self.assertIn("jianying_plan", report)
            self.assertIn("validation", report)
            self.assertEqual(report["plan"]["total_duration"], 5.6)
            operation_kinds = [
                operation["kind"]
                for operation in report["jianying_plan"]["operations"]
            ]
            self.assertEqual(operation_kinds.count("add_video"), 3)
            self.assertEqual(operation_kinds.count("add_text"), 3)
            self.assertEqual(operation_kinds[-1], "save")

            plan = load_pause_plan(report_path)
            self.assertEqual(plan.total_duration, 5.6)

    def test_cli_rejects_plan_with_mismatched_source(self) -> None:
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_a = root / "a.mp4"
            source_b = root / "b.mp4"
            source_a.write_bytes(b"a")
            source_b.write_bytes(b"b")
            plan = plan_from_transcript(source_a, 7.5, self.sample_transcript())
            plan_path = root / "plan.json"
            plan_path.write_text(
                json.dumps(plan.to_dict(), ensure_ascii=False),
                encoding="utf-8",
            )
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = run_module.main(
                    [
                        "--source",
                        str(source_b),
                        "--plan",
                        str(plan_path),
                        "--project-name",
                        "停顿收紧测试",
                        "--dry-run",
                    ]
                )
            self.assertEqual(code, 2)
            self.assertIn("不一致", stderr.getvalue())

    def test_real_draft_structure_uses_native_source_ranges(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, duration=4.0):
                self.skipTest("ffmpeg 生成测试视频失败")

            transcript = {
                "segments": [
                    {"id": "s1", "start": 0.0, "end": 1.0, "text": "第一句话。"},
                    {"id": "s2", "start": 2.0, "end": 3.0, "text": "第二句话。"},
                ]
            }
            plan = plan_from_transcript(source, 4.0, transcript)
            timeline = build_pause_tightening_timeline(
                plan,
                canvas=Canvas(1080, 1920, 30),
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(
                drafts_root,
                process_checker=lambda: False,
            )
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="停顿收紧测试草稿"),
                backend,
            )["saved"]

            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "口播字幕"],
            )
            video_track, caption_track = content["tracks"][0], content["tracks"][1]
            self.assertEqual(len(video_track["segments"]), 2)
            first, second = video_track["segments"]
            self.assertEqual(first["source_timerange"]["start"], 0)
            self.assertEqual(first["source_timerange"]["duration"], 1_100_000)
            self.assertEqual(first["target_timerange"]["start"], 0)
            self.assertEqual(second["source_timerange"]["start"], 1_900_000)
            self.assertEqual(second["source_timerange"]["duration"], 1_300_000)
            self.assertEqual(second["target_timerange"]["start"], 1_100_000)
            # 多段切分直接引用同一原始素材，不生成预裁代理文件。
            materials = content["materials"]["videos"]
            self.assertEqual(len(materials), 2)
            for material in materials:
                self.assertEqual(
                    Path(material["path"]).resolve(),
                    source.resolve(),
                )

            self.assertEqual(len(caption_track["segments"]), 2)
            self.assertEqual(
                caption_track["segments"][0]["target_timerange"]["start"], 0
            )
            self.assertEqual(
                caption_track["segments"][1]["target_timerange"]["start"], 1_200_000
            )
            self.assertEqual(
                caption_track["segments"][1]["target_timerange"]["duration"],
                1_000_000,
            )
            self.assertEqual(content["duration"], 2_400_000)

    def test_cli_writes_from_reviewed_plan(self) -> None:
        try:
            import pyJianYingDraft  # noqa: F401
        except ImportError:
            self.skipTest("未安装 pyJianYingDraft，跳过本地草稿集成测试")
        if not shutil.which("ffmpeg"):
            self.skipTest("需要 ffmpeg 才能生成测试视频")
        run_module = load_run_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source.mp4"
            if not make_sample_video(source, duration=4.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            transcript = write_transcript(
                root,
                {
                    "segments": [
                        {"id": "s1", "start": 0.0, "end": 1.0, "text": "第一句话。"},
                        {"id": "s2", "start": 2.0, "end": 3.0, "text": "第二句话。"},
                    ]
                },
            )
            report_path = root / "plan_report.json"
            drafts_root = root / "drafts"
            with redirect_stdout(io.StringIO()):
                dry_code = run_module.main(
                    [
                        "--source",
                        str(source),
                        "--transcript",
                        str(transcript),
                        "--project-name",
                        "停顿收紧测试草稿",
                        "--report",
                        str(report_path),
                        "--dry-run",
                    ]
                )
            self.assertEqual(dry_code, 0)
            self.assertFalse(drafts_root.exists())
            drafts_root.mkdir()

            stdout = io.StringIO()
            with mock.patch(
                "ai_jianji.jianying_local.is_jianying_process_running",
                return_value=False,
            ):
                with redirect_stdout(stdout):
                    write_code = run_module.main(
                        [
                            "--source",
                            str(source),
                            "--plan",
                            str(report_path),
                            "--drafts-root",
                            str(drafts_root),
                            "--project-name",
                            "停顿收紧测试草稿",
                        ]
                    )
            self.assertEqual(write_code, 0)
            saved = json.loads(stdout.getvalue())
            draft_path = Path(saved["draft_path"])
            self.assertTrue((draft_path / "draft_content.json").is_file())
            self.assertEqual(saved["duration_us"], 2_400_000)
            operations = saved["operations"]
            video_ops = [op for op in operations if op["kind"] == "add_video"]
            self.assertEqual(len(video_ops), 2)
            self.assertEqual(
                [op["source_start_us"] for op in video_ops],
                [0, 1_900_000],
            )
            self.assertEqual(
                len([op for op in operations if op["kind"] == "add_text"]),
                2,
            )


def load_pause_plan_from_dict(data: dict):
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "plan.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return load_pause_plan(path)


if __name__ == "__main__":
    unittest.main()
