from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from ..core import Canvas, Timeline, Track
from .overlay_kit import DEFAULT_OVERLAY_CANVAS, compose_timeline, solid_clip, solid_track


FALLBACK_REASON = (
    "剪映原生草稿字段（pyJianYingDraft）不支持马赛克特效；公开预览要求不可逆打码，"
    "因此使用本地 FFmpeg 像素化生成独立预览文件。原始素材保留在本机，不写入剪映草稿。"
)
BOX_NOTE = (
    "纯色遮挡块是草稿内可编辑图层，可被移除，只适合内部草稿预览；"
    "公开预览必须使用 mode=mosaic 生成不可逆打码文件。"
)


class PrivacyMaskError(ValueError):
    """隐私打码输入或 FFmpeg 回退执行失败。"""


@dataclass(frozen=True)
class FaceBox:
    x: float
    y: float
    w: float
    h: float

    def __post_init__(self) -> None:
        if self.x < 0 or self.y < 0 or self.w <= 0 or self.h <= 0:
            raise PrivacyMaskError(f"无效人脸框：{self.x},{self.y},{self.w},{self.h}")
        if self.x + self.w > 1.0 + 1e-6 or self.y + self.h > 1.0 + 1e-6:
            raise PrivacyMaskError(f"人脸框超出画面范围：{self.x},{self.y},{self.w},{self.h}")

    def to_dict(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y, "w": self.w, "h": self.h}


def parse_box(value: str) -> FaceBox:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 4:
        raise PrivacyMaskError(f"人脸框格式应为 x,y,w,h（归一化 0-1）：{value!r}")
    try:
        x, y, w, h = (float(part) for part in parts)
    except ValueError as exc:
        raise PrivacyMaskError(f"人脸框数值无效：{value!r}") from exc
    return FaceBox(x=x, y=y, w=w, h=h)


def normalize_boxes(boxes: Sequence[Any]) -> tuple[FaceBox, ...]:
    normalized: list[FaceBox] = []
    for index, item in enumerate(boxes, start=1):
        if isinstance(item, FaceBox):
            normalized.append(item)
        elif isinstance(item, dict):
            normalized.append(
                FaceBox(
                    x=float(item["x"]),
                    y=float(item["y"]),
                    w=float(item["w"]),
                    h=float(item["h"]),
                )
            )
        else:
            values = list(item)
            if len(values) != 4:
                raise PrivacyMaskError(f"第 {index} 个人脸框需要 x,y,w,h")
            normalized.append(
                FaceBox(*(float(value) for value in values))  # type: ignore[arg-type]
            )
    if not normalized:
        raise PrivacyMaskError("至少需要一个人脸框（每处出现分别给框）")
    return tuple(normalized)


def probe_video_size(source: str | Path) -> tuple[int, int]:
    try:
        import pyJianYingDraft as draft
    except ImportError as exc:
        raise PrivacyMaskError(
            "读取素材尺寸需要 pyJianYingDraft，或传 --source-size 宽x高"
        ) from exc
    material = draft.VideoMaterial(str(Path(source).expanduser().resolve()))
    width = int(getattr(material, "width", 0) or 0)
    height = int(getattr(material, "height", 0) or 0)
    if width <= 0 or height <= 0:
        raise PrivacyMaskError("无法读取素材尺寸，请传 --source-size 宽x高")
    return width, height


def build_privacy_box_timeline(
    source: str,
    duration: float,
    boxes: Sequence[Any],
    *,
    color: str = "#000000",
    canvas: Canvas = DEFAULT_OVERLAY_CANVAS,
) -> Timeline:
    """原生可编辑遮挡：每个框一条独立纯色遮挡图层（可逆，仅供内部草稿预览）。"""
    if duration <= 0:
        raise ValueError("duration 必须大于 0")
    normalized = normalize_boxes(boxes)
    tracks: list[Track] = []
    for index, box in enumerate(normalized, start=1):
        width_px = max(1, int(round(box.w * canvas.width)))
        height_px = max(1, int(round(box.h * canvas.height)))
        center_x_px = (box.x + box.w / 2) * canvas.width
        center_y_px = (box.y + box.h / 2) * canvas.height
        x = round((center_x_px - canvas.width / 2) / (canvas.width / 2), 4)
        y = round((canvas.height / 2 - center_y_px) / (canvas.height / 2), 4)
        clip = solid_clip(
            f"privacy_box_{index}",
            color,
            0.0,
            duration,
            x=x,
            y=y,
            width=width_px,
            height=height_px,
        )
        tracks.append(
            solid_track(
                f"遮挡{index}",
                f"privacy_box_{index}",
                (clip,),
            )
        )
    return compose_timeline(
        "隐私遮挡块",
        source,
        duration,
        tracks,
        canvas=canvas,
        metadata={
            "composition": "privacy-mask",
            "mode": "box",
            "box_count": len(normalized),
            "boxes": [box.to_dict() for box in normalized],
            "reversible": True,
            "note": BOX_NOTE,
        },
    )


def build_mosaic_filter(
    width_px: int,
    height_px: int,
    boxes: Sequence[Any],
    *,
    block_size: int = 18,
) -> tuple[str, str]:
    if width_px <= 0 or height_px <= 0:
        raise PrivacyMaskError("素材尺寸必须为正整数")
    if block_size < 2:
        raise PrivacyMaskError("block_size 必须 >= 2")
    normalized = normalize_boxes(boxes)
    chains: list[str] = []
    current = "0:v"
    for index, box in enumerate(normalized, start=1):
        crop_w = max(2, int(round(box.w * width_px)))
        crop_h = max(2, int(round(box.h * height_px)))
        crop_x = max(0, min(width_px - crop_w, int(round(box.x * width_px))))
        crop_y = max(0, min(height_px - crop_h, int(round(box.y * height_px))))
        small_w = max(1, crop_w // block_size)
        small_h = max(1, crop_h // block_size)
        chains.append(f"[{current}]split[base{index}][tmp{index}]")
        chains.append(
            f"[tmp{index}]crop={crop_w}:{crop_h}:{crop_x}:{crop_y},"
            f"scale={small_w}:{small_h}:flags=neighbor,"
            f"scale={crop_w}:{crop_h}:flags=neighbor[pix{index}]"
        )
        chains.append(
            f"[base{index}][pix{index}]overlay={crop_x}:{crop_y}[v{index}]"
        )
        current = f"v{index}"
    return ";".join(chains), current


def redact_video(
    source: str | Path,
    output: str | Path,
    boxes: Sequence[Any],
    *,
    block_size: int = 18,
    width: int | None = None,
    height: int | None = None,
    ffmpeg_bin: str = "ffmpeg",
) -> dict[str, Any]:
    """FFmpeg 回退：把指定人脸框像素化后输出新的预览文件（不修改原素材）。"""
    source_path = Path(source).expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    output_path = Path(output).expanduser().resolve()
    if output_path == source_path:
        raise PrivacyMaskError("输出文件不能覆盖原始素材")
    executable = shutil.which(ffmpeg_bin)
    if executable is None:
        raise PrivacyMaskError("未找到 ffmpeg，无法生成不可逆马赛克预览")
    normalized = normalize_boxes(boxes)
    if width is None or height is None:
        width, height = probe_video_size(source_path)
    filter_complex, label = build_mosaic_filter(
        int(width),
        int(height),
        normalized,
        block_size=block_size,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        executable,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source_path),
        "-filter_complex",
        filter_complex,
        "-map",
        f"[{label}]",
        "-map",
        "0:a?",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        str(output_path),
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise PrivacyMaskError(f"ffmpeg 马赛克回退执行失败：{exc}") from exc
    if result.returncode != 0 or not output_path.is_file():
        raise PrivacyMaskError(
            f"ffmpeg 马赛克回退失败：{result.stderr.strip()[-200:]}"
        )
    return {
        "mode": "mosaic",
        "output": str(output_path),
        "source": str(source_path),
        "boxes": [box.to_dict() for box in normalized],
        "block_size": block_size,
        "size": [int(width), int(height)],
        "fallback": True,
        "fallback_reason": FALLBACK_REASON,
    }
