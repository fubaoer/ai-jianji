import unittest

from ai_jianji import (
    Canvas,
    ClipTransform,
    SplitPane,
    SplitScreen,
    StackSplit,
    TimelineBuilder,
    TimelineValidator,
    VideoCrop,
    to_jianying_plan,
)


class SplitScreenTests(unittest.TestCase):
    def test_legacy_stack_split_builds_vertical_same_source(self) -> None:
        component = StackSplit.same_source_5x5(
            "source.mp4",
            duration=10.0,
            top_volume=1.0,
            bottom_volume=0.0,
        )
        timeline = (
            TimelineBuilder("上下分屏测试", Canvas(1080, 1920, 30))
            .add(component)
            .build(duration=10.0)
        )

        self.assertEqual(
            [track.name for track in timeline.tracks],
            ["下方人物-裁剪", "上方人物-裁剪"],
        )
        self.assertEqual(
            [track.role for track in timeline.tracks],
            ["split_bottom", "split_top"],
        )

        bottom_clip = timeline.tracks[0].clips[0]
        top_clip = timeline.tracks[1].clips[0]
        self.assertEqual(bottom_clip.transform.y, -0.5)
        self.assertEqual(top_clip.transform.y, 0.5)
        self.assertEqual(bottom_clip.volume, 0.0)
        self.assertEqual(top_clip.volume, 1.0)
        self.assertEqual(top_clip.crop.upper_left_y, 0.04)
        self.assertEqual(top_clip.crop.lower_left_y, 0.54)

        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_same_source_supports_left_right(self) -> None:
        component = SplitScreen.same_source_50_50(
            "source.mp4",
            direction="left-right",
            duration=10.0,
            first_volume=1.0,
            second_volume=0.0,
        )
        timeline = (
            TimelineBuilder("左右分屏测试", Canvas(1080, 1920, 30))
            .add(component)
            .build(duration=10.0)
        )

        self.assertEqual(
            [track.role for track in timeline.tracks],
            ["split_right", "split_left"],
        )
        right_clip = timeline.tracks[0].clips[0]
        left_clip = timeline.tracks[1].clips[0]
        self.assertEqual(right_clip.transform.x, 0.5)
        self.assertEqual(left_clip.transform.x, -0.5)
        self.assertEqual(right_clip.transform.y, 0.0)
        self.assertEqual(left_clip.transform.y, 0.0)
        self.assertEqual(left_clip.crop.upper_left_x, 0.25)
        self.assertEqual(left_clip.crop.upper_right_x, 0.75)

    def test_builds_two_independent_media_sources(self) -> None:
        crop = VideoCrop.vertical(top=0.04, bottom=0.54)
        component = SplitScreen(
            direction="top-bottom",
            first=SplitPane(
                src="top.mp4",
                track_name="上方视频",
                clip_id="top",
                crop=crop,
                transform=ClipTransform(y=0.5),
                volume=1.0,
                duration=10.0,
            ),
            second=SplitPane(
                src="bottom.png",
                track_name="下方图片",
                clip_id="bottom",
                crop=crop,
                transform=ClipTransform(y=-0.5),
                volume=0.0,
                duration=10.0,
            ),
        )
        timeline = (
            TimelineBuilder("视频图片分屏", Canvas(1080, 1920, 30))
            .add(component)
            .build(duration=10.0)
        )

        self.assertEqual(timeline.tracks[0].clips[0].src, "bottom.png")
        self.assertEqual(timeline.tracks[1].clips[0].src, "top.mp4")
        plan = to_jianying_plan(
            timeline,
            project_name="视频图片分屏",
            overwrite=True,
        )
        operations = [
            operation
            for operation in plan.operations
            if operation.kind == "add_video"
        ]
        self.assertEqual(len(operations), 2)
        self.assertEqual(operations[0].payload["src"], "bottom.png")
        self.assertEqual(operations[1].payload["src"], "top.mp4")
        self.assertEqual(operations[0].payload["volume"], 0.0)
        self.assertEqual(operations[1].payload["volume"], 1.0)
        self.assertTrue(plan.operations[0].payload["overwrite"])

    def test_rejects_invalid_crop_and_ratio(self) -> None:
        with self.assertRaises(ValueError):
            VideoCrop.vertical(top=0.6, bottom=0.4)
        with self.assertRaises(ValueError):
            SplitScreen(
                first=SplitPane(
                    "a.mp4",
                    "a",
                    "a",
                    VideoCrop(),
                    ClipTransform(),
                ),
                second=SplitPane(
                    "b.mp4",
                    "b",
                    "b",
                    VideoCrop(),
                    ClipTransform(),
                ),
                ratio=(0.4, 0.6),
            )


if __name__ == "__main__":
    unittest.main()
