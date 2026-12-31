import tempfile
import unittest
from pathlib import Path

from ai_jianji import (
    Canvas,
    Caption,
    Cue,
    KeywordCue,
    KeywordEmphasis,
    TimelineBuilder,
    build_ass,
    write_ass,
)


class PreviewTests(unittest.TestCase):
    def make_timeline(self):
        return (
            TimelineBuilder("预览测试", Canvas(1080, 1440, 30))
            .add(Caption((Cue("b1", "这是一句用于测试的字幕", 0.0, 2.0),)))
            .add(
                KeywordEmphasis(
                    (KeywordCue("k1", "测试", 0.0, 2.0, "blue"),)
                )
            )
            .build(duration=3.0)
        )

    def test_ass_contains_font_positions_and_color(self) -> None:
        content = build_ass(self.make_timeline())
        self.assertIn("PlayResX: 1080", content)
        self.assertIn("PlayResY: 1440", content)
        self.assertIn(r"\fn烟波宋", content)
        self.assertIn(r"\fs60", content)
        self.assertIn(r"\fs70", content)
        self.assertIn(r"\pos(540,1310)", content)
        self.assertIn(r"\pos(540,1138)", content)
        self.assertIn("FFA34D", content)

    def test_write_ass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preview.ass"
            written = write_ass(self.make_timeline(), path)
            self.assertEqual(written, path)
            self.assertTrue(path.read_text(encoding="utf-8-sig").startswith("[Script Info]"))


if __name__ == "__main__":
    unittest.main()
