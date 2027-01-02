from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

from ..core import Canvas, MediaClip, Timeline, Track
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline


@dataclass(frozen=True)
class SpeedRamp:
    start: float
    end: float
    speed: float

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start:
            raise ValueError(f"无效变速时间窗：{self.start}-{self.end}")
        if not 0.25 <= self.speed <= 4.0:
            raise ValueError("speed 必须在 0.25 到 4.0 之间")


def normalize_speed_ramps(
    ramps: Sequence[Any],
    duration: float,
) -> tuple[SpeedRamp, ...]:
    normalized: list[SpeedRamp] = []
    for index, item in enumerate(ramps, start=1):
        if isinstance(item, SpeedRamp):
            ramp = item
        elif isinstance(item, dict):
            ramp = SpeedRamp(
                start=float(item["start"]),
                end=float(item["end"]),
                speed=float(item["speed"]),
            )
        else:
            values = list(item)
            if len(values) < 3:
                raise ValueError(f"第 {index} 个变速时间窗需要 start/end/speed")
            ramp = SpeedRamp(
                start=float(values[0]),
                end=float(values[1]),
                speed=float(values[2]),
            )
        if ramp.end > duration + 1e-6:
            raise ValueError(
                f"第 {index} 个变速时间窗超出视频时长：{ramp.end} > {duration}"
            )
        normalized.append(
            SpeedRamp(
                start=round(ramp.start, 3),
                end=round(ramp.end, 3),
                speed=ramp.speed,
            )
        )
    if not normalized:
        raise ValueError("至少需要一个变速时间窗")
    normalized.sort(key=lambda item: item.start)
    for previous, current in zip(normalized, normalized[1:]):
        if current.start < previous.end - 1e-6:
            raise ValueError("变速时间窗不能重叠")
    return tuple(normalized)


def build_speed_ramp_timeline(
    source: str,
    duration: float,
    ramps: Sequence[Any],
    *,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "原视频",
) -> Timeline:
    """局部加速/慢放：每段写入剪映原生 speed 与对应源素材范围，不预渲染。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    normalized = normalize_speed_ramps(ramps, duration)
    clips: list[MediaClip] = []
    target_cursor = 0.0
    source_cursor = 0.0
    index = 0

    def add_segment(seg_start: float, seg_end: float, speed: float, is_ramp: bool) -> None:
        nonlocal target_cursor, index
        source_span = round(seg_end - seg_start, 3)
        if source_span <= 1e-4:
            return
        target_duration = math.floor((source_span / speed) * 1000 + 1e-9) / 1000.0
        if target_duration <= 0:
            raise ValueError(f"片段过短无法变速：{seg_start}-{seg_end} @ {speed}")
        index += 1
        clips.append(
            MediaClip(
                id=f"speed_{index}",
                src=source,
                start=round(target_cursor, 3),
                duration=round(target_duration, 3),
                source_start=round(seg_start, 3),
                speed=speed,
                volume=1.0,
                metadata={
                    "ramp": is_ramp,
                    "speed": speed,
                    "source_start": round(seg_start, 3),
                    "source_end": round(seg_end, 3),
                },
            )
        )
        target_cursor = round(target_cursor + target_duration, 3)

    for ramp in normalized:
        if ramp.start > source_cursor + 1e-4:
            add_segment(source_cursor, ramp.start, 1.0, False)
        add_segment(ramp.start, ramp.end, ramp.speed, True)
        source_cursor = ramp.end
    if source_cursor < duration - 1e-4:
        add_segment(source_cursor, duration, 1.0, False)

    total_target = round(target_cursor, 3)
    track = Track(
        name=track_name,
        kind="video",
        role="source",
        clips=tuple(clips),
    )
    return compose_timeline(
        "原生变速节奏",
        source,
        total_target,
        (),
        canvas=canvas,
        base_track=track,
        metadata={
            "composition": "speed-ramp",
            "source_duration": round(duration, 3),
            "output_duration": total_target,
            "ramp_count": len(normalized),
            "segment_count": len(clips),
            "native_speed": True,
            "experimental": True,
        },
    )
