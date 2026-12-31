import unittest

from ai_jianji import (
    Canvas,
    SafeArea,
    TextCue,
    TextStyle,
    Timeline,
    Track,
    YANBO_THREE_COLOR,
    Stroke,
    Color,
    TimelineValidator,
)


class ValidatorTests(unittest.TestCase):
    def test_detects_track_overlap_and_too_many_emphasis_colors(self) -> None:
        body_style = YANBO_THREE_COLOR.body_style()
        emphasis_base = YANBO_THREE_COLOR.emphasis_style("blue")
        colors = ["#4DA3FF", "#FF5A4A", "#FFD400", "#00FF00"]
        emphasis_cues = tuple(
            TextCue(
                id=f"e{i}",
                text=f"词{i}",
                start=float(i),
                end=float(i + 1),
                style=TextStyle(
                    font=emphasis_base.font,
                    size=emphasis_base.size,
                    color=Color(color),
                    stroke=Stroke(Color("#000000"), 40),
                    transform_y=emphasis_base.transform_y,
                ),
                role="emphasis",
            )
            for i, color in enumerate(colors)
        )
        overlap_style = TextStyle(
            font=body_style.font,
            size=body_style.size,
            color=body_style.color,
            stroke=body_style.stroke,
            transform_y=body_style.transform_y,
        )
        timeline = Timeline(
            name="坏时间线",
            duration=5.0,
            canvas=Canvas(1080, 1440, 30),
            safe_area=SafeArea(),
            tracks=(
                Track(
                    "正文",
                    "text",
                    (
                        TextCue("b1", "第一句", 0.0, 2.0, overlap_style, "body"),
                        TextCue("b2", "第二句", 1.5, 3.0, overlap_style, "body"),
                    ),
                    "body",
                ),
                Track("强调词", "text", emphasis_cues, "emphasis"),
            ),
        )

        report = TimelineValidator().validate(timeline)
        codes = {issue.code for issue in report.errors}
        self.assertFalse(report.ok)
        self.assertIn("timeline.overlap", codes)
        self.assertIn("emphasis.colors", codes)


if __name__ == "__main__":
    unittest.main()
