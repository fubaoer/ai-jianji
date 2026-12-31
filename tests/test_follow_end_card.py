import shutil
import tempfile
import unittest
from pathlib import Path

from ai_jianji.compositions import (
    FollowEndCard,
    render_follow_end_card,
    render_states,
)

try:
    from PIL import Image
except ImportError:
    Image = None


@unittest.skipUnless(Image is not None, "Pillow optional dependency is not installed")
class FollowEndCardTests(unittest.TestCase):
    def make_avatar(self, directory: Path) -> Path:
        path = directory / "avatar.png"
        Image.new("RGB", (256, 256), (130, 170, 210)).save(path)
        return path

    def test_states_and_video(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            avatar = self.make_avatar(root)
            card = FollowEndCard(
                avatar_image=str(avatar),
                width=180,
                height=320,
                fps=30,
                duration=0.4,
                avatar_center_y=115,
                avatar_diameter=76,
                avatar_ring_width=3,
                badge_center_y=160,
                badge_diameter=28,
                headline_font_size=16,
                line1_y=205,
                line2_y=230,
                plus_frames=2,
                transition_frames=3,
            )
            states = render_states(card, supersample=1)
            self.assertEqual(states.plus.size, (180, 320))
            self.assertNotEqual(states.plus.tobytes(), states.check.tobytes())

            if shutil.which("ffmpeg"):
                video = render_follow_end_card(
                    card,
                    root / "end_card.mp4",
                    contact_sheet_path=root / "sheet.png",
                )
                self.assertTrue(video.exists())
                self.assertGreater(video.stat().st_size, 0)
                self.assertTrue((root / "sheet.png").exists())

    def test_invalid_animation_timing(self) -> None:
        with self.assertRaises(ValueError):
            FollowEndCard(
                avatar_image="avatar.jpg",
                duration=0.1,
                fps=30,
                plus_frames=3,
                transition_frames=5,
            )


if __name__ == "__main__":
    unittest.main()
