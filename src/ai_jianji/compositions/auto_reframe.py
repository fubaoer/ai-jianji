from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..core import Canvas, ClipTransform, Timeline, VideoCrop
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline, source_track


@dataclass(frozen=True)
class ReframeResult:
    crop: VideoCrop
    transform: ClipTransform
    source_width: int
    source_height: int
    canvas_width: int
    canvas_height: int
    zoom: float
    focus_x: float
    focus_y: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "crop": self.crop.to_dict(),
            "transform": self.transform.to_dict(),
            "source_size": [self.source_width, self.source_height],
            "canvas_size": [self.canvas_width, self.canvas_height],
            "zoom": self.zoom,
            "focus": [self.focus_x, self.focus_y],
        }


def compute_reframe(
    source_width: int,
    source_height: int,
    canvas_width: int,
    canvas_height: int,
    *,
    focus_x: float = 0.5,
    focus_y: float = 0.5,
    zoom: float = 1.0,
) -> ReframeResult:
    """按目标画布比例与主体焦点计算剪映原生裁剪区域（非破坏性，可继续调整）。"""
    if min(source_width, source_height, canvas_width, canvas_height) <= 0:
        raise ValueError("素材与画布尺寸必须为正整数")
    if zoom < 1.0:
        raise ValueError("zoom 必须 >= 1.0")
    if not 0.0 <= focus_x <= 1.0 or not 0.0 <= focus_y <= 1.0:
        raise ValueError("focus_x / focus_y 必须在 0 到 1 之间")

    source_aspect = source_width / source_height
    target_aspect = canvas_width / canvas_height
    if source_aspect >= target_aspect:
        crop_height = 1.0
        crop_width = target_aspect / source_aspect
    else:
        crop_width = 1.0
        crop_height = source_aspect / target_aspect
    crop_width = crop_width / zoom
    crop_height = crop_height / zoom
    if crop_width > 1.0 + 1e-9 or crop_height > 1.0 + 1e-9:
        raise ValueError("裁剪区域超出素材范围，请检查 zoom")

    left = min(max(focus_x - crop_width / 2, 0.0), 1.0 - crop_width)
    top = min(max(focus_y - crop_height / 2, 0.0), 1.0 - crop_height)
    crop = VideoCrop.vertical(
        left=round(left, 6),
        right=round(left + crop_width, 6),
        top=round(top, 6),
        bottom=round(top + crop_height, 6),
    )
    return ReframeResult(
        crop=crop,
        transform=ClipTransform(),
        source_width=source_width,
        source_height=source_height,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        zoom=float(zoom),
        focus_x=float(focus_x),
        focus_y=float(focus_y),
    )


def build_auto_reframe_timeline(
    source: str,
    duration: float,
    *,
    source_width: int,
    source_height: int,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    focus_x: float = 0.5,
    focus_y: float = 0.5,
    zoom: float = 1.0,
) -> Timeline:
    result = compute_reframe(
        source_width,
        source_height,
        canvas.width,
        canvas.height,
        focus_x=focus_x,
        focus_y=focus_y,
        zoom=zoom,
    )
    base = source_track(
        source,
        duration,
        crop=result.crop,
        transform=result.transform,
    )
    return compose_timeline(
        "原生裁剪聚焦",
        source,
        duration,
        (),
        canvas=canvas,
        base_track=base,
        metadata={
            "composition": "auto-reframe",
            "reframe": result.to_dict(),
            "source_preserved": True,
        },
    )
