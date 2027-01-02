from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from ..core import Canvas, Keyframe, MediaClip, Timeline, Track
from .keyword_captions import (
    classify_keyword,
    extract_keyword,
    parse_transcript_data,
)
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline


@dataclass(frozen=True)
class ZoomWindow:
    start: float
    end: float
    scale: float = 1.12
    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start:
            raise ValueError(f"无效缩放时间窗：{self.start}-{self.end}")
        if self.scale < 1.0:
            raise ValueError("scale 必须 >= 1.0（只做推近强调，不缩小）")


def normalize_zoom_windows(
    windows: Sequence[Any],
    duration: float,
    *,
    default_scale: float = 1.12,
) -> tuple[ZoomWindow, ...]:
    normalized: list[ZoomWindow] = []
    for index, item in enumerate(windows, start=1):
        if isinstance(item, ZoomWindow):
            window = item
        elif isinstance(item, dict):
            window = ZoomWindow(
                start=float(item["start"]),
                end=float(item["end"]),
                scale=float(item.get("scale", default_scale)),
                x=float(item.get("x", 0.0)),
                y=float(item.get("y", 0.0)),
            )
        else:
            values = list(item)
            if len(values) < 2:
                raise ValueError(f"第 {index} 个缩放时间窗至少需要 start/end")
            window = ZoomWindow(
                start=float(values[0]),
                end=float(values[1]),
                scale=float(values[2]) if len(values) > 2 else default_scale,
                x=float(values[3]) if len(values) > 3 else 0.0,
                y=float(values[4]) if len(values) > 4 else 0.0,
            )
        if window.end > duration + 1e-6:
            raise ValueError(
                f"第 {index} 个缩放时间窗超出视频时长：{window.end} > {duration}"
            )
        normalized.append(
            ZoomWindow(
                start=round(window.start, 3),
                end=round(window.end, 3),
                scale=window.scale,
                x=window.x,
                y=window.y,
            )
        )
    if not normalized:
        raise ValueError("至少需要一个缩放时间窗")
    normalized.sort(key=lambda item: item.start)
    for previous, current in zip(normalized, normalized[1:]):
        if current.start < previous.end - 1e-6:
            raise ValueError("缩放时间窗不能重叠")
    return tuple(normalized)


def windows_from_transcript(
    transcript: Any,
    duration: float,
    *,
    scale: float = 1.12,
    categories: Sequence[str] = ("number", "result"),
    include_all: bool = False,
) -> tuple[ZoomWindow, ...]:
    """从口播转写里挑出数字/结论句（或全部句子）作为推近时间窗。"""
    segments = parse_transcript_data(transcript, duration, max_chars=0)
    windows: list[ZoomWindow] = []
    for segment in segments:
        keyword = extract_keyword(segment.text)
        category, _ = classify_keyword(keyword)
        if include_all or category in categories:
            windows.append(
                ZoomWindow(
                    start=round(segment.start, 3),
                    end=round(segment.end, 3),
                    scale=scale,
                )
            )
    if not windows:
        raise ValueError(
            "转写中没有数字/结论类句子可做缩放强调；可用 --all-keywords 或 --focus 指定"
        )
    return tuple(windows)


def _window_keyframes(
    window: ZoomWindow,
    *,
    ramp: float,
    release: float,
) -> tuple[Keyframe, ...]:
    length = round(window.end - window.start, 3)
    ramp = min(max(ramp, 0.01), length * 0.3)
    release = min(max(release, 0.01), length * 0.3)
    t_in = round(ramp, 3)
    t_out = round(length - release, 3)
    if t_out <= t_in:
        t_in = round(length * 0.4, 3)
        t_out = round(length * 0.6, 3)
    keyframes: list[Keyframe] = [
        Keyframe("uniform_scale", 0.0, 1.0),
        Keyframe("uniform_scale", t_in, window.scale),
        Keyframe("uniform_scale", t_out, window.scale),
        Keyframe("uniform_scale", length, 1.0),
    ]
    if window.x != 0.0:
        keyframes.extend(
            [
                Keyframe("position_x", 0.0, 0.0),
                Keyframe("position_x", t_in, window.x),
                Keyframe("position_x", t_out, window.x),
                Keyframe("position_x", length, 0.0),
            ]
        )
    if window.y != 0.0:
        keyframes.extend(
            [
                Keyframe("position_y", 0.0, 0.0),
                Keyframe("position_y", t_in, window.y),
                Keyframe("position_y", t_out, window.y),
                Keyframe("position_y", length, 0.0),
            ]
        )
    return tuple(keyframes)


def build_zoom_emphasis_timeline(
    source: str,
    duration: float,
    windows: Sequence[Any],
    *,
    default_scale: float = 1.12,
    ramp: float = 0.18,
    release: float = 0.18,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "原视频",
) -> Timeline:
    """在关键词/数字/结论时间窗写入剪映原生缩放/位置关键帧；其余片段保持原样。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    normalized = normalize_zoom_windows(
        windows,
        duration,
        default_scale=default_scale,
    )
    clips: list[MediaClip] = []
    cursor = 0.0
    index = 0
    for window in normalized:
        if window.start > cursor + 1e-4:
            index += 1
            length = round(window.start - cursor, 3)
            clips.append(
                MediaClip(
                    id=f"zoom_base_{index}",
                    src=source,
                    start=round(cursor, 3),
                    duration=length,
                    source_start=round(cursor, 3),
                    volume=1.0,
                    metadata={"zoom": False},
                )
            )
        index += 1
        length = round(window.end - window.start, 3)
        keyframes = _window_keyframes(window, ramp=ramp, release=release)
        clips.append(
            MediaClip(
                id=f"zoom_emphasis_{index}",
                src=source,
                start=round(window.start, 3),
                duration=length,
                source_start=round(window.start, 3),
                volume=1.0,
                keyframes=keyframes,
                metadata={
                    "zoom": True,
                    "scale": window.scale,
                    "position_x": window.x,
                    "position_y": window.y,
                },
            )
        )
        cursor = window.end
    if cursor < duration - 1e-4:
        index += 1
        clips.append(
            MediaClip(
                id=f"zoom_base_{index}",
                src=source,
                start=round(cursor, 3),
                duration=round(duration - cursor, 3),
                source_start=round(cursor, 3),
                volume=1.0,
                metadata={"zoom": False},
            )
        )
    track = Track(
        name=track_name,
        kind="video",
        role="source",
        clips=tuple(clips),
    )
    return compose_timeline(
        "原生缩放强调",
        source,
        duration,
        (),
        canvas=canvas,
        base_track=track,
        metadata={
            "composition": "zoom-emphasis",
            "window_count": len(normalized),
            "segment_count": len(clips),
            "native_keyframes": True,
            "experimental": True,
        },
    )
