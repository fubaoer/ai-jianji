from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..core import (
    Canvas,
    FilterSpec,
    MaskSpec,
    MediaClip,
    Timeline,
    Track,
    TransitionSpec,
)
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline, source_track


TRANSITION_PRESETS = {
    "dissolve": "叠化",
    "flash_white": "闪白",
    "push": "推近",
    "slide": "滑动",
    "blur": "模糊",
}


def resolve_transition_type(value: str) -> str:
    return TRANSITION_PRESETS.get(value.strip(), value.strip())


def build_transition_timeline(
    source: str,
    duration: float,
    *,
    cuts: tuple[float, ...] | list[float],
    transition_type: str = "叠化",
    transition_duration: float | None = None,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "原视频",
) -> Timeline:
    """按切点把原视频切成多段，并在每段末尾写入剪映原生转场（最后一段除外）。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    points = sorted({round(float(value), 3) for value in cuts})
    if not points:
        raise ValueError("transition 至少需要一个切点")
    if any(point <= 0 or point >= duration for point in points):
        raise ValueError(f"切点必须在 (0, {duration}) 内：{points}")
    if transition_duration is not None and transition_duration <= 0:
        raise ValueError("transition_duration 必须大于 0")
    resolved_type = resolve_transition_type(transition_type)
    if not resolved_type:
        raise ValueError("transition_type 不能为空")

    boundaries = [0.0, *points, round(duration, 3)]
    clips: list[MediaClip] = []
    for index, (start, end) in enumerate(zip(boundaries, boundaries[1:]), start=1):
        is_last = index == len(boundaries) - 1
        clips.append(
            MediaClip(
                id=f"transition_seg_{index}",
                src=source,
                start=round(start, 3),
                duration=round(end - start, 3),
                source_start=round(start, 3),
                volume=1.0,
                transition=(
                    None
                    if is_last
                    else TransitionSpec(
                        type=resolved_type,
                        duration=transition_duration,
                    )
                ),
                metadata={"segment_index": index, "has_transition": not is_last},
            )
        )
    track = Track(
        name=track_name,
        kind="video",
        role="source",
        clips=tuple(clips),
    )
    return compose_timeline(
        "原生转场衔接",
        source,
        duration,
        (),
        canvas=canvas,
        base_track=track,
        metadata={
            "composition": "transition",
            "cut_count": len(points),
            "cuts": points,
            "transition_type": resolved_type,
            "transition_duration": transition_duration,
            "experimental": True,
        },
    )


@dataclass(frozen=True)
class ColorPreset:
    key: str
    name: str
    filter_type: str
    intensity: float


COLOR_PRESETS = {
    "natural": ColorPreset("natural", "自然", "自然", 60.0),
    "clear": ColorPreset("clear", "通透", "清透自然", 65.0),
    "warm": ColorPreset("warm", "暖色", "云暖", 55.0),
    "contrast": ColorPreset("contrast", "对比增强", "鲜明", 60.0),
    "cinematic": ColorPreset("cinematic", "电影感", "质感电影", 50.0),
    "mono": ColorPreset("mono", "黑白", "高清黑白", 70.0),
}


def build_color_preset_timeline(
    source: str,
    duration: float,
    *,
    preset: str = "natural",
    intensity: float | None = None,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "原视频",
) -> Timeline:
    """常用原生调色预设：写入剪映原生滤镜（FilterType + 强度），不烧录、不生成新素材。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    try:
        selected = COLOR_PRESETS[preset]
    except KeyError as exc:
        raise ValueError(
            f"未知调色预设 {preset!r}；可用：{', '.join(COLOR_PRESETS)}"
        ) from exc
    value = selected.intensity if intensity is None else float(intensity)
    if not 0.0 <= value <= 100.0:
        raise ValueError("intensity 必须在 0 到 100 之间")
    spec = FilterSpec(type=selected.filter_type, intensity=value)
    track = source_track(source, duration, filter=spec, track_name=track_name)
    return compose_timeline(
        "原生调色预设",
        source,
        duration,
        (),
        canvas=canvas,
        base_track=track,
        metadata={
            "composition": "color-preset",
            "preset": selected.key,
            "preset_name": selected.name,
            "filter_type": selected.filter_type,
            "intensity": value,
            "experimental": True,
        },
    )


def build_mask_shape_timeline(
    source: str,
    duration: float,
    *,
    mask_type: str = "矩形",
    center_x: float = 0.0,
    center_y: float = 0.0,
    size: float = 0.6,
    rotation: float = 0.0,
    feather: float = 0.0,
    invert: bool = False,
    rect_width: float | None = None,
    round_corner: float | None = None,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "原视频",
) -> Timeline:
    """矩形/圆形/线性等剪映原生蒙版与局部显示，写入原生 mask 字段。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    mask = MaskSpec(
        type=mask_type,
        center_x=float(center_x),
        center_y=float(center_y),
        size=float(size),
        rotation=float(rotation),
        feather=float(feather),
        invert=bool(invert),
        rect_width=rect_width,
        round_corner=round_corner,
    )
    track = source_track(source, duration, mask=mask, track_name=track_name)
    return compose_timeline(
        "原生形状蒙版",
        source,
        duration,
        (),
        canvas=canvas,
        base_track=track,
        metadata={
            "composition": "mask-shape",
            "mask_type": mask_type,
            "mask": mask.to_dict(),
            "experimental": True,
        },
    )
