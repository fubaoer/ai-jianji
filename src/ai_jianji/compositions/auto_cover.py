from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .privacy_mask import probe_video_size


_SCENE_TIME = re.compile(r"pts_time:([0-9.]+)")


class AutoCoverError(ValueError):
    """封面选帧或抽帧失败。"""


def detect_scene_times(
    source: str | Path,
    *,
    threshold: float = 0.3,
    ffmpeg_bin: str = "ffmpeg",
) -> tuple[float, ...]:
    """用本地 ffmpeg scene 检测候选切镜时间点（只做分析）。"""
    path = Path(source).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    executable = shutil.which(ffmpeg_bin)
    if executable is None:
        raise AutoCoverError("未找到 ffmpeg，无法进行场景检测")
    command = [
        executable,
        "-hide_banner",
        "-nostats",
        "-i",
        str(path),
        "-vf",
        f"select='gt(scene,{threshold})',showinfo",
        "-an",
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
        raise AutoCoverError(f"ffmpeg 场景检测执行失败：{exc}") from exc
    if result.returncode != 0:
        raise AutoCoverError(f"ffmpeg 场景检测失败：{result.stderr.strip()[-200:]}")
    times = sorted(
        {
            round(float(match.group(1)), 3)
            for match in _SCENE_TIME.finditer(result.stderr)
            if float(match.group(1)) > 0.05
        }
    )
    return tuple(times)


def select_cover_time(
    duration: float,
    *,
    time: float | None = None,
    scene_times: tuple[float, ...] = (),
    fallback_ratio: float = 0.1,
) -> tuple[float, str]:
    """选择封面时间：显式指定 > 场景切点（靠近 25% 处）> 兜底 10% 位置。"""
    if duration <= 0:
        raise AutoCoverError("视频时长必须大于 0")
    if time is not None:
        value = float(time)
        if value < 0 or value > duration:
            raise AutoCoverError(f"选帧时间超出视频范围：{value} > {duration}")
        return round(value, 3), "explicit"
    candidates = [item for item in scene_times if 0.0 < item < duration]
    if candidates:
        target = duration * 0.25
        chosen = min(candidates, key=lambda item: (abs(item - target), item))
        return round(chosen, 3), "scene"
    fallback = min(duration, max(0.0, duration * fallback_ratio))
    return round(fallback, 3), "fallback"


def extract_cover(
    source: str | Path,
    output: str | Path,
    time: float,
    *,
    width: int | None = None,
    ffmpeg_bin: str = "ffmpeg",
) -> dict[str, Any]:
    """用本地 ffmpeg 从指定时间抽一帧作为封面图片（不修改原视频）。"""
    source_path = Path(source).expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    executable = shutil.which(ffmpeg_bin)
    if executable is None:
        raise AutoCoverError("未找到 ffmpeg，无法抽帧生成封面")
    output_path = Path(output).expanduser().resolve()
    if output_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise AutoCoverError("封面输出必须是 .jpg / .jpeg / .png / .webp")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        executable,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        f"{float(time):.3f}",
        "-i",
        str(source_path),
        "-frames:v",
        "1",
    ]
    if width is not None:
        if width <= 0:
            raise AutoCoverError("width 必须大于 0")
        command += ["-vf", f"scale={int(width)}:-2"]
    command.append(str(output_path))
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
        raise AutoCoverError(f"ffmpeg 抽帧执行失败：{exc}") from exc
    if result.returncode != 0 or not output_path.is_file():
        raise AutoCoverError(f"ffmpeg 抽帧失败：{result.stderr.strip()[-200:]}")
    size: list[int] | None = None
    try:
        from PIL import Image

        with Image.open(output_path) as image:
            size = [int(image.width), int(image.height)]
    except Exception:  # noqa: BLE001 - 封面尺寸仅作报告补充
        size = None
    return {
        "output": str(output_path),
        "time": round(float(time), 3),
        "width": width,
        "size": size,
    }


def probe_size(source: str | Path) -> tuple[int, int]:
    return probe_video_size(source)
