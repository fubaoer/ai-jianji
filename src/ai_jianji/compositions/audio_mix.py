from __future__ import annotations

from typing import Any, Sequence

from ..components import Audio
from ..core import Canvas, Keyframe, Timeline, Track
from .keyword_captions import parse_transcript_data
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline, source_track


def ducking_keyframes(
    duration: float,
    base_volume: float,
    duck_ranges: Sequence[tuple[float, float]],
    *,
    duck_level: float = 0.35,
    ramp: float = 0.15,
) -> tuple[Keyframe, ...]:
    """根据口播区间生成原生音量关键帧：口播时压低 BGM，间隙恢复。"""
    if not duck_ranges:
        return ()
    duck_volume = round(base_volume * duck_level, 4)
    events: list[tuple[float, float]] = [(0.0, base_volume)]
    for raw_start, raw_end in sorted(duck_ranges):
        start = max(0.0, min(float(raw_start), duration))
        end = max(start, min(float(raw_end), duration))
        if end - start <= 1e-4:
            continue
        events.append((max(0.0, start - ramp), base_volume))
        events.append((start, duck_volume))
        events.append((end, duck_volume))
        events.append((min(duration, end + ramp), base_volume))
    events.append((duration, base_volume))
    merged: dict[float, float] = {}
    for offset, value in events:
        offset = round(offset, 3)
        if 0.0 <= offset <= round(duration, 3):
            merged[offset] = value
    ordered = sorted(merged.items())
    return tuple(Keyframe("volume", offset, value) for offset, value in ordered)


def duck_ranges_from_transcript(
    transcript: Any,
    duration: float,
) -> tuple[tuple[float, float], ...]:
    segments = parse_transcript_data(transcript, duration, max_chars=0)
    return tuple((segment.start, segment.end) for segment in segments)


def normalize_sfx(
    sfx: Sequence[Any],
    duration: float,
) -> tuple[dict[str, Any], ...]:
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(sfx, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {index} 个音效必须是对象")
        src = str(item.get("src") or "").strip()
        if not src:
            raise ValueError(f"第 {index} 个音效缺少 src")
        start = float(item.get("start", 0.0))
        if start < 0 or start >= duration:
            raise ValueError(f"第 {index} 个音效开始时间超出视频范围：{start}")
        volume = float(item.get("volume", 0.8))
        if volume < 0:
            raise ValueError(f"第 {index} 个音效 volume 不能为负数")
        source_start = float(item.get("source_start", 0.0))
        if source_start < 0:
            raise ValueError(f"第 {index} 个音效 source_start 不能为负数")
        length = item.get("duration")
        length = float(length) if length is not None else duration - start
        length = min(length, duration - start)
        if length <= 0:
            raise ValueError(f"第 {index} 个音效时长无效")
        fade_in = max(0.0, float(item.get("fade_in", 0.0)))
        fade_out = max(0.0, float(item.get("fade_out", 0.0)))
        normalized.append(
            {
                "src": src,
                "start": round(start, 3),
                "duration": round(length, 3),
                "source_start": round(source_start, 3),
                "volume": volume,
                "fade_in": min(fade_in, length / 2),
                "fade_out": min(fade_out, length / 2),
            }
        )
    return tuple(normalized)


def build_bgm_sfx_timeline(
    source: str,
    duration: float,
    *,
    bgm: str | None = None,
    bgm_volume: float = 0.25,
    bgm_fade_in: float = 1.0,
    bgm_fade_out: float = 1.5,
    bgm_source_start: float = 0.0,
    bgm_duration: float | None = None,
    duck_ranges: Sequence[tuple[float, float]] = (),
    duck_level: float = 0.35,
    sfx: Sequence[Any] = (),
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
) -> Timeline:
    """BGM + 音效：独立原生音频轨，支持淡入淡出与按口播区间自动压低 BGM。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    if bgm_volume < 0:
        raise ValueError("bgm_volume 不能为负数")
    if not 0.0 < duck_level <= 1.0:
        raise ValueError("duck_level 必须在 (0, 1] 之间")
    tracks: list[Track] = []
    metadata: dict[str, Any] = {
        "composition": "bgm-sfx",
        "has_bgm": bgm is not None,
        "has_sfx": bool(sfx),
        "ducking": False,
    }
    if bgm:
        if bgm_fade_in < 0 or bgm_fade_out < 0:
            raise ValueError("BGM 淡入淡出时长不能为负数")
        if bgm_source_start < 0:
            raise ValueError("bgm_source_start 不能为负数")
        bgm_len = duration if bgm_duration is None else min(float(bgm_duration), duration)
        if bgm_len <= 0:
            raise ValueError("BGM 时长必须大于 0")
        fade_in = min(bgm_fade_in, bgm_len / 2)
        fade_out = min(bgm_fade_out, bgm_len / 2)
        effective_duck = [
            (max(0.0, float(s)), min(bgm_len, float(e)))
            for s, e in duck_ranges
            if min(bgm_len, float(e)) > max(0.0, float(s))
        ]
        keyframes = (
            ducking_keyframes(
                bgm_len,
                bgm_volume,
                effective_duck,
                duck_level=duck_level,
            )
            if effective_duck
            else ()
        )
        tracks.append(
            Audio(
                src=bgm,
                clip_id="bgm",
                track_name="背景音乐",
                start=0.0,
                duration=round(bgm_len, 3),
                source_start=bgm_source_start,
                volume=bgm_volume,
                fade_in=fade_in,
                fade_out=fade_out,
                keyframes=keyframes,
                metadata={"ducking": bool(keyframes), "duck_level": duck_level},
            ).build()
        )
        metadata.update(
            {
                "bgm_volume": bgm_volume,
                "bgm_fade_in": round(fade_in, 3),
                "bgm_fade_out": round(fade_out, 3),
                "ducking": bool(keyframes),
                "duck_ranges": [
                    {"start": round(s, 3), "end": round(e, 3)}
                    for s, e in effective_duck
                ],
                "duck_level": duck_level,
                "bgm_keyframe_count": len(keyframes),
            }
        )
    normalized_sfx = normalize_sfx(sfx, duration)
    for index, entry in enumerate(normalized_sfx, start=1):
        tracks.append(
            Audio(
                src=entry["src"],
                clip_id=f"sfx_{index}",
                track_name=f"音效{index}",
                start=entry["start"],
                duration=entry["duration"],
                source_start=entry["source_start"],
                volume=entry["volume"],
                fade_in=entry["fade_in"],
                fade_out=entry["fade_out"],
                metadata={"sfx": True},
            ).build()
        )
    metadata["sfx_count"] = len(normalized_sfx)
    base = source_track(source, duration, volume=1.0)
    return compose_timeline(
        "BGM 与音效",
        source,
        duration,
        tracks,
        canvas=canvas,
        base_track=base,
        metadata=metadata,
    )
