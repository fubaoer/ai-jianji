from __future__ import annotations

from typing import Any

from ..core import Canvas, ClipTransform, MaskSpec, MediaClip, Timeline, Track
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline, source_track


def build_pip_timeline(
    source: str,
    duration: float,
    overlay_src: str,
    *,
    start: float = 0.0,
    end: float | None = None,
    x: float = 0.72,
    y: float = -0.72,
    width: float = 0.36,
    mask: str = "rounded",
    corner_radius: float = 20.0,
    volume: float = 0.0,
    overlay_source_start: float = 0.0,
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
    track_name: str = "画中画",
) -> Timeline:
    """画中画：主视频保持原样，叠加小窗视频/图片，支持原生位置、缩放、圆角/圆形蒙版与音量。"""
    if not overlay_src:
        raise ValueError("picture-in-picture 需要画中画素材")
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    if not 0.0 < width <= 1.0:
        raise ValueError("width 必须在 0 到 1 之间")
    if volume < 0:
        raise ValueError("volume 不能为负数")
    if overlay_source_start < 0:
        raise ValueError("overlay_source_start 不能为负数")
    start = max(0.0, float(start))
    end = float(duration) if end is None else min(float(end), float(duration))
    if end <= start:
        raise ValueError(f"画中画时间窗无效：{start}-{end}")

    mask_spec: MaskSpec | None
    if mask == "none":
        mask_spec = None
    elif mask == "rounded":
        mask_spec = MaskSpec(
            type="矩形",
            size=0.96,
            rect_width=0.96,
            round_corner=float(corner_radius),
        )
    elif mask == "rect":
        mask_spec = MaskSpec(type="矩形", size=0.96, rect_width=0.96)
    elif mask == "circle":
        mask_spec = MaskSpec(type="圆形", size=0.96)
    else:
        raise ValueError("mask 只支持 rounded / circle / rect / none")

    overlay_clip = MediaClip(
        id="pip_overlay",
        src=overlay_src,
        start=round(start, 3),
        duration=round(end - start, 3),
        source_start=round(overlay_source_start, 3),
        volume=float(volume),
        fit="contain",
        transform=ClipTransform(
            x=float(x),
            y=float(y),
            scale_x=float(width),
            scale_y=float(width),
        ),
        mask=mask_spec,
        metadata={"pip": True, "mask": mask, "muted": volume == 0},
    )
    overlay_track = Track(
        name=track_name,
        kind="video",
        role="pip_overlay",
        clips=(overlay_clip,),
    )
    return compose_timeline(
        "画中画",
        source,
        duration,
        (overlay_track,),
        canvas=canvas,
        metadata={
            "composition": "picture-in-picture",
            "window_start": round(start, 3),
            "window_end": round(end, 3),
            "mask": mask,
            "volume": float(volume),
            "muted": volume == 0,
            "overlay_type": "image"
            if str(overlay_src).lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp"))
            else "video",
            "experimental": True,
        },
    )
