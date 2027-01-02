from __future__ import annotations

from typing import Any, Sequence

from ..core import Canvas, MediaClip, Timeline, Track
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline


def normalize_brolls(
    brolls: Sequence[Any],
    duration: float,
) -> tuple[dict[str, Any], ...]:
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(brolls, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {index} 个补充画面必须是对象")
        src = str(item.get("src") or "").strip()
        if not src:
            raise ValueError(f"第 {index} 个补充画面缺少 src")
        start = float(item["start"])
        end = float(item["end"])
        if start < 0 or end <= start or end > duration + 1e-6:
            raise ValueError(f"第 {index} 个补充画面时间范围无效：{start}-{end}")
        source_start = float(item.get("source_start", 0.0))
        if source_start < 0:
            raise ValueError(f"第 {index} 个补充画面 source_start 不能为负数")
        volume = float(item.get("volume", 0.0))
        if volume < 0:
            raise ValueError(f"第 {index} 个补充画面 volume 不能为负数")
        normalized.append(
            {
                "src": src,
                "start": round(start, 3),
                "end": round(end, 3),
                "source_start": round(source_start, 3),
                "volume": volume,
                "fit": str(item.get("fit", "contain")),
            }
        )
    if not normalized:
        raise ValueError("至少需要一个补充画面")
    normalized.sort(key=lambda entry: entry["start"])
    for previous, current in zip(normalized, normalized[1:]):
        if current["start"] < previous["end"] - 1e-6:
            raise ValueError("补充画面时间窗不能重叠")
    return tuple(normalized)


def build_broll_insert_timeline(
    source: str,
    duration: float,
    brolls: Sequence[Any],
    *,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "补充画面",
    source_track_name: str = "原视频",
) -> Timeline:
    """在指定时间插入补充画面：主口播轨保持完整时长、原声与节奏不变。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    normalized = normalize_brolls(brolls, duration)
    clips = tuple(
        MediaClip(
            id=f"broll_{index}",
            src=entry["src"],
            start=entry["start"],
            duration=round(entry["end"] - entry["start"], 3),
            source_start=entry["source_start"],
            volume=entry["volume"],
            fit=entry["fit"],
            metadata={"broll": True},
        )
        for index, entry in enumerate(normalized, start=1)
    )
    broll_track = Track(
        name=track_name,
        kind="video",
        role="broll",
        clips=clips,
    )
    base = None
    from .overlay_kit import source_track

    base = source_track(
        source,
        duration,
        volume=1.0,
        track_name=source_track_name,
    )
    return compose_timeline(
        "补充画面插入",
        source,
        duration,
        (broll_track,),
        canvas=canvas,
        base_track=base,
        metadata={
            "composition": "broll-insert",
            "broll_count": len(clips),
            "broll_windows": [
                {"start": entry["start"], "end": entry["end"]}
                for entry in normalized
            ],
            "main_track_preserved": True,
        },
    )
