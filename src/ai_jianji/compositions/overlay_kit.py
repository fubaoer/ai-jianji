from __future__ import annotations

from typing import Any, Sequence

from ..core import (
    Canvas,
    ClipTransform,
    Color,
    FilterSpec,
    Keyframe,
    MaskSpec,
    MediaClip,
    SafeArea,
    Stroke,
    TextCue,
    TextStyle,
    Timeline,
    Track,
    VideoCrop,
)
from ..themes import SAFE_VERTICAL_3X4, Theme, YANBO_THREE_COLOR


DEFAULT_OVERLAY_CANVAS = Canvas(width=1080, height=1920, fps=30)


def make_style(
    *,
    font: str = "烟波宋",
    font_fallbacks: Sequence[str] = (),
    size: float = 10.0,
    color: str = "#FFFFFF",
    stroke_color: str = "#000000",
    stroke_width: float = 30.0,
    x: float = 0.0,
    y: float = 0.0,
    align: int = 1,
    bold: bool = False,
    auto_wrapping: bool = True,
    max_line_width: float = 0.82,
) -> TextStyle:
    return TextStyle(
        font=font,
        font_fallbacks=tuple(font_fallbacks),
        size=size,
        color=Color(color),
        stroke=Stroke(Color(stroke_color), stroke_width),
        transform_x=x,
        transform_y=y,
        align=align,
        bold=bold,
        auto_wrapping=auto_wrapping,
        max_line_width=max_line_width,
    )


def theme_style(
    theme: Theme,
    *,
    role: str = "body",
    x: float = 0.0,
    y: float | None = None,
    size: float | None = None,
    color: str | None = None,
    bold: bool | None = None,
    max_line_width: float = 0.82,
) -> TextStyle:
    """基于主题生成文字样式；role 为 body / title / emphasis。"""
    base = theme.body_style() if role == "body" else (
        theme.title_style() if role == "title" else theme.emphasis_style("blue")
    )
    from dataclasses import replace

    return replace(
        base,
        transform_x=x,
        transform_y=base.transform_y if y is None else y,
        size=base.size if size is None else size,
        color=base.color if color is None else Color(color),
        bold=base.bold if bold is None else bold,
        max_line_width=max_line_width,
    )


def solid_clip(
    clip_id: str,
    color: str,
    start: float,
    end: float,
    *,
    x: float = 0.0,
    y: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    alpha: float = 1.0,
    width: int = 1080,
    height: int = 1920,
    mask: MaskSpec | None = None,
    keyframes: Sequence[Keyframe] = (),
    volume: float = 0.0,
) -> MediaClip:
    """纯色图层：后端写成剪映原生图片素材，位置/缩放/蒙版/关键帧均可继续编辑。"""
    if end <= start:
        raise ValueError(f"solid clip {clip_id} must end after it starts")
    normalized = Color(color).value
    return MediaClip(
        id=clip_id,
        src=f"solid:{normalized}",
        start=round(start, 3),
        duration=round(end - start, 3),
        volume=volume,
        fit="contain",
        transform=ClipTransform(
            x=x,
            y=y,
            scale_x=scale_x,
            scale_y=scale_y,
            alpha=alpha,
        ),
        mask=mask,
        keyframes=tuple(keyframes),
        metadata={
            "solid_color": normalized,
            "solid_width": int(width),
            "solid_height": int(height),
        },
    )


def solid_track(
    name: str,
    role: str,
    clips: Sequence[MediaClip],
) -> Track:
    return Track(name=name, kind="video", role=role, clips=tuple(clips))


def text_track(
    name: str,
    role: str,
    prefix: str,
    items: Sequence[tuple[str, str, float, float, TextStyle]],
) -> Track:
    return Track(
        name=name,
        kind="text",
        role=role,
        clips=tuple(
            TextCue(
                id=f"{prefix}:{item_id}",
                text=text,
                start=round(start, 3),
                end=round(end, 3),
                style=style,
                role=role,
            )
            for item_id, text, start, end, style in items
        ),
    )


def source_track(
    source: str,
    duration: float,
    *,
    clip_id: str = "source_video",
    track_name: str = "原视频",
    volume: float = 1.0,
    source_start: float = 0.0,
    speed: float = 1.0,
    crop: VideoCrop | None = None,
    transform: ClipTransform | None = None,
    mask: MaskSpec | None = None,
    filter: FilterSpec | None = None,
    keyframes: Sequence[Keyframe] = (),
) -> Track:
    return Track(
        name=track_name,
        kind="video",
        role="source",
        clips=(
            MediaClip(
                id=clip_id,
                src=source,
                start=0.0,
                duration=round(duration, 3),
                source_start=source_start,
                speed=speed,
                volume=volume,
                fit="contain",
                crop=crop,
                transform=transform,
                mask=mask,
                filter=filter,
                keyframes=tuple(keyframes),
            ),
        ),
    )


def compose_timeline(
    name: str,
    source: str,
    duration: float,
    overlay_tracks: Sequence[Track],
    *,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    metadata: dict[str, Any] | None = None,
    source_volume: float = 1.0,
    base_track: Track | None = None,
    theme: Theme | None = None,
) -> Timeline:
    base = base_track or source_track(source, duration, volume=source_volume)
    return Timeline(
        name=name,
        duration=round(float(duration), 3),
        canvas=canvas,
        safe_area=SAFE_VERTICAL_3X4,
        tracks=(base, *overlay_tracks),
        metadata={
            "max_emphasis_colors": (theme or YANBO_THREE_COLOR).max_emphasis_colors,
            **(metadata or {}),
        },
    )
