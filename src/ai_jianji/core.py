from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal


HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
TrackKind = Literal["video", "audio", "text"]


def normalize_hex(value: str) -> str:
    if not HEX_COLOR.match(value):
        raise ValueError(f"Invalid hex color: {value!r}")
    return value.upper()


def serialize(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, (list, tuple)):
        return [serialize(item) for item in value]
    if isinstance(value, dict):
        return {key: serialize(item) for key, item in value.items()}
    return value


@dataclass(frozen=True)
class Color:
    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", normalize_hex(self.value))

    def to_dict(self) -> str:
        return self.value


@dataclass(frozen=True)
class Stroke:
    color: Color
    width: float = 40.0

    def __post_init__(self) -> None:
        if isinstance(self.color, str):
            object.__setattr__(self, "color", Color(self.color))
        if self.width < 0:
            raise ValueError("Stroke width cannot be negative")

    def to_dict(self) -> dict[str, Any]:
        return {"color": self.color.to_dict(), "width": self.width}


@dataclass(frozen=True)
class TextStyle:
    font: str
    size: float
    color: Color
    stroke: Stroke
    transform_x: float = 0.0
    transform_y: float = 0.0
    align: int = 1
    bold: bool = False
    italic: bool = False
    auto_wrapping: bool = True
    max_line_width: float = 0.86
    letter_spacing: float = 0.0
    line_spacing: float = 0.02
    animation: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.color, str):
            object.__setattr__(self, "color", Color(self.color))
        if isinstance(self.stroke, dict):
            object.__setattr__(self, "stroke", Stroke(**self.stroke))
        if self.size <= 0:
            raise ValueError("Text size must be positive")

    def to_dict(self) -> dict[str, Any]:
        return {
            "font": self.font,
            "size": self.size,
            "color": self.color.to_dict(),
            "stroke": self.stroke.to_dict(),
            "transform_x": self.transform_x,
            "transform_y": self.transform_y,
            "align": self.align,
            "bold": self.bold,
            "italic": self.italic,
            "auto_wrapping": self.auto_wrapping,
            "max_line_width": self.max_line_width,
            "letter_spacing": self.letter_spacing,
            "line_spacing": self.line_spacing,
            "animation": self.animation,
        }


@dataclass(frozen=True)
class Canvas:
    width: int
    height: int
    fps: float

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Canvas width and height must be positive")
        if self.fps <= 0:
            raise ValueError("Canvas fps must be positive")

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height

    def to_dict(self) -> dict[str, Any]:
        return {"width": self.width, "height": self.height, "fps": self.fps}


@dataclass(frozen=True)
class SafeArea:
    top: int = 0
    bottom: int = 0
    left: int = 0
    right: int = 0

    def __post_init__(self) -> None:
        if min(self.top, self.bottom, self.left, self.right) < 0:
            raise ValueError("Safe area margins cannot be negative")

    def to_dict(self) -> dict[str, int]:
        return {
            "top": self.top,
            "bottom": self.bottom,
            "left": self.left,
            "right": self.right,
        }


@dataclass(frozen=True)
class VideoCrop:
    """四角归一化裁剪区域，坐标原点位于素材左上角。"""

    upper_left_x: float = 0.0
    upper_left_y: float = 0.0
    upper_right_x: float = 1.0
    upper_right_y: float = 0.0
    lower_left_x: float = 0.0
    lower_left_y: float = 1.0
    lower_right_x: float = 1.0
    lower_right_y: float = 1.0

    def __post_init__(self) -> None:
        values = {
            "upper_left_x": self.upper_left_x,
            "upper_left_y": self.upper_left_y,
            "upper_right_x": self.upper_right_x,
            "upper_right_y": self.upper_right_y,
            "lower_left_x": self.lower_left_x,
            "lower_left_y": self.lower_left_y,
            "lower_right_x": self.lower_right_x,
            "lower_right_y": self.lower_right_y,
        }
        if any(value < 0.0 or value > 1.0 for value in values.values()):
            raise ValueError("Video crop coordinates must be within [0, 1]")
        if self.upper_left_x >= self.upper_right_x:
            raise ValueError("Video crop upper edge must have positive width")
        if self.lower_left_x >= self.lower_right_x:
            raise ValueError("Video crop lower edge must have positive width")
        if self.upper_left_y >= self.lower_left_y:
            raise ValueError("Video crop left edge must have positive height")
        if self.upper_right_y >= self.lower_right_y:
            raise ValueError("Video crop right edge must have positive height")

    @classmethod
    def vertical(
        cls,
        *,
        top: float,
        bottom: float,
        left: float = 0.0,
        right: float = 1.0,
    ) -> "VideoCrop":
        return cls(
            upper_left_x=left,
            upper_left_y=top,
            upper_right_x=right,
            upper_right_y=top,
            lower_left_x=left,
            lower_left_y=bottom,
            lower_right_x=right,
            lower_right_y=bottom,
        )

    def to_dict(self) -> dict[str, float]:
        return {
            "upper_left_x": self.upper_left_x,
            "upper_left_y": self.upper_left_y,
            "upper_right_x": self.upper_right_x,
            "upper_right_y": self.upper_right_y,
            "lower_left_x": self.lower_left_x,
            "lower_left_y": self.lower_left_y,
            "lower_right_x": self.lower_right_x,
            "lower_right_y": self.lower_right_y,
        }


@dataclass(frozen=True)
class ClipTransform:
    """剪映原生片段变换；位移单位分别为半个画布宽和高。"""

    x: float = 0.0
    y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation: float = 0.0
    alpha: float = 1.0
    flip_horizontal: bool = False
    flip_vertical: bool = False

    def __post_init__(self) -> None:
        if self.scale_x <= 0 or self.scale_y <= 0:
            raise ValueError("Clip scale must be positive")
        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError("Clip alpha must be within [0, 1]")

    def to_dict(self) -> dict[str, Any]:
        return {
            "x": self.x,
            "y": self.y,
            "scale_x": self.scale_x,
            "scale_y": self.scale_y,
            "rotation": self.rotation,
            "alpha": self.alpha,
            "flip_horizontal": self.flip_horizontal,
            "flip_vertical": self.flip_vertical,
        }


@dataclass(frozen=True)
class MediaClip:
    id: str
    src: str
    start: float = 0.0
    duration: float | None = None
    volume: float = 1.0
    fit: str = "contain"
    metadata: dict[str, Any] = field(default_factory=dict)
    crop: VideoCrop | None = None
    transform: ClipTransform | None = None
    source_start: float = 0.0

    def __post_init__(self) -> None:
        if self.source_start < 0:
            raise ValueError("MediaClip source_start cannot be negative")

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "media",
            "id": self.id,
            "src": self.src,
            "start": self.start,
            "duration": self.duration,
            "source_start": self.source_start,
            "volume": self.volume,
            "fit": self.fit,
            "metadata": self.metadata,
            "crop": serialize(self.crop),
            "transform": serialize(self.transform),
        }


@dataclass(frozen=True)
class Cue:
    id: str
    text: str
    start: float
    end: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Cue id is required")
        if not self.text:
            raise ValueError("Cue text is required")
        if self.start < 0 or self.end <= self.start:
            raise ValueError(f"Invalid cue range for {self.id}: {self.start}-{self.end}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "cue",
            "id": self.id,
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class KeywordCue:
    id: str
    text: str
    start: float
    end: float
    color_role: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Keyword cue id is required")
        if not self.text:
            raise ValueError("Keyword cue text is required")
        if self.start < 0 or self.end <= self.start:
            raise ValueError(
                f"Invalid keyword cue range for {self.id}: {self.start}-{self.end}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "keyword_cue",
            "id": self.id,
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "color_role": self.color_role,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class TextCue:
    id: str
    text: str
    start: float
    end: float
    style: TextStyle
    role: str = "body"
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "text",
            "id": self.id,
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "role": self.role,
            "style": self.style.to_dict(),
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class Track:
    name: str
    kind: TrackKind
    clips: tuple[MediaClip | TextCue, ...]
    role: str = ""

    def __post_init__(self) -> None:
        if self.kind not in {"video", "audio", "text"}:
            raise ValueError(f"Unsupported track kind: {self.kind}")
        if self.kind == "text" and any(not isinstance(c, TextCue) for c in self.clips):
            raise ValueError("Text track can only contain TextCue")
        if self.kind != "text" and any(not isinstance(c, MediaClip) for c in self.clips):
            raise ValueError("Media track can only contain MediaClip")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "role": self.role,
            "clips": [clip.to_dict() for clip in self.clips],
        }


@dataclass(frozen=True)
class Timeline:
    name: str
    duration: float
    canvas: Canvas
    safe_area: SafeArea
    tracks: tuple[Track, ...]
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = "ai-jianji/timeline@1"

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "name": self.name,
            "duration": self.duration,
            "canvas": self.canvas.to_dict(),
            "safe_area": self.safe_area.to_dict(),
            "tracks": [track.to_dict() for track in self.tracks],
            "metadata": self.metadata,
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def video_source(self) -> str:
        for track in self.tracks:
            if track.kind == "video" and track.clips:
                clip = track.clips[0]
                if isinstance(clip, MediaClip):
                    return clip.src
        raise ValueError("Timeline has no video source")
