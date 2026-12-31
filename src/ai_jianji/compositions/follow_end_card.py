from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core import Color


def _color(value: str | Color) -> Color:
    return value if isinstance(value, Color) else Color(value)


def _rgb(value: str | Color) -> tuple[int, int, int]:
    normalized = _color(value).value.lstrip("#")
    return tuple(int(normalized[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


@dataclass(frozen=True)
class FollowEndCard:
    avatar_image: str
    line1: str = "关注我"
    line2: str = "学剪辑超简单"
    duration: float = 1.3
    width: int = 720
    height: int = 1280
    fps: int = 30
    background: str | Color = "#000000"
    accent: str | Color = "#FC254B"
    text_color: str | Color = "#F6D403"
    ring_color: str | Color = "#FFFFFF"
    avatar_center_y: int = 465
    avatar_diameter: int = 300
    avatar_ring_width: int = 12
    badge_center_y: int = 638
    badge_diameter: int = 100
    headline_font_size: int = 58
    line1_y: int = 782
    line2_y: int = 862
    font_path: str | None = None
    avatar_crop: tuple[int, int, int, int] | None = None
    avatar_centering: tuple[float, float] = (0.5, 0.45)
    brightness: float = 1.16
    contrast: float = 1.06
    plus_frames: int = 4
    transition_frames: int = 6

    def __post_init__(self) -> None:
        if not self.avatar_image:
            raise ValueError("avatar_image is required")
        if not self.line1 or not self.line2:
            raise ValueError("Both CTA lines are required")
        if self.width <= 0 or self.height <= 0 or self.fps <= 0:
            raise ValueError("Canvas dimensions and fps must be positive")
        if self.duration <= 0:
            raise ValueError("duration must be positive")
        if self.avatar_diameter <= 0 or self.badge_diameter <= 0:
            raise ValueError("Avatar and badge diameters must be positive")
        if self.avatar_ring_width < 0:
            raise ValueError("avatar_ring_width cannot be negative")
        if self.headline_font_size <= 0:
            raise ValueError("headline_font_size must be positive")
        if self.plus_frames < 0 or self.transition_frames < 0:
            raise ValueError("Animation frame counts cannot be negative")
        if self.plus_frames + self.transition_frames > self.frame_count:
            raise ValueError("Animation timing exceeds card duration")
        for value in (
            self.background,
            self.accent,
            self.text_color,
            self.ring_color,
        ):
            _color(value)

    @property
    def frame_count(self) -> int:
        return int(round(self.duration * self.fps))

    def to_dict(self) -> dict[str, Any]:
        return {
            "component": "FollowEndCard",
            "avatar_image": self.avatar_image,
            "line1": self.line1,
            "line2": self.line2,
            "duration": self.duration,
            "canvas": {
                "width": self.width,
                "height": self.height,
                "fps": self.fps,
            },
            "style": {
                "background": _color(self.background).value,
                "accent": _color(self.accent).value,
                "text_color": _color(self.text_color).value,
                "ring_color": _color(self.ring_color).value,
                "headline_font_size": self.headline_font_size,
            },
            "geometry": {
                "avatar_center_y": self.avatar_center_y,
                "avatar_diameter": self.avatar_diameter,
                "avatar_ring_width": self.avatar_ring_width,
                "badge_center_y": self.badge_center_y,
                "badge_diameter": self.badge_diameter,
                "line1_y": self.line1_y,
                "line2_y": self.line2_y,
            },
            "animation": {
                "plus_frames": self.plus_frames,
                "transition_frames": self.transition_frames,
            },
        }


@dataclass(frozen=True)
class FollowEndCardStates:
    plus: Any
    check: Any


def _find_font(preferred: str | None) -> str:
    candidates = [
        preferred,
        r"C:\Windows\Fonts\msyhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise FileNotFoundError(
        "No CJK bold font found. Pass FollowEndCard(font_path=...)."
    )


def render_states(card: FollowEndCard, *, supersample: int = 3) -> FollowEndCardStates:
    try:
        from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
    except ImportError as exc:
        raise RuntimeError(
            "Pillow is required for FollowEndCard. Install with `pip install .[render]`."
        ) from exc

    source = Path(card.avatar_image)
    if not source.exists():
        raise FileNotFoundError(source)

    scale = max(1, int(supersample))
    canvas_size = (card.width * scale, card.height * scale)
    font_path = _find_font(card.font_path)
    background = _rgb(card.background)
    accent = _rgb(card.accent)
    text_color = _rgb(card.text_color)
    ring_color = _rgb(card.ring_color)

    original = Image.open(source).convert("RGB")
    inner_diameter = card.avatar_diameter - 2 * card.avatar_ring_width
    if inner_diameter <= 0:
        raise ValueError("Avatar ring is too thick for the avatar diameter")
    inner_px = inner_diameter * scale

    if card.avatar_crop:
        avatar = original.crop(card.avatar_crop)
        avatar = avatar.resize((inner_px, inner_px), Image.Resampling.LANCZOS)
    else:
        avatar = ImageOps.fit(
            original,
            (inner_px, inner_px),
            method=Image.Resampling.LANCZOS,
            centering=card.avatar_centering,
        )
    avatar = ImageEnhance.Brightness(avatar).enhance(card.brightness)
    avatar = ImageEnhance.Contrast(avatar).enhance(card.contrast)

    avatar_mask = Image.new("L", (inner_px, inner_px), 0)
    ImageDraw.Draw(avatar_mask).ellipse(
        (0, 0, inner_px - 1, inner_px - 1),
        fill=255,
    )

    def state(check: bool):
        canvas = Image.new("RGB", canvas_size, background)
        draw = ImageDraw.Draw(canvas)
        cx = card.width * scale // 2
        cy = card.avatar_center_y * scale
        outer_r = card.avatar_diameter * scale // 2
        inner_r = inner_diameter * scale // 2
        draw.ellipse(
            (cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r),
            fill=ring_color,
        )
        canvas.paste(avatar, (cx - inner_r, cy - inner_r), avatar_mask)

        bx, by = card.width * scale // 2, card.badge_center_y * scale
        badge_r = card.badge_diameter * scale // 2
        if check:
            draw.ellipse(
                (bx - badge_r, by - badge_r, bx + badge_r, by + badge_r),
                fill=ring_color,
            )
            stroke = max(1, int(round(card.badge_diameter * 0.12 * scale)))
            points = [
                (bx - int(badge_r * 0.50), by + int(badge_r * 0.02)),
                (bx - int(badge_r * 0.14), by + int(badge_r * 0.38)),
                (bx + int(badge_r * 0.52), by - int(badge_r * 0.38)),
            ]
            draw.line(points, fill=accent, width=stroke, joint="curve")
        else:
            draw.ellipse(
                (bx - badge_r, by - badge_r, bx + badge_r, by + badge_r),
                fill=accent,
            )
            bar = max(1, int(round(card.badge_diameter * 0.13 * scale)))
            length = int(round(card.badge_diameter * 0.46 * scale))
            draw.rounded_rectangle(
                (bx - length // 2, by - bar // 2, bx + length // 2, by + bar // 2),
                radius=bar // 2,
                fill=ring_color,
            )
            draw.rounded_rectangle(
                (bx - bar // 2, by - length // 2, bx + bar // 2, by + length // 2),
                radius=bar // 2,
                fill=ring_color,
            )

        font = ImageFont.truetype(font_path, card.headline_font_size * scale)
        draw.text(
            (cx, card.line1_y * scale),
            card.line1,
            font=font,
            fill=text_color,
            anchor="mm",
        )
        draw.text(
            (cx, card.line2_y * scale),
            card.line2,
            font=font,
            fill=text_color,
            anchor="mm",
        )
        return canvas.resize((card.width, card.height), Image.Resampling.LANCZOS)

    return FollowEndCardStates(plus=state(False), check=state(True))


def render_follow_end_card(
    card: FollowEndCard,
    output_path: str | Path,
    *,
    audio_path: str | Path | None = None,
    contact_sheet_path: str | Path | None = None,
    ffmpeg: str = "ffmpeg",
    crf: int = 18,
    keep_frames: str | Path | None = None,
) -> Path:
    states = render_states(card)
    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    if contact_sheet_path:
        from PIL import Image

        sheet_path = Path(contact_sheet_path).resolve()
        sheet_path.parent.mkdir(parents=True, exist_ok=True)
        sheet = Image.new("RGB", (card.width * 2, card.height), _rgb(card.background))
        sheet.paste(states.plus, (0, 0))
        sheet.paste(states.check, (card.width, 0))
        sheet.resize(
            (card.width * 2, card.height),
            Image.Resampling.LANCZOS,
        ).save(sheet_path)

    with tempfile.TemporaryDirectory(prefix="ai-jianji-end-card-") as tmp:
        frames_dir = Path(keep_frames).resolve() if keep_frames else Path(tmp)
        frames_dir.mkdir(parents=True, exist_ok=True)
        for index in range(card.frame_count):
            if index < card.plus_frames:
                frame = states.plus
            elif index >= card.plus_frames + card.transition_frames:
                frame = states.check
            else:
                progress = (index - card.plus_frames + 1) / max(
                    1,
                    card.transition_frames + 1,
                )
                from PIL import Image

                frame = Image.blend(states.plus, states.check, progress)
            frame.save(frames_dir / f"frame_{index:03d}.png")

        command = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            str(card.fps),
            "-i",
            str(frames_dir / "frame_%03d.png"),
        ]
        if audio_path:
            audio = Path(audio_path)
            if not audio.exists():
                raise FileNotFoundError(audio)
            command += ["-i", str(audio.resolve())]
        command += [
            "-t",
            f"{card.duration:.6f}",
            "-r",
            str(card.fps),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
        ]
        if audio_path:
            command += [
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
            ]
        command += ["-movflags", "+faststart", str(target)]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            if result.returncode == 127 or "not found" in result.stderr.lower():
                raise RuntimeError(f"FFmpeg not found: {ffmpeg}")
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return target
