import json
import unittest

from ai_jianji import (
    Canvas,
    Caption,
    Cue,
    KeywordCue,
    KeywordEmphasis,
    SafeZone,
    TimelineBuilder,
    TimelineValidator,
    Video,
)


class ComponentTests(unittest.TestCase):
    def test_build_yanbo_timeline(self) -> None:
        timeline = (
            TimelineBuilder(
                "测试时间线",
                Canvas(width=1080, height=1440, fps=30),
                safe_zone=SafeZone(),
            )
            .add(Video("source.mp4"))
            .add(Caption((Cue("b1", "第一句正文", 0.0, 1.5),)))
            .add(
                KeywordEmphasis(
                    (KeywordCue("k1", "第一句", 0.0, 1.5, "blue"),)
                )
            )
            .build(duration=3.0)
        )

        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())
        self.assertEqual([track.name for track in timeline.tracks], ["原视频", "正文", "强调词"])

        payload = json.loads(timeline.to_json())
        self.assertEqual(payload["schema_version"], "ai-jianji/timeline@1")
        self.assertEqual(payload["canvas"]["width"], 1080)
        self.assertEqual(payload["tracks"][1]["clips"][0]["text"], "第一句正文")
        self.assertEqual(payload["tracks"][2]["clips"][0]["role"], "emphasis")

    def test_unknown_keyword_color_role_is_rejected(self) -> None:
        component = KeywordEmphasis(
            (KeywordCue("k1", "关键词", 0.0, 1.0, "purple"),)
        )
        with self.assertRaises(ValueError):
            component.build()

    def test_video_passes_native_trim_speed_and_fade_fields(self) -> None:
        track = Video(
            "source.mp4",
            duration=2.0,
            source_start=1.5,
            speed=0.5,
            fade_in=0.2,
            fade_out=0.3,
        ).build()
        clip = track.clips[0]
        self.assertEqual(clip.source_start, 1.5)
        self.assertEqual(clip.speed, 0.5)
        self.assertEqual(clip.fade_in, 0.2)
        self.assertEqual(clip.fade_out, 0.3)


if __name__ == "__main__":
    unittest.main()
