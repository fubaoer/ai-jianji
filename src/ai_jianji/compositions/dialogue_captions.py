from __future__ import annotations

from typing import Any, Sequence

from ..core import Canvas, TextCue, Timeline, Track
from ..themes import YANBO_THREE_COLOR, Theme
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline, make_style


LAYOUTS = ("left-right", "top-bottom")


def parse_dialogue_segments(
    data: Any,
    duration: float,
    *,
    default_speaker: str = "A",
) -> dict[str, list[tuple[str, str, float, float]]]:
    """解析带 speaker 的口播转写；返回按说话人分组、全局去重叠后的字幕片段。"""
    if duration <= 0:
        raise ValueError("视频时长必须大于 0")
    if not isinstance(data, dict) or not isinstance(data.get("segments"), list):
        raise ValueError("口播转写 JSON 必须包含 segments 数组")
    speakers: dict[str, list[tuple[str, str, float, float]]] = {}
    previous_end = 0.0
    for index, segment in enumerate(data["segments"], start=1):
        if not isinstance(segment, dict):
            continue
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        try:
            raw_start = float(segment.get("start", 0.0))
            raw_end = float(segment.get("end", raw_start))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"口播转写第 {index} 段的时间戳无效") from exc
        start = max(previous_end, raw_start)
        end = min(float(duration), raw_end)
        if end <= start:
            continue
        speaker = str(segment.get("speaker") or default_speaker).strip() or default_speaker
        cue_id = str(segment.get("id") or index)
        speakers.setdefault(speaker, []).append(
            (cue_id, text, round(start, 3), round(end, 3))
        )
        previous_end = end
    if not speakers:
        raise ValueError("口播转写中没有可用的带说话人句子")
    if len(speakers) > 2:
        raise ValueError("dialogue-captions 当前只支持最多两位说话人")
    return speakers


def build_dialogue_captions_timeline(
    source: str,
    duration: float,
    transcript: Any,
    *,
    layout: str = "left-right",
    theme: Theme = YANBO_THREE_COLOR,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
) -> Timeline:
    """双人对话字幕：按说话人分两条原生文字轨，按左右或上下分区显示。"""
    if layout not in LAYOUTS:
        raise ValueError(f"layout 只支持 {' / '.join(LAYOUTS)}")
    speakers = parse_dialogue_segments(transcript, duration)
    names = list(speakers.keys())
    colors = ("#FFFFFF", theme.palette.role("yellow"))
    tracks: list[Track] = []
    caption_count = 0
    for index, name in enumerate(names):
        if layout == "left-right":
            x = -0.48 if index == 0 else 0.48
            y = -0.82
            max_width = 0.42
        else:
            x = 0.0
            y = 0.16 if index == 0 else -0.82
            max_width = 0.82
        style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=theme.body_size,
            color=colors[index],
            stroke_width=theme.stroke_width,
            x=x,
            y=y,
            align=1,
            auto_wrapping=True,
            max_line_width=max_width,
        )
        role = f"speaker_{index + 1}_captions"
        cues = tuple(
            TextCue(
                id=f"speaker{index + 1}:{cue_id}",
                text=text,
                start=start,
                end=end,
                style=style,
                role=role,
                metadata={"speaker": name},
            )
            for cue_id, text, start, end in speakers[name]
        )
        caption_count += len(cues)
        tracks.append(
            Track(
                name=f"说话人{name}字幕",
                kind="text",
                role=role,
                clips=cues,
            )
        )
    return compose_timeline(
        "双人对话字幕",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "dialogue-captions",
            "layout": layout,
            "speakers": names,
            "speaker_count": len(names),
            "caption_count": caption_count,
        },
    )
