import unittest

from ai_jianji import (
    Canvas,
    StackSplit,
    TimelineBuilder,
    TimelineValidator,
    VideoCrop,
    to_jianying_plan,
)


class StackSplitTests(unittest.TestCase):
    def make_timeline(
        self,
        *,
        top_volume: float = 1.0,
        bottom_volume: float = 0.0,
    ):
        component = StackSplit.same_source_5x5(
            "source.mp4",
            duration=10.0,
            top_volume=top_volume,
            bottom_volume=bottom_volume,
        )
        timeline = (
            TimelineBuilder("上下分屏测试", Canvas(1080, 1920, 30))
            .add(component)
            .build(duration=10.0)
        )
        return timeline, component

    def test_builds_two_native_video_tracks(self) -> None:
        timeline, _ = self.make_timeline()

        self.assertEqual([track.name for track in timeline.tracks], [
            "下方人物-裁剪",
            "上方人物-裁剪",
        ])
        self.assertEqual([track.role for track in timeline.tracks], [
            "split_bottom",
            "split_top",
        ])

        bottom_clip = timeline.tracks[0].clips[0]
        top_clip = timeline.tracks[1].clips[0]
        self.assertEqual(bottom_clip.src, "source.mp4")
        self.assertEqual(top_clip.src, "source.mp4")
        self.assertEqual(bottom_clip.transform.y, -0.5)
        self.assertEqual(top_clip.transform.y, 0.5)
        self.assertEqual(bottom_clip.volume, 0.0)
        self.assertEqual(top_clip.volume, 1.0)
        self.assertEqual(bottom_clip.crop.to_dict(), top_clip.crop.to_dict())
        self.assertEqual(top_clip.crop.upper_left_y, 0.04)
        self.assertEqual(top_clip.crop.lower_left_y, 0.54)

        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_plan_carries_crop_and_transform_to_backend(self) -> None:
        timeline, _ = self.make_timeline(
            top_volume=0.9,
            bottom_volume=0.1,
        )
        plan = to_jianying_plan(
            timeline,
            project_name="分屏草稿",
            overwrite=True,
        )
        operations = [operation for operation in plan.operations if operation.kind == "add_video"]

        self.assertEqual(len(operations), 2)
        self.assertEqual(operations[0].payload["transform"]["y"], -0.5)
        self.assertEqual(operations[1].payload["transform"]["y"], 0.5)
        self.assertEqual(operations[0].payload["crop"]["lower_left_y"], 0.54)
        self.assertEqual(operations[0].payload["volume"], 0.1)
        self.assertEqual(operations[1].payload["volume"], 0.9)
        self.assertTrue(plan.operations[0].payload["overwrite"])

    def test_rejects_invalid_crop(self) -> None:
        with self.assertRaises(ValueError):
            VideoCrop.vertical(top=0.6, bottom=0.4)


if __name__ == "__main__":
    unittest.main()
