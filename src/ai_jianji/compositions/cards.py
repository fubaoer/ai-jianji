from __future__ import annotations

import re
from dataclasses import replace
from typing import Any, Sequence

from ..core import (
    Canvas,
    ClipTransform,
    Keyframe,
    MaskSpec,
    MediaClip,
    TextCue,
    TextStyle,
    Timeline,
    Track,
)
from ..themes import YANBO_THREE_COLOR, Theme
from .keyword_captions import parse_transcript_data
from .overlay_kit import (
    DEFAULT_OVERLAY_CANVAS,
    compose_timeline,
    make_style,
    solid_clip,
    solid_track,
    text_track,
    theme_style,
)


_CLAUSE_SPLIT = re.compile(r"[，。！？；：、,.!?;:\s]+")
_PUNCT = "，。！？；：、,.!?;:…"


def _clean(text: str) -> str:
    return str(text or "").strip().strip(_PUNCT).strip()


def _short(text: str, limit: int) -> str:
    cleaned = _clean(text)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"


def _window(start: float, end: float | None, duration: float) -> tuple[float, float]:
    start = max(0.0, float(start))
    end = float(duration) if end is None else min(float(end), float(duration))
    if end <= start:
        raise ValueError(f"时间窗口无效：{start}-{end}（视频时长 {duration}）")
    return round(start, 3), round(end, 3)


def _clip_or_none(value: float, duration: float) -> float:
    return round(max(0.0, min(float(value), float(duration))), 3)


def _solid_plate_clip(
    clip_id: str,
    color: str,
    start: float,
    end: float,
    *,
    x: float,
    y: float,
    scale_x: float,
    scale_y: float,
    alpha: float = 1.0,
    mask: MaskSpec | None = None,
    keyframes: Sequence[Keyframe] = (),
) -> MediaClip:
    return solid_clip(
        clip_id,
        color,
        start,
        end,
        x=x,
        y=y,
        scale_x=scale_x,
        scale_y=scale_y,
        alpha=alpha,
        width=1080,
        height=1920,
        mask=mask,
        keyframes=keyframes,
    )


# ---------------------------------------------------------------------------
# summary-card
# ---------------------------------------------------------------------------


def summary_from_transcript(
    data: Any,
    duration: float,
    *,
    max_points: int = 4,
) -> dict[str, Any]:
    """从口播转写确定性提炼静态标题、摘要与 2-4 条要点（不改写、不新增文案）。"""
    segments = parse_transcript_data(data, duration, max_chars=0)
    if not segments:
        raise ValueError("转写中没有可用于提炼的句子")
    first_text = segments[0].text
    title = _short(_CLAUSE_SPLIT.split(first_text)[0], 18)
    summary = _short(first_text, 40)
    candidates = list(segments[1:]) or list(segments)
    ranked = sorted(
        enumerate(candidates),
        key=lambda pair: (-len(_clean(pair[1].text)), pair[0]),
    )[:max_points]
    points = [
        _short(segment.text, 22)
        for _, segment in sorted(ranked, key=lambda pair: pair[0])
    ]
    points = [point for point in points if point]
    if not points:
        points = [title]
    return {"title": title, "summary": summary, "points": points}


def build_summary_card_timeline(
    source: str,
    duration: float,
    *,
    title: str,
    summary: str | None = None,
    points: Sequence[str] = (),
    start: float = 0.0,
    end: float | None = None,
    background_image: str | None = None,
    background_color: str = "#000000",
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """静态摘要卡片：背景板（纯色或图片）+ 原生标题/摘要/要点文字轨。"""
    window_start, window_end = _window(start, end, duration)
    title = _clean(title)
    if not title:
        raise ValueError("summary-card 需要标题")
    point_list = [point for point in (_clean(item) for item in points) if point]
    if len(point_list) > 4:
        raise ValueError("summary-card 最多支持 4 条要点")
    if not point_list:
        raise ValueError("summary-card 至少需要 1 条要点")

    if background_image:
        background = MediaClip(
            id="summary_card_background",
            src=background_image,
            start=window_start,
            duration=round(window_end - window_start, 3),
            volume=0.0,
            fit="contain",
        )
        background_track = Track(
            name="卡片背景板",
            kind="video",
            role="card_background",
            clips=(background,),
        )
    else:
        background_track = solid_track(
            "卡片背景板",
            "card_background",
            (
                _solid_plate_clip(
                    "summary_card_background",
                    background_color,
                    window_start,
                    window_end,
                    x=0.0,
                    y=0.0,
                    scale_x=1.0,
                    scale_y=1.0,
                ),
            ),
        )

    title_style = theme_style(
        theme,
        role="title",
        y=0.55,
        size=16.0,
        bold=True,
        max_line_width=0.86,
    )
    tracks: list[Track] = [
        background_track,
        text_track(
            "标题",
            "card_title",
            "card_title",
            [("title", title, window_start, window_end, title_style)],
        ),
    ]
    if summary and _clean(summary):
        summary_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=9.5,
            y=0.28,
            max_line_width=0.84,
        )
        tracks.append(
            text_track(
                "摘要",
                "card_summary",
                "card_summary",
                [
                    (
                        "summary",
                        _clean(summary),
                        window_start,
                        window_end,
                        summary_style,
                    )
                ],
            )
        )

    point_tops = [0.05, -0.13, -0.31, -0.49]
    for index, point in enumerate(point_list):
        point_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=9.0,
            y=point_tops[index],
            max_line_width=0.84,
        )
        tracks.append(
            text_track(
                f"要点{index + 1}",
                "card_point",
                f"card_point{index + 1}",
                [
                    (
                        f"point{index + 1}",
                        f"• {point}",
                        window_start,
                        window_end,
                        point_style,
                    )
                ],
            )
        )
    return compose_timeline(
        "静态摘要卡片",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "summary-card",
            "window_start": window_start,
            "window_end": window_end,
            "point_count": len(point_list),
            "background": "image" if background_image else background_color,
        },
    )


# ---------------------------------------------------------------------------
# opening-hook
# ---------------------------------------------------------------------------


def build_opening_hook_timeline(
    source: str,
    duration: float,
    *,
    hook: str,
    subhook: str | None = None,
    tag: str | None = None,
    hook_duration: float = 3.0,
    start: float = 0.0,
    scrim_alpha: float = 0.42,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """开头标题/钩子包装：只叠加原生文字与遮罩，不剪原视频、不改原声。"""
    hook = _clean(hook)
    if not hook:
        raise ValueError("opening-hook 需要钩子文案")
    if hook_duration <= 0:
        raise ValueError("hook_duration 必须大于 0")
    start = max(0.0, float(start))
    end = min(float(duration), start + float(hook_duration))
    if end <= start:
        raise ValueError("钩子时间窗口超出视频时长")
    tracks: list[Track] = []
    if scrim_alpha > 0:
        tracks.append(
            solid_track(
                "开场遮罩",
                "hook_scrim",
                (
                    _solid_plate_clip(
                        "hook_scrim",
                        "#000000",
                        start,
                        end,
                        x=0.0,
                        y=0.0,
                        scale_x=1.0,
                        scale_y=1.0,
                        alpha=min(1.0, float(scrim_alpha)),
                    ),
                ),
            )
        )
    hook_style = replace(
        theme.title_style(),
        size=18.0,
        bold=True,
        transform_y=0.08,
        max_line_width=0.86,
    )
    tracks.append(
        text_track(
            "开场钩子",
            "hook_title",
            "hook_title",
            [("hook", hook, start, end, hook_style)],
        )
    )
    if subhook and _clean(subhook):
        sub_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=10.5,
            y=-0.08,
            max_line_width=0.84,
        )
        tracks.append(
            text_track(
                "开场副标题",
                "hook_subtitle",
                "hook_subtitle",
                [("subhook", _clean(subhook), start, end, sub_style)],
            )
        )
    if tag and _clean(tag):
        tag_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=8.0,
            color=theme.palette.role("yellow"),
            y=0.52,
            bold=True,
            max_line_width=0.8,
        )
        tracks.append(
            text_track(
                "开场标签",
                "hook_tag",
                "hook_tag",
                [("tag", _clean(tag), start, end, tag_style)],
            )
        )
    return compose_timeline(
        "开场钩子包装",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "opening-hook",
            "window_start": round(start, 3),
            "window_end": round(end, 3),
            "hook_duration": round(end - start, 3),
            "source_preserved": True,
        },
    )


# ---------------------------------------------------------------------------
# chapter-title
# ---------------------------------------------------------------------------


def normalize_chapters(
    chapters: Sequence[Any],
    duration: float,
) -> tuple[tuple[float, float, str, str], ...]:
    """章节输入接受 dict（start/end/title/subtitle）或 (start,end,title[,subtitle])。"""
    normalized: list[tuple[float, float, str, str]] = []
    for index, item in enumerate(chapters, start=1):
        if isinstance(item, dict):
            start = float(item["start"])
            end = float(item["end"])
            title = _clean(str(item.get("title") or ""))
            subtitle = _clean(str(item.get("subtitle") or ""))
        else:
            values = list(item)
            if len(values) < 3:
                raise ValueError(f"第 {index} 个章节至少需要 start/end/title")
            start, end, title = float(values[0]), float(values[1]), _clean(str(values[2]))
            subtitle = _clean(str(values[3])) if len(values) > 3 else ""
        if not title:
            raise ValueError(f"第 {index} 个章节缺少标题")
        if start < 0 or end <= start or end > duration + 1e-6:
            raise ValueError(f"第 {index} 个章节时间范围无效：{start}-{end}")
        normalized.append((round(start, 3), round(end, 3), title, subtitle))
    if not normalized:
        raise ValueError("至少需要一个章节")
    normalized.sort(key=lambda item: item[0])
    for previous, current in zip(normalized, normalized[1:]):
        if current[0] < previous[1] - 1e-6:
            raise ValueError("章节时间范围不能重叠")
    return tuple(normalized)


def build_chapter_title_timeline(
    source: str,
    duration: float,
    chapters: Sequence[Any],
    *,
    bar: bool = True,
    bar_color: str = "#000000",
    bar_alpha: float = 0.62,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """章节标题/栏目条：顶部常驻栏目条 + 按章节切换的原生标题与副标题轨。"""
    items = normalize_chapters(chapters, duration)
    tracks: list[Track] = []
    if bar:
        tracks.append(
            solid_track(
                "栏目条",
                "chapter_bar",
                (
                    _solid_plate_clip(
                        "chapter_bar",
                        bar_color,
                        0.0,
                        duration,
                        x=0.0,
                        y=0.62,
                        scale_x=1.0,
                        scale_y=0.16,
                        alpha=bar_alpha,
                    ),
                ),
            )
        )
    title_style = make_style(
        font=theme.font,
        font_fallbacks=theme.font_fallbacks,
        size=10.5,
        y=0.62,
        bold=True,
        max_line_width=0.82,
    )
    tracks.append(
        text_track(
            "章节标题",
            "chapter_title",
            "chapter_title",
            [
                (f"chapter{index}", title, start, end, title_style)
                for index, (start, end, title, _) in enumerate(items, start=1)
            ],
        )
    )
    subtitles = [
        (index, start, end, subtitle)
        for index, (start, end, _, subtitle) in enumerate(items, start=1)
        if subtitle
    ]
    if subtitles:
        subtitle_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=7.5,
            color="#E5E7EB",
            y=0.54,
            max_line_width=0.82,
        )
        tracks.append(
            text_track(
                "章节副标题",
                "chapter_subtitle",
                "chapter_subtitle",
                [
                    (f"chapter{index}", subtitle, start, end, subtitle_style)
                    for index, start, end, subtitle in subtitles
                ],
            )
        )
    return compose_timeline(
        "章节标题与栏目条",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "chapter-title",
            "chapter_count": len(items),
            "has_bar": bool(bar),
        },
    )


# ---------------------------------------------------------------------------
# quote-card
# ---------------------------------------------------------------------------


def build_quote_card_timeline(
    source: str,
    duration: float,
    *,
    quote: str,
    start: float,
    end: float,
    attribution: str | None = None,
    position_y: float = 0.0,
    background_color: str = "#000000",
    background_image: str | None = None,
    accent_color: str = "#FFD400",
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """金句/引用卡片：背景板 + 强调线 + 原生金句轨 + 出处轨。"""
    quote = _clean(quote)
    if not quote:
        raise ValueError("quote-card 需要金句文案")
    window_start, window_end = _window(start, end, duration)
    if background_image:
        plate = MediaClip(
            id="quote_card_background",
            src=background_image,
            start=window_start,
            duration=round(window_end - window_start, 3),
            volume=0.0,
            fit="contain",
            transform=ClipTransform(y=position_y, scale_x=0.86, scale_y=0.86),
        )
        plate_track = Track(
            name="金句底板",
            kind="video",
            role="quote_background",
            clips=(plate,),
        )
    else:
        plate_track = solid_track(
            "金句底板",
            "quote_background",
            (
                _solid_plate_clip(
                    "quote_card_background",
                    background_color,
                    window_start,
                    window_end,
                    x=0.0,
                    y=position_y,
                    scale_x=0.86,
                    scale_y=0.44,
                    alpha=0.92,
                ),
            ),
        )
    accent_track = solid_track(
        "金句强调线",
        "quote_accent",
        (
            _solid_plate_clip(
                "quote_accent",
                accent_color,
                window_start,
                window_end,
                x=-0.72,
                y=position_y,
                scale_x=0.035,
                scale_y=0.36,
            ),
        ),
    )
    quote_style = make_style(
        font=theme.font,
        font_fallbacks=theme.font_fallbacks,
        size=13.0,
        y=position_y + 0.04,
        bold=True,
        max_line_width=0.72,
    )
    tracks: list[Track] = [
        plate_track,
        accent_track,
        text_track(
            "金句",
            "quote_text",
            "quote",
            [("quote", f"“{quote}”", window_start, window_end, quote_style)],
        ),
    ]
    if attribution and _clean(attribution):
        attribution_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=8.5,
            color=theme.palette.role("yellow"),
            y=position_y - 0.13,
            max_line_width=0.7,
        )
        tracks.append(
            text_track(
                "金句出处",
                "quote_attribution",
                "quote_attribution",
                [
                    (
                        "attribution",
                        f"—— {_clean(attribution)}",
                        window_start,
                        window_end,
                        attribution_style,
                    )
                ],
            )
        )
    return compose_timeline(
        "金句卡片",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "quote-card",
            "window_start": window_start,
            "window_end": window_end,
        },
    )


# ---------------------------------------------------------------------------
# key-point-popup
# ---------------------------------------------------------------------------


def build_key_point_popup_timeline(
    source: str,
    duration: float,
    *,
    keyword: str,
    start: float,
    end: float,
    label: str | None = None,
    color_role: str = "yellow",
    position_x: float = 0.0,
    position_y: float = 0.35,
    pop: bool = True,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """关键词/数字/结论弹窗：圆角底板（原生蒙版）+ 原生文字轨 + 可选缩放关键帧。"""
    keyword = _clean(keyword)
    if not keyword:
        raise ValueError("key-point-popup 需要关键词或结论文案")
    window_start, window_end = _window(start, end, duration)
    color = theme.palette.role(color_role)
    mask = MaskSpec(type="矩形", size=0.88, rect_width=0.95, round_corner=50.0)
    keyframes: tuple[Keyframe, ...] = ()
    if pop:
        keyframes = (
            Keyframe("uniform_scale", 0.0, 0.85),
            Keyframe("uniform_scale", 0.18, 1.0),
        )
    plate = solid_clip(
        "key_point_plate",
        color,
        window_start,
        window_end,
        x=position_x,
        y=position_y,
        width=620,
        height=132,
        mask=mask,
        keyframes=keyframes,
    )
    text_style = make_style(
        font=theme.font,
        font_fallbacks=theme.font_fallbacks,
        size=11.5,
        color="#111111",
        stroke_width=0.0,
        x=position_x,
        y=position_y,
        bold=True,
        max_line_width=0.56,
    )
    tracks: list[Track] = [
        solid_track("强调底板", "keypoint_plate", (plate,)),
        text_track(
            "强调文字",
            "keypoint_text",
            "keypoint",
            [("keyword", keyword, window_start, window_end, text_style)],
        ),
    ]
    if label and _clean(label):
        label_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=7.5,
            color=theme.palette.role("yellow"),
            x=position_x,
            y=min(0.95, position_y + 0.085),
            max_line_width=0.6,
        )
        tracks.append(
            text_track(
                "强调标签",
                "keypoint_label",
                "keypoint_label",
                [("label", _clean(label), window_start, window_end, label_style)],
            )
        )
    return compose_timeline(
        "重点弹窗",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "key-point-popup",
            "window_start": window_start,
            "window_end": window_end,
            "color_role": color_role,
            "pop_keyframes": bool(pop),
        },
    )


# ---------------------------------------------------------------------------
# comparison-card
# ---------------------------------------------------------------------------


def build_comparison_card_timeline(
    source: str,
    duration: float,
    *,
    left_title: str,
    left_items: Sequence[str],
    right_title: str,
    right_items: Sequence[str],
    start: float = 0.0,
    end: float | None = None,
    left_color: str = "#4DA3FF",
    right_color: str = "#FF5A4A",
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """A/B 对比卡片：左右两块底板 + 各自标题与要点原生文字轨。"""
    window_start, window_end = _window(start, end, duration)
    left_title, right_title = _clean(left_title), _clean(right_title)
    if not left_title or not right_title:
        raise ValueError("comparison-card 需要左右两侧标题")
    left_list = [_clean(item) for item in left_items if _clean(item)][:4]
    right_list = [_clean(item) for item in right_items if _clean(item)][:4]
    if not left_list or not right_list:
        raise ValueError("comparison-card 左右两侧至少各需要 1 条内容")

    tracks: list[Track] = [
        solid_track(
            "左侧底板",
            "comparison_left_plate",
            (
                _solid_plate_clip(
                    "comparison_left_plate",
                    "#111827",
                    window_start,
                    window_end,
                    x=-0.5,
                    y=0.0,
                    scale_x=0.44,
                    scale_y=0.5,
                    alpha=0.92,
                ),
            ),
        ),
        solid_track(
            "右侧底板",
            "comparison_right_plate",
            (
                _solid_plate_clip(
                    "comparison_right_plate",
                    "#1F2937",
                    window_start,
                    window_end,
                    x=0.5,
                    y=0.0,
                    scale_x=0.44,
                    scale_y=0.5,
                    alpha=0.92,
                ),
            ),
        ),
    ]
    title_style_left = make_style(
        font=theme.font,
        font_fallbacks=theme.font_fallbacks,
        size=12.0,
        color=left_color,
        x=-0.5,
        y=0.36,
        bold=True,
        max_line_width=0.4,
    )
    title_style_right = make_style(
        font=theme.font,
        font_fallbacks=theme.font_fallbacks,
        size=12.0,
        color=right_color,
        x=0.5,
        y=0.36,
        bold=True,
        max_line_width=0.4,
    )
    tracks.append(
        text_track(
            "左侧标题",
            "comparison_left_title",
            "comparison_left_title",
            [("left", left_title, window_start, window_end, title_style_left)],
        )
    )
    tracks.append(
        text_track(
            "右侧标题",
            "comparison_right_title",
            "comparison_right_title",
            [("right", right_title, window_start, window_end, title_style_right)],
        )
    )
    for side, items, x, color, role in (
        ("左侧要点", left_list, -0.5, "#FFFFFF", "comparison_left_items"),
        ("右侧要点", right_list, 0.5, "#FFFFFF", "comparison_right_items"),
    ):
        style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=8.5,
            color=color,
            x=x,
            y=0.12,
            max_line_width=0.4,
        )
        tracks.append(
            text_track(
                side,
                role,
                "comparison_left" if role.endswith("left_items") else "comparison_right",
                [
                    (
                        "items",
                        "\n".join(f"• {item}" for item in items),
                        window_start,
                        window_end,
                        style,
                    )
                ],
            )
        )
    vs_style = make_style(
        font=theme.font,
        font_fallbacks=theme.font_fallbacks,
        size=10.0,
        x=0.0,
        y=0.0,
        bold=True,
        max_line_width=0.2,
    )
    tracks.append(
        text_track(
            "对比标识",
            "comparison_vs",
            "comparison_vs",
            [("vs", "VS", window_start, window_end, vs_style)],
        )
    )
    return compose_timeline(
        "对比卡片",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "comparison-card",
            "window_start": window_start,
            "window_end": window_end,
            "left_count": len(left_list),
            "right_count": len(right_list),
        },
    )


# ---------------------------------------------------------------------------
# step-card
# ---------------------------------------------------------------------------


def normalize_steps(steps: Sequence[Any]) -> tuple[tuple[str, str], ...]:
    normalized: list[tuple[str, str]] = []
    for index, item in enumerate(steps, start=1):
        if isinstance(item, dict):
            title = _clean(str(item.get("title") or item.get("text") or ""))
            detail = _clean(str(item.get("detail") or ""))
        elif isinstance(item, (tuple, list)):
            title = _clean(str(item[0])) if item else ""
            detail = _clean(str(item[1])) if len(item) > 1 else ""
        else:
            title = _clean(str(item))
            detail = ""
        if not title:
            raise ValueError(f"第 {index} 个步骤缺少标题")
        normalized.append((title, detail))
    if not normalized:
        raise ValueError("至少需要一个步骤")
    if len(normalized) > 5:
        raise ValueError("step-card 最多支持 5 个步骤")
    return tuple(normalized)


def build_step_card_timeline(
    source: str,
    duration: float,
    steps: Sequence[Any],
    *,
    title: str | None = None,
    start: float = 0.0,
    end: float | None = None,
    accent_color: str = "#4DA3FF",
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """编号步骤/清单卡片：行底板 + 圆角编号牌 + 原生标题/说明文字轨。"""
    items = normalize_steps(steps)
    window_start, window_end = _window(start, end, duration)
    count = len(items)
    top = 0.42 if title else 0.52
    spacing = 0.19 if count > 1 else 0.0
    row_ys = [round(top - index * spacing, 3) for index in range(count)]

    tracks: list[Track] = []
    for index, ((step_title, step_detail), y) in enumerate(
        zip(items, row_ys),
        start=1,
    ):
        tracks.append(
            solid_track(
                f"步骤底板{index}",
                f"step_row_{index}",
                (
                    solid_clip(
                        f"step_row_{index}",
                        "#111827",
                        window_start,
                        window_end,
                        x=0.0,
                        y=y,
                        width=920,
                        height=150,
                        alpha=0.9,
                    ),
                ),
            )
        )
        title_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=10.0,
            x=-0.04,
            y=y + (0.025 if step_detail else 0.0),
            bold=True,
            max_line_width=0.62,
        )
        tracks.append(
            text_track(
                f"步骤标题{index}",
                f"step_title_{index}",
                f"step_title{index}",
                [
                    (
                        f"step{index}",
                        f"{index}. {step_title}",
                        window_start,
                        window_end,
                        title_style,
                    )
                ],
            )
        )
        if step_detail:
            detail_style = make_style(
                font=theme.font,
                font_fallbacks=theme.font_fallbacks,
                size=7.5,
                color="#D1D5DB",
                x=-0.04,
                y=y - 0.045,
                max_line_width=0.62,
            )
            tracks.append(
                text_track(
                    f"步骤说明{index}",
                    f"step_detail_{index}",
                    f"step_detail{index}",
                    [
                        (
                            f"detail{index}",
                            step_detail,
                            window_start,
                            window_end,
                            detail_style,
                        )
                    ],
                )
            )
    if title and _clean(title):
        header_style = replace(
            theme.title_style(),
            size=13.0,
            bold=True,
            transform_y=0.62,
            max_line_width=0.84,
        )
        tracks.append(
            text_track(
                "步骤卡片标题",
                "step_card_title",
                "step_card_title",
                [("title", _clean(title), window_start, window_end, header_style)],
            )
        )
    return compose_timeline(
        "步骤清单卡片",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata={
            "composition": "step-card",
            "window_start": window_start,
            "window_end": window_end,
            "step_count": count,
        },
    )


# ---------------------------------------------------------------------------
# progress-indicator
# ---------------------------------------------------------------------------


def build_progress_indicator_timeline(
    source: str,
    duration: float,
    *,
    progress: float | None = None,
    label: str | None = None,
    chapters: Sequence[Any] = (),
    position_y: float = 0.86,
    bar_width: int = 900,
    bar_height: int = 18,
    color: str = "#4DA3FF",
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    theme: Theme = YANBO_THREE_COLOR,
) -> Timeline:
    """进度条/章节进度：底条 + 填充条（原生纯色图层）+ 可选进度标签。"""
    if chapters:
        normalized = normalize_chapters(chapters, duration)
        total = len(normalized)
        segment_width = max(1, bar_width // total)
        fill_clips = []
        label_items = []
        label_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=7.0,
            y=min(0.95, position_y + 0.03),
            max_line_width=0.84,
        )
        for index, (start, end, title, _) in enumerate(normalized, start=1):
            center_px = -bar_width / 2 + (index - 0.5) * (bar_width / total)
            fill_clips.append(
                solid_clip(
                    f"progress_fill_{index}",
                    color,
                    start,
                    end,
                    x=round(center_px / 540.0, 4),
                    y=position_y,
                    width=segment_width,
                    height=bar_height,
                )
            )
            label_items.append(
                (
                    f"label{index}",
                    f"{title}（{index}/{total}）",
                    start,
                    end,
                    label_style,
                )
            )
        tracks: list[Track] = [
            solid_track(
                "进度条底",
                "progress_track",
                (
                    solid_clip(
                        "progress_track",
                        "#FFFFFF",
                        0.0,
                        duration,
                        x=0.0,
                        y=position_y,
                        alpha=0.25,
                        width=bar_width,
                        height=bar_height,
                    ),
                ),
            ),
            solid_track("进度条填充", "progress_fill", fill_clips),
        ]
        if any(title for _, _, title, _ in normalized):
            tracks.append(
                text_track(
                    "进度标签",
                    "progress_label",
                    "progress_label",
                    label_items,
                )
            )
        metadata = {
            "composition": "progress-indicator",
            "mode": "chapters",
            "chapter_count": total,
            "progress": 1.0,
        }
    else:
        value = 0.0 if progress is None else float(progress)
        if not 0.0 <= value <= 1.0:
            raise ValueError("progress 必须在 0 到 1 之间")
        fill_width = max(1, int(round(bar_width * value))) if value > 0 else 0
        fill_clips = []
        if fill_width > 0:
            center_px = -bar_width / 2 + fill_width / 2
            fill_clips.append(
                solid_clip(
                    "progress_fill",
                    color,
                    0.0,
                    duration,
                    x=round(center_px / 540.0, 4),
                    y=position_y,
                    width=fill_width,
                    height=bar_height,
                )
            )
        tracks = [
            solid_track(
                "进度条底",
                "progress_track",
                (
                    solid_clip(
                        "progress_track",
                        "#FFFFFF",
                        0.0,
                        duration,
                        x=0.0,
                        y=position_y,
                        alpha=0.25,
                        width=bar_width,
                        height=bar_height,
                    ),
                ),
            ),
            solid_track("进度条填充", "progress_fill", fill_clips),
        ]
        label_text = label or f"{int(round(value * 100))}%"
        label_style = make_style(
            font=theme.font,
            font_fallbacks=theme.font_fallbacks,
            size=7.0,
            y=min(0.95, position_y + 0.03),
            max_line_width=0.84,
        )
        tracks.append(
            text_track(
                "进度标签",
                "progress_label",
                "progress_label",
                [("label", _clean(label_text), 0.0, duration, label_style)],
            )
        )
        metadata = {
            "composition": "progress-indicator",
            "mode": "static",
            "progress": round(value, 4),
            "fill_width": fill_width,
            "bar_width": bar_width,
        }
    return compose_timeline(
        "进度指示条",
        source,
        duration,
        tracks,
        canvas=canvas,
        theme=theme,
        metadata=metadata,
    )
