from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from ..components import Caption, SafeZone, TimelineBuilder
from ..core import Canvas, Cue, MediaClip, Timeline, Track
from ..themes import YANBO_THREE_COLOR, Theme
from .keyword_captions import KeywordCaptionInputError, parse_transcript_data


DEFAULT_KEEP_PAUSE = 0.2
DEFAULT_BREATH_MAX = 1.0
DEFAULT_SILENCE_NOISE = "-35dB"
DEFAULT_SILENCE_MIN = 0.3
DEFAULT_PAUSE_CANVAS = Canvas(width=1080, height=1920, fps=30)
CUT_REASONS = ("pause", "breath", "filler", "repeat_start")
_EPSILON = 1e-6
_PUNCTUATION_PATTERN = re.compile(
    r"[\s，。！？；：、,.!?;:\"'“”‘’（）()【】\[\]《》「」『』…—\-~·]+"
)
# 口癖词表：只用于识别“整句只有口癖”的片段，不切句内文字，避免吞字。
_FILLER_WORDS = (
    "嗯",
    "啊",
    "呃",
    "额",
    "唔",
    "哦",
    "噢",
    "那个",
    "这个",
    "就是",
    "然后",
    "就是说",
    "怎么说呢",
    "对吧",
    "你知道吧",
    "那个啥",
)
_SILENCE_START = re.compile(r"silence_start:\s*(-?\d+(?:\.\d+)?)")
_SILENCE_END = re.compile(r"silence_end:\s*(-?\d+(?:\.\d+)?)")


class PauseTighteningError(ValueError):
    """停顿收紧的输入、检测结果或切点计划不合法。"""


def normalize_text(text: str) -> str:
    return _PUNCTUATION_PATTERN.sub("", text).strip()


def is_filler_only(text: str) -> bool:
    """整句是否只由口癖词和标点组成；含实际内容时返回 False。"""
    remaining = normalize_text(text)
    if not remaining:
        return False
    changed = True
    while remaining and changed:
        changed = False
        for word in sorted(_FILLER_WORDS, key=len, reverse=True):
            if remaining.startswith(word):
                remaining = remaining[len(word):]
                changed = True
                break
    return not remaining


@dataclass(frozen=True)
class Cut:
    """从源视频中移除的一段范围。"""

    start: float
    end: float
    reason: str
    detail: str = ""
    text: str = ""

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start:
            raise PauseTighteningError(f"无效切点范围：{self.start}-{self.end}")
        if self.reason not in CUT_REASONS:
            raise PauseTighteningError(f"未知切点原因：{self.reason!r}")

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": round(self.start, 3),
            "end": round(self.end, 3),
            "duration": self.duration,
            "reason": self.reason,
            "detail": self.detail,
            "text": self.text,
        }


@dataclass(frozen=True)
class KeepRange:
    """保留的源素材范围及其在收紧后时间线上的位置。"""

    start: float
    end: float
    timeline_start: float

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start or self.timeline_start < 0:
            raise PauseTighteningError(
                f"无效保留范围：{self.start}-{self.end} @ {self.timeline_start}"
            )

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": round(self.start, 3),
            "end": round(self.end, 3),
            "duration": self.duration,
            "timeline_start": round(self.timeline_start, 3),
            "timeline_end": round(self.timeline_start + self.duration, 3),
        }


@dataclass(frozen=True)
class PauseTighteningPlan:
    """切点清单 + source range plan + 重映射后的字幕。"""

    source: str
    source_duration: float
    keep_pause: float
    keep_ranges: tuple[KeepRange, ...]
    cuts: tuple[Cut, ...]
    cues: tuple[Cue, ...] = ()

    @property
    def total_duration(self) -> float:
        if not self.keep_ranges:
            return 0.0
        last = self.keep_ranges[-1]
        return round(last.timeline_start + last.duration, 3)

    @property
    def removed_duration(self) -> float:
        return round(self.source_duration - self.total_duration, 3)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "ai-jianji/pause-plan@1",
            "source": self.source,
            "source_duration": self.source_duration,
            "keep_pause": self.keep_pause,
            "total_duration": self.total_duration,
            "removed_duration": self.removed_duration,
            "keep_ranges": [item.to_dict() for item in self.keep_ranges],
            "cuts": [item.to_dict() for item in self.cuts],
            "cues": [cue.to_dict() for cue in self.cues],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PauseTighteningPlan":
        if not isinstance(data, dict):
            raise PauseTighteningError("切点计划 JSON 根节点必须是对象")
        try:
            keep_ranges = tuple(
                KeepRange(
                    start=float(item["start"]),
                    end=float(item["end"]),
                    timeline_start=float(item["timeline_start"]),
                )
                for item in data["keep_ranges"]
            )
            cuts = tuple(
                Cut(
                    start=float(item["start"]),
                    end=float(item["end"]),
                    reason=str(item["reason"]),
                    detail=str(item.get("detail", "")),
                    text=str(item.get("text", "")),
                )
                for item in data.get("cuts", [])
            )
            cues = tuple(
                Cue(
                    str(item["id"]),
                    str(item["text"]),
                    float(item["start"]),
                    float(item["end"]),
                    metadata=dict(item.get("metadata") or {}),
                )
                for item in data.get("cues", [])
            )
            plan = cls(
                source=str(data["source"]),
                source_duration=float(data["source_duration"]),
                keep_pause=float(data.get("keep_pause", DEFAULT_KEEP_PAUSE)),
                keep_ranges=keep_ranges,
                cuts=cuts,
                cues=cues,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise PauseTighteningError(
                f"切点计划缺少必要字段或字段无效：{exc}"
            ) from exc
        validate_plan(plan)
        return plan


def validate_plan(plan: PauseTighteningPlan) -> None:
    if plan.source_duration <= 0:
        raise PauseTighteningError("源视频时长必须大于 0")
    if plan.keep_pause < 0:
        raise PauseTighteningError("keep_pause 不能为负数")
    if not plan.keep_ranges:
        raise PauseTighteningError("切点计划中没有可保留的片段")

    source_cursor = 0.0
    for keep in plan.keep_ranges:
        if keep.end > plan.source_duration + 1e-3:
            raise PauseTighteningError(
                f"保留片段超出源视频范围：{keep.start}-{keep.end} > {plan.source_duration}"
            )
        if keep.start < source_cursor - 1e-3:
            raise PauseTighteningError("保留片段在源时间上重叠或乱序")
        source_cursor = keep.end

    timeline_cursor = 0.0
    for keep in plan.keep_ranges:
        if abs(keep.timeline_start - timeline_cursor) > 1e-3:
            raise PauseTighteningError(
                f"保留片段的时间线起点不连续：{keep.timeline_start} != {timeline_cursor}"
            )
        timeline_cursor += keep.duration

    total = plan.total_duration
    previous_end = 0.0
    for cue in sorted(plan.cues, key=lambda item: item.start):
        if cue.end > total + 1e-3:
            raise PauseTighteningError(
                f"字幕片段 {cue.id} 超出收紧后时长：{cue.end} > {total}"
            )
        if cue.start < previous_end - 1e-3:
            raise PauseTighteningError(f"字幕片段 {cue.id} 与上一条重叠")
        previous_end = cue.end


def _validate_analysis_params(
    duration: float,
    keep_pause: float,
    breath_max: float,
) -> None:
    if duration <= 0:
        raise PauseTighteningError("视频时长必须大于 0")
    if keep_pause < 0:
        raise PauseTighteningError("keep_pause 不能为负数")
    if breath_max <= 0:
        raise PauseTighteningError("breath_max 必须大于 0")
    if breath_max < keep_pause:
        raise PauseTighteningError("breath_max 不能小于 keep_pause")


def _gap_reason(gap: float, breath_max: float) -> str:
    return "breath" if gap <= breath_max else "pause"


def _merge_cut_intervals(
    cuts: Sequence[Cut],
    duration: float,
) -> list[tuple[float, float]]:
    intervals = sorted(
        (max(0.0, cut.start), min(duration, cut.end))
        for cut in cuts
    )
    merged: list[tuple[float, float]] = []
    for start, end in intervals:
        if end <= start + _EPSILON:
            continue
        if merged and start <= merged[-1][1] + 1e-4:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _keep_ranges_from_cuts(
    cuts: Sequence[Cut],
    duration: float,
) -> tuple[KeepRange, ...]:
    merged = _merge_cut_intervals(cuts, duration)
    raw_keeps: list[tuple[float, float]] = []
    cursor = 0.0
    for start, end in merged:
        if start > cursor + 1e-4:
            raw_keeps.append((cursor, start))
        cursor = max(cursor, end)
    if duration > cursor + 1e-4:
        raw_keeps.append((cursor, duration))

    keeps: list[KeepRange] = []
    timeline_cursor = 0.0
    for start, end in raw_keeps:
        rounded_start = round(start, 3)
        rounded_end = round(end, 3)
        if rounded_end <= rounded_start:
            continue
        keeps.append(
            KeepRange(
                start=rounded_start,
                end=rounded_end,
                timeline_start=round(timeline_cursor, 3),
            )
        )
        timeline_cursor = round(timeline_cursor + (rounded_end - rounded_start), 3)
    return tuple(keeps)


def _map_captions(
    segments: Sequence[Any],
    keep_ranges: Sequence[KeepRange],
) -> tuple[Cue, ...]:
    cues: list[Cue] = []
    for index, keep in enumerate(keep_ranges, start=1):
        for segment in segments:
            overlap_start = max(segment.start, keep.start)
            overlap_end = min(segment.end, keep.end)
            if overlap_end - overlap_start <= 1e-4:
                continue
            target_start = round(
                keep.timeline_start + (overlap_start - keep.start),
                3,
            )
            target_end = round(
                keep.timeline_start + (overlap_end - keep.start),
                3,
            )
            if target_end <= target_start:
                continue
            whole = (
                abs(overlap_start - segment.start) <= 1e-4
                and abs(overlap_end - segment.end) <= 1e-4
            )
            cue_id = str(segment.id) if whole else f"{segment.id}-{index}"
            cues.append(
                Cue(
                    cue_id,
                    segment.text,
                    target_start,
                    target_end,
                    metadata={
                        "source_start": round(overlap_start, 3),
                        "source_end": round(overlap_end, 3),
                    },
                )
            )
    cues.sort(key=lambda item: item.start)
    return tuple(cues)


def plan_from_transcript(
    source: str | Path,
    duration: float,
    transcript: Any,
    *,
    keep_pause: float = DEFAULT_KEEP_PAUSE,
    breath_max: float = DEFAULT_BREATH_MAX,
    min_repeat_chars: int = 2,
) -> PauseTighteningPlan:
    """根据口播转写检测停顿、换气、整句口癖和重复开头，生成切点计划。"""
    _validate_analysis_params(duration, keep_pause, breath_max)
    try:
        segments = list(parse_transcript_data(transcript, duration, max_chars=0))
    except KeywordCaptionInputError as exc:
        raise PauseTighteningError(str(exc)) from exc

    cuts: list[Cut] = []
    removed_ids: set[str] = set()

    for segment in segments:
        if is_filler_only(segment.text):
            removed_ids.add(segment.id)
            cuts.append(
                Cut(
                    segment.start,
                    segment.end,
                    "filler",
                    detail=f"整句口癖：{segment.text}",
                    text=segment.text,
                )
            )

    kept_segments: list[Any] = []
    for segment in segments:
        if segment.id in removed_ids:
            continue
        normalized = normalize_text(segment.text)
        while kept_segments:
            previous = kept_segments[-1]
            previous_norm = normalize_text(previous.text)
            if (
                len(previous_norm) >= min_repeat_chars
                and len(normalized) >= len(previous_norm)
                and normalized.startswith(previous_norm)
            ):
                kept_segments.pop()
                removed_ids.add(previous.id)
                cuts.append(
                    Cut(
                        previous.start,
                        previous.end,
                        "repeat_start",
                        detail=f"重复开头，删除前一句：{previous.text}",
                        text=previous.text,
                    )
                )
            else:
                break
        kept_segments.append(segment)

    kept_segments.sort(key=lambda item: item.start)

    if kept_segments:
        first_start = kept_segments[0].start
        if first_start > keep_pause + _EPSILON:
            cut_end = first_start - keep_pause
            if cut_end > _EPSILON:
                cuts.append(
                    Cut(
                        0.0,
                        cut_end,
                        _gap_reason(first_start, breath_max),
                        detail=f"开头静音 {first_start:.2f}s，保留 {keep_pause:.2f}s",
                    )
                )
        for previous, current in zip(kept_segments, kept_segments[1:]):
            gap = current.start - previous.end
            if gap > keep_pause + _EPSILON:
                cut_start = previous.end + keep_pause / 2
                cut_end = current.start - keep_pause / 2
                if cut_end > cut_start + _EPSILON:
                    cuts.append(
                        Cut(
                            cut_start,
                            cut_end,
                            _gap_reason(gap, breath_max),
                            detail=f"停顿 {gap:.2f}s，保留 {keep_pause:.2f}s",
                        )
                    )
        last_end = kept_segments[-1].end
        trailing = duration - last_end
        if trailing > keep_pause + _EPSILON:
            cut_start = last_end + keep_pause
            if duration > cut_start + _EPSILON:
                cuts.append(
                    Cut(
                        cut_start,
                        duration,
                        _gap_reason(trailing, breath_max),
                        detail=f"结尾静音 {trailing:.2f}s，保留 {keep_pause:.2f}s",
                    )
                )

    cuts.sort(key=lambda item: item.start)
    keep_ranges = _keep_ranges_from_cuts(cuts, duration)
    cues = _map_captions(kept_segments, keep_ranges)
    plan = PauseTighteningPlan(
        source=str(source),
        source_duration=round(float(duration), 3),
        keep_pause=float(keep_pause),
        keep_ranges=keep_ranges,
        cuts=tuple(cuts),
        cues=cues,
    )
    validate_plan(plan)
    return plan


def detect_silences(
    source: str | Path,
    duration: float,
    *,
    noise: str = DEFAULT_SILENCE_NOISE,
    min_duration: float = DEFAULT_SILENCE_MIN,
    ffmpeg_bin: str = "ffmpeg",
) -> tuple[tuple[float, float], ...]:
    """用本地 ffmpeg silencedetect 检测静音区间；只做分析，不生成任何预览或代理。"""
    path = Path(source).expanduser()
    if not path.is_file():
        raise FileNotFoundError(path)
    executable = shutil.which(ffmpeg_bin)
    if executable is None:
        raise PauseTighteningError(
            "未找到 ffmpeg，无法在无转写时检测停顿；"
            "请提供 --transcript 口播转写或安装 ffmpeg"
        )
    command = [
        executable,
        "-hide_banner",
        "-nostats",
        "-i",
        str(path),
        "-vn",
        "-af",
        f"silencedetect=noise={noise}:d={min_duration}",
        "-f",
        "null",
        "-",
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise PauseTighteningError(f"ffmpeg 静音检测执行失败：{exc}") from exc
    if result.returncode != 0:
        raise PauseTighteningError(
            f"ffmpeg 静音检测失败：{result.stderr.strip()[-200:]}"
        )

    silences: list[tuple[float, float]] = []
    current_start: float | None = None
    for line in result.stderr.splitlines():
        start_match = _SILENCE_START.search(line)
        if start_match:
            current_start = max(0.0, float(start_match.group(1)))
            continue
        end_match = _SILENCE_END.search(line)
        if end_match and current_start is not None:
            end = min(float(duration), max(0.0, float(end_match.group(1))))
            if end > current_start + _EPSILON:
                silences.append((current_start, end))
            current_start = None
    if current_start is not None and duration > current_start + _EPSILON:
        silences.append((current_start, float(duration)))
    return tuple(silences)


def plan_from_silences(
    source: str | Path,
    duration: float,
    silences: Sequence[tuple[float, float]],
    *,
    keep_pause: float = DEFAULT_KEEP_PAUSE,
    breath_max: float = DEFAULT_BREATH_MAX,
) -> PauseTighteningPlan:
    """根据静音区间生成切点计划：每段停顿保留约 keep_pause 秒。"""
    _validate_analysis_params(duration, keep_pause, breath_max)
    cuts: list[Cut] = []
    for raw_start, raw_end in silences:
        start = max(0.0, min(float(raw_start), duration))
        end = max(0.0, min(float(raw_end), duration))
        silence = end - start
        if silence <= keep_pause + _EPSILON:
            continue
        reason = _gap_reason(silence, breath_max)
        if start <= 1e-3:
            cut_start, cut_end = 0.0, end - keep_pause
            detail = f"开头静音 {silence:.2f}s，保留 {keep_pause:.2f}s"
        elif end >= duration - 1e-3:
            cut_start, cut_end = start + keep_pause, duration
            detail = f"结尾静音 {silence:.2f}s，保留 {keep_pause:.2f}s"
        else:
            cut_start, cut_end = start + keep_pause / 2, end - keep_pause / 2
            detail = f"静音 {silence:.2f}s，保留 {keep_pause:.2f}s"
        cut_start = max(0.0, cut_start)
        cut_end = min(duration, cut_end)
        if cut_end > cut_start + _EPSILON:
            cuts.append(Cut(cut_start, cut_end, reason, detail=detail))
    cuts.sort(key=lambda item: item.start)
    keep_ranges = _keep_ranges_from_cuts(cuts, duration)
    plan = PauseTighteningPlan(
        source=str(source),
        source_duration=round(float(duration), 3),
        keep_pause=float(keep_pause),
        keep_ranges=keep_ranges,
        cuts=tuple(cuts),
        cues=(),
    )
    validate_plan(plan)
    return plan


def plan_from_audio(
    source: str | Path,
    duration: float,
    *,
    keep_pause: float = DEFAULT_KEEP_PAUSE,
    breath_max: float = DEFAULT_BREATH_MAX,
    noise: str = DEFAULT_SILENCE_NOISE,
    min_duration: float = DEFAULT_SILENCE_MIN,
    ffmpeg_bin: str = "ffmpeg",
) -> PauseTighteningPlan:
    """无转写时用本地静音检测生成切点计划。"""
    silences = detect_silences(
        source,
        duration,
        noise=noise,
        min_duration=min_duration,
        ffmpeg_bin=ffmpeg_bin,
    )
    return plan_from_silences(
        source,
        duration,
        silences,
        keep_pause=keep_pause,
        breath_max=breath_max,
    )


@dataclass(frozen=True)
class TightenedVideo:
    """把同一条源视频按保留范围切成多段原生片段，每段写入源素材入点。"""

    source: str
    keep_ranges: tuple[KeepRange, ...]
    track_name: str = "原视频"
    clip_prefix: str = "cut"

    def build(self) -> Track:
        if not self.keep_ranges:
            raise PauseTighteningError("TightenedVideo 至少需要一个保留片段")
        clips = []
        for index, keep in enumerate(self.keep_ranges, start=1):
            clips.append(
                MediaClip(
                    id=f"{self.clip_prefix}_{index:02d}",
                    src=self.source,
                    start=round(keep.timeline_start, 3),
                    duration=keep.duration,
                    source_start=round(keep.start, 3),
                    volume=1.0,
                    fit="contain",
                    metadata={
                        "cut_index": index,
                        "source_start": round(keep.start, 3),
                        "source_end": round(keep.end, 3),
                    },
                )
            )
        return Track(
            name=self.track_name,
            kind="video",
            role="source",
            clips=tuple(clips),
        )


def build_pause_tightening_timeline(
    plan: PauseTighteningPlan,
    *,
    canvas: Canvas = DEFAULT_PAUSE_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
    include_captions: bool = True,
    name: str = "口播停顿收紧",
    track_name: str = "原视频",
    caption_track_name: str = "口播字幕",
) -> Timeline:
    """把切点计划转成统一 Timeline：原生多段视频轨 + 重映射后的字幕轨。"""
    validate_plan(plan)
    builder = TimelineBuilder(name, canvas, safe_zone=SafeZone()).add(
        TightenedVideo(
            source=plan.source,
            keep_ranges=plan.keep_ranges,
            track_name=track_name,
        )
    )
    if include_captions and plan.cues:
        builder.add(
            Caption(
                plan.cues,
                theme=theme,
                track_name=caption_track_name,
                prefix="speech",
            )
        )
    return builder.build(
        duration=plan.total_duration,
        metadata={
            "composition": "pause-tightening",
            "theme": theme.name,
            "source_duration": plan.source_duration,
            "keep_pause": plan.keep_pause,
            "cut_count": len(plan.cuts),
            "keep_range_count": len(plan.keep_ranges),
            "caption_count": len(plan.cues) if include_captions else 0,
        },
    )


def pause_tightening_summary(plan: PauseTighteningPlan) -> dict[str, Any]:
    reasons: dict[str, int] = {}
    for cut in plan.cuts:
        reasons[cut.reason] = reasons.get(cut.reason, 0) + 1
    return {
        "source_duration_seconds": round(plan.source_duration, 3),
        "tightened_duration_seconds": plan.total_duration,
        "removed_seconds": plan.removed_duration,
        "keep_pause_seconds": plan.keep_pause,
        "cut_count": len(plan.cuts),
        "cuts_by_reason": reasons,
        "keep_range_count": len(plan.keep_ranges),
        "caption_count": len(plan.cues),
        "cuts": [cut.to_dict() for cut in plan.cuts],
        "keep_ranges": [keep.to_dict() for keep in plan.keep_ranges],
        "captions": [cue.to_dict() for cue in plan.cues],
    }


def load_pause_plan(path: str | Path) -> PauseTighteningPlan:
    """读取切点计划 JSON，或包含 ``plan`` 字段的 dry-run 报告。"""
    file_path = Path(path).expanduser()
    try:
        data = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PauseTighteningError(f"无法读取切点计划：{file_path}") from exc
    if isinstance(data, dict) and isinstance(data.get("plan"), dict):
        data = data["plan"]
    return PauseTighteningPlan.from_dict(data)
