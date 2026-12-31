import unittest

from ai_jianji import (
    Canvas,
    ClipTransform,
    Color,
    Cue,
    SplitPane,
    SplitScreen,
    SpeechCaptions,
    StackSplit,
    Stroke,
    TextBlock,
    TextPane,
    TextStyle,
    TranscriptPane,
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

    def test_text_pane_builds_black_board_and_native_text_tracks(self) -> None:
        style = TextStyle(
            font="烟波宋",
            size=10.0,
            color=Color("#FFFFFF"),
            stroke=Stroke(Color("#000000"), 20.0),
            transform_y=0.1,
        )
        text_pane = TextPane(
            blocks=(
                TextBlock("title", "标题", style),
                TextBlock("body", "正文", style),
            ),
            duration=10.0,
        )
        component = SplitScreen(
            direction="top-bottom",
            first=SplitPane(
                "video.mp4",
                "上方视频",
                "video",
                VideoCrop.vertical(top=0.04, bottom=0.54),
                ClipTransform(y=0.5),
                duration=10.0,
            ),
            second=text_pane,
        )
        timeline = (
            TimelineBuilder("视频文字分屏", Canvas(1080, 1920, 30))
            .add(component)
            .build(duration=10.0)
        )

        self.assertEqual(len(timeline.tracks), 4)
        board, title, body, video = timeline.tracks
        self.assertEqual(board.name, "文字背景板")
        self.assertEqual(board.role, "split_bottom")
        self.assertEqual(board.clips[0].src, "solid:#000000")
        self.assertEqual(board.clips[0].transform.y, -0.5)
        self.assertEqual(board.clips[0].metadata["solid_color"], "#000000")
        self.assertEqual(title.kind, "text")
        self.assertEqual(body.kind, "text")
        self.assertEqual(title.clips[0].style.transform_y, -0.4)
        self.assertEqual(video.role, "split_top")

        report = TimelineValidator().validate(timeline)
        self.assertTrue(report.ok, report.to_dict())

    def test_text_pane_can_use_image_as_background_board(self) -> None:
        style = TextStyle(
            font="烟波宋",
            size=10.0,
            color=Color("#FFFFFF"),
            stroke=Stroke(Color("#000000")),
        )
        pane = TextPane(
            blocks=(TextBlock("caption", "背景文字", style),),
            duration=5.0,
            background_source="background.jpg",
            background_crop=VideoCrop.vertical(
                top=0.0555556,
                bottom=0.9444444,
            ),
        )
        tracks = pane.build_tracks(
            role="split_bottom",
            placement=ClipTransform(y=-0.5),
        )

        background = tracks[0].clips[0]
        self.assertEqual(background.src, "background.jpg")
        self.assertEqual(background.crop.upper_left_y, 0.0555556)
        self.assertEqual(background.transform.y, -0.5)
        self.assertEqual(tracks[1].clips[0].text, "背景文字")

    def test_transcript_pane_builds_timed_native_cues(self) -> None:
        style = TextStyle(
            font="烟波宋",
            size=10.0,
            color=Color("#FFFFFF"),
            stroke=Stroke(Color("#000000")),
            transform_y=0.0,
        )
        pane = TranscriptPane(
            cues=(
                Cue("c1", "第一句口播", 0.0, 0.5),
                Cue("c2", "第二句口播", 0.5, 1.0),
            ),
            style=style,
            duration=1.0,
        )
        tracks = pane.build_tracks(
            role="split_bottom",
            placement=ClipTransform(y=-0.5),
        )

        self.assertEqual(len(tracks), 2)
        self.assertEqual(tracks[0].clips[0].src, "solid:#000000")
        self.assertEqual(tracks[1].name, "口播文字")
        self.assertEqual(len(tracks[1].clips), 2)
        self.assertEqual(tracks[1].clips[0].text, "第一句口播")
        self.assertEqual(tracks[1].clips[1].start, 0.5)
        self.assertEqual(tracks[1].clips[0].style.transform_y, -0.5)

    def test_speech_captions_stay_inside_primary_video_pane(self) -> None:
        caption_style = TextStyle(
            font="烟波宋",
            size=10.0,
            color=Color("#FFFFFF"),
            stroke=Stroke(Color("#000000"), 20.0),
        )
        captions = SpeechCaptions(
            cues=(Cue("c1", "视频内口播", 0.0, 1.0),),
            style=caption_style,
        )
        component = SplitScreen(
            direction="top-bottom",
            first=SplitPane(
                "top.mp4",
                "上方视频",
                "top",
                VideoCrop.vertical(top=0.04, bottom=0.54),
                ClipTransform(y=0.5),
                duration=1.0,
                captions=captions,
            ),
            second=SplitPane(
                "bottom.mp4",
                "下方视频",
                "bottom",
                VideoCrop.vertical(top=0.04, bottom=0.54),
                ClipTransform(y=-0.5),
                duration=1.0,
            ),
        )
        tracks = component.build()

        caption_track = next(
            track for track in tracks if track.role == "split_top_captions"
        )
        caption_cue = caption_track.clips[0]
        self.assertEqual(caption_cue.text, "视频内口播")
        self.assertAlmostEqual(caption_cue.style.transform_y, 0.16)
        self.assertEqual(caption_cue.style.transform_x, 0.0)
        self.assertLessEqual(caption_cue.style.max_line_width, 0.86)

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
