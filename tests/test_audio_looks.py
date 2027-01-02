import importlib.util
import io
import json
import math
import shutil
import subprocess
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path

from ai_jianji import (
    LocalJianyingBackend,
    TimelineValidator,
    build_bgm_sfx_timeline,
    build_color_preset_timeline,
    build_mask_shape_timeline,
    build_transition_timeline,
    duck_ranges_from_transcript,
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


def make_sample_video(path: Path, duration: float = 4.0, size: str = "360x640") -> bool:
    if not shutil.which("ffmpeg"):
        return False
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"color=c=0x334155:s={size}:d={duration}:r=30",
            "-pix_fmt", "yuv420p", str(path),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and path.is_file()


def make_wav(path: Path, seconds: float, frequency: float = 330.0) -> None:
    sample_rate = 16000
    frames = bytearray()
    for index in range(int(sample_rate * seconds)):
        value = int(0.3 * 32767 * math.sin(2 * math.pi * frequency * index / sample_rate))
        frames += value.to_bytes(2, "little", signed=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(bytes(frames))


def run_cli(module, args: list[str]) -> tuple[int, dict]:
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        code = module.main(args)
    return code, json.loads(stdout.getvalue()) if code == 0 else {}


class BgmSfxTests(unittest.TestCase):
    def test_builds_bgm_with_ducking_keyframes_and_sfx_tracks(self) -> None:
        timeline = build_bgm_sfx_timeline(
            "main.mp4",
            4.0,
            bgm="bgm.wav",
            bgm_volume=0.25,
            bgm_fade_in=0.5,
            bgm_fade_out=0.5,
            duck_ranges=[(1.0, 2.0)],
            duck_level=0.35,
            sfx=[
                {"src": "sfx1.wav", "start": 0.5, "duration": 1.0, "volume": 0.8},
                {"src": "sfx2.wav", "start": 3.0, "duration": 0.5, "volume": 0.6},
            ],
        )
        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["原视频", "背景音乐", "音效1", "音效2"],
        )
        self.assertEqual(
            [track.kind for track in timeline.tracks],
            ["video", "audio", "audio", "audio"],
        )
        base = timeline.tracks[0].clips[0]
        self.assertEqual((base.volume, base.start, base.duration), (1.0, 0.0, 4.0))
        bgm = timeline.tracks[1].clips[0]
        self.assertEqual(bgm.src, "bgm.wav")
        self.assertEqual((bgm.volume, bgm.fade_in, bgm.fade_out), (0.25, 0.5, 0.5))
        self.assertEqual(
            [(k.time_offset, k.value) for k in bgm.keyframes],
            [
                (0.0, 0.25),
                (0.85, 0.25),
                (1.0, 0.0875),
                (2.0, 0.0875),
                (2.15, 0.25),
                (4.0, 0.25),
            ],
        )
        self.assertTrue(timeline.metadata["ducking"])
        sfx1 = timeline.tracks[2].clips[0]
        self.assertEqual((sfx1.src, sfx1.start, sfx1.duration, sfx1.volume), ("sfx1.wav", 0.5, 1.0, 0.8))
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_duck_ranges_from_transcript(self) -> None:
        data = {
            "segments": [
                {"start": 0.0, "end": 1.0, "text": "第一句。"},
                {"start": 1.2, "end": 2.0, "text": "第二句。"},
            ]
        }
        self.assertEqual(duck_ranges_from_transcript(data, 4.0), ((0.0, 1.0), (1.2, 2.0)))

    def test_cli_dry_run_and_real_draft_audio_tracks(self) -> None:
        run_module = load_run_module("bgm-sfx")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            main = root / "main.mp4"
            bgm = root / "bgm.wav"
            sfx = root / "sfx.wav"
            main.write_bytes(b"x")
            make_wav(bgm, 4.0)
            make_wav(sfx, 1.0, 880.0)
            code, payload = run_cli(
                run_module,
                [
                    "--source", str(main),
                    "--bgm", str(bgm),
                    "--duck", "--duck-range", "1-2",
                    "--sfx", f"0.5|{sfx}|0.8",
                    "--project-name", "音频测试",
                    "--duration", "4",
                    "--dry-run",
                ],
            )
            self.assertEqual(code, 0)
            self.assertEqual(payload["tracks"], ["原视频", "背景音乐", "音效1"])
            self.assertTrue(payload["ducking"])
            self.assertEqual(payload["bgm_keyframe_count"], 6)
            self.assertEqual(payload["sfx_count"], 1)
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
            bgm = root / "bgm.wav"
            sfx = root / "sfx.wav"
            if not make_sample_video(main, 4.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            make_wav(bgm, 4.0)
            make_wav(sfx, 1.0, 880.0)
            timeline = build_bgm_sfx_timeline(
                str(main),
                4.0,
                bgm=str(bgm),
                bgm_volume=0.25,
                bgm_fade_in=0.5,
                bgm_fade_out=0.5,
                duck_ranges=[(1.0, 2.0)],
                sfx=[{"src": str(sfx), "start": 0.5, "duration": 1.0, "volume": 0.8}],
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="音频测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                [track["name"] for track in content["tracks"]],
                ["原视频", "背景音乐", "音效1"],
            )
            self.assertEqual(len(content["materials"]["audios"]), 2)
            self.assertEqual(len(content["materials"]["audio_fades"]), 1)
            bgm_track = next(track for track in content["tracks"] if track["name"] == "背景音乐")
            bgm_segment = bgm_track["segments"][0]
            self.assertEqual(bgm_segment["volume"], 0.25)
            groups = bgm_segment["common_keyframes"]
            self.assertEqual(groups[0]["property_type"], "KFTypeVolume")
            values = [item["values"][0] for item in groups[0]["keyframe_list"]]
            self.assertIn(0.0875, values)
            sfx_track = next(track for track in content["tracks"] if track["name"] == "音效1")
            self.assertEqual(sfx_track["segments"][0]["volume"], 0.8)
            audio_ops = [op for op in saved["operations"] if op["kind"] == "add_audio"]
            self.assertEqual(len(audio_ops), 2)
            self.assertEqual(len(audio_ops[0]["keyframes"]), 6)


class LooksTests(unittest.TestCase):
    def test_transition_builds_segments_with_native_transition(self) -> None:
        timeline = build_transition_timeline(
            "source.mp4",
            10.0,
            cuts=[2.0, 5.0],
            transition_type="dissolve",
            transition_duration=0.5,
        )
        clips = timeline.tracks[0].clips
        self.assertEqual(
            [(clip.start, clip.duration) for clip in clips],
            [(0.0, 2.0), (2.0, 3.0), (5.0, 5.0)],
        )
        self.assertEqual(clips[0].transition.type, "叠化")
        self.assertEqual(clips[0].transition.duration, 0.5)
        self.assertEqual(clips[1].transition.type, "叠化")
        self.assertIsNone(clips[2].transition)
        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())
        with self.assertRaises(ValueError):
            build_transition_timeline("source.mp4", 10.0, cuts=[])
        with self.assertRaises(ValueError):
            build_transition_timeline("source.mp4", 10.0, cuts=[12.0])

    def test_transition_cli_dry_run_and_real_draft(self) -> None:
        run_module = load_run_module("transition")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dummy = root / "dummy.mp4"
            dummy.write_bytes(b"x")
            code, payload = run_cli(
                run_module,
                [
                    "--source", str(dummy), "--cuts", "2,5",
                    "--type", "flash_white", "--transition-duration", "0.4",
                    "--project-name", "转场测试", "--duration", "10", "--dry-run",
                ],
            )
            self.assertEqual(code, 0)
            self.assertEqual(payload["transition_type"], "闪白")
            self.assertEqual(payload["segment_count"], 3)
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
            timeline = build_transition_timeline(
                str(source), 6.0, cuts=[2.0, 4.0], transition_type="dissolve"
            )
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
            saved = execute_jianying_plan(
                to_jianying_plan(timeline, project_name="转场测试"),
                backend,
            )["saved"]
            content = json.loads(
                (Path(saved["draft_path"]) / "draft_content.json").read_text(encoding="utf-8")
            )
            segments = content["tracks"][0]["segments"]
            self.assertEqual(len(segments), 3)
            self.assertEqual(len(content["materials"]["transitions"]), 2)
            video_ops = [op for op in saved["operations"] if op["kind"] == "add_video"]
            self.assertIsNotNone(video_ops[0]["transition"])
            self.assertIsNotNone(video_ops[1]["transition"])
            self.assertIsNone(video_ops[2]["transition"])

    def test_color_preset_and_mask_shape(self) -> None:
        timeline = build_color_preset_timeline("source.mp4", 10.0, preset="warm", intensity=55.0)
        clip = timeline.tracks[0].clips[0]
        self.assertEqual(clip.filter.type, "云暖")
        self.assertEqual(clip.filter.intensity, 55.0)
        self.assertEqual(timeline.metadata["preset"], "warm")
        self.assertTrue(TimelineValidator().validate(timeline).ok)
        with self.assertRaises(ValueError):
            build_color_preset_timeline("source.mp4", 10.0, preset="unknown")

        mask_timeline = build_mask_shape_timeline(
            "source.mp4", 10.0, mask_type="圆形", size=0.7, feather=10.0
        )
        masked = mask_timeline.tracks[0].clips[0]
        self.assertEqual(masked.mask.type, "圆形")
        self.assertEqual(masked.mask.size, 0.7)
        self.assertEqual(masked.mask.feather, 10.0)
        self.assertTrue(TimelineValidator().validate(mask_timeline).ok)
        with self.assertRaises(ValueError):
            build_mask_shape_timeline("source.mp4", 10.0, mask_type="圆形", rect_width=0.5)

    def test_color_and_mask_cli_and_real_drafts(self) -> None:
        color_module = load_run_module("color-preset")
        mask_module = load_run_module("mask-shape")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dummy = root / "dummy.mp4"
            dummy.write_bytes(b"x")
            code, payload = run_cli(
                color_module,
                ["--source", str(dummy), "--preset", "contrast", "--project-name", "调色测试", "--duration", "6", "--dry-run"],
            )
            self.assertEqual(code, 0)
            self.assertEqual(payload["filter_type"], "鲜明")
            self.assertTrue(payload["validation"]["ok"])
            code, payload = run_cli(
                mask_module,
                ["--source", str(dummy), "--mask-type", "线性", "--size", "0.5", "--rotation", "30", "--project-name", "蒙版测试", "--duration", "6", "--dry-run"],
            )
            self.assertEqual(code, 0)
            self.assertEqual(payload["mask_type"], "线性")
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
            if not make_sample_video(source, 3.0):
                self.skipTest("ffmpeg 生成测试视频失败")
            drafts_root = root / "drafts"
            drafts_root.mkdir()
            for name, timeline in (
                ("color", build_color_preset_timeline(str(source), 3.0, preset="warm")),
                ("mask", build_mask_shape_timeline(str(source), 3.0, mask_type="圆形", size=0.6)),
            ):
                backend = LocalJianyingBackend(drafts_root, process_checker=lambda: False)
                saved = execute_jianying_plan(
                    to_jianying_plan(timeline, project_name=f"{name}-测试"),
                    backend,
                )["saved"]
                content = json.loads(
                    (Path(saved["draft_path"]) / "draft_content.json").read_text(encoding="utf-8")
                )
                if name == "color":
                    video_ops = [op for op in saved["operations"] if op["kind"] == "add_video"]
                    self.assertEqual(video_ops[0]["filter"]["type"], "云暖")
                    self.assertIn("云暖", json.dumps(content, ensure_ascii=False))
                else:
                    masks = content["materials"]["masks"]
                    self.assertEqual(len(masks), 1)
                    self.assertEqual(masks[0]["name"], "圆形")
                    self.assertAlmostEqual(masks[0]["config"]["height"], 0.6, places=3)


if __name__ == "__main__":
    unittest.main()
