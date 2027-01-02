from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_auto_reframe_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)

_SIZE_PATTERN = re.compile(r"^\s*(\d+)\s*[xX*×]\s*(\d+)\s*$")


def probe_video_size(source: Path) -> tuple[int, int]:
    try:
        import pyJianYingDraft as draft
    except ImportError as exc:
        raise RuntimeError(
            "读取素材尺寸需要 pyJianYingDraft，或直接传 --source-size 宽x高"
        ) from exc
    material = draft.VideoMaterial(str(source))
    width = int(getattr(material, "width", 0) or 0)
    height = int(getattr(material, "height", 0) or 0)
    if width <= 0 or height <= 0:
        raise RuntimeError("无法读取素材尺寸，请传 --source-size 宽x高")
    return width, height


def parse_size(value: str) -> tuple[int, int]:
    match = _SIZE_PATTERN.match(value)
    if not match:
        raise ValueError(f"--source-size 格式应为 宽x高：{value!r}")
    return int(match.group(1)), int(match.group(2))


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="根据主体焦点位置计算剪映原生裁剪与聚焦，保留原素材与可调裁剪范围"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--focus-x", type=float, default=0.5, help="主体焦点横向归一化位置 0-1")
    parser.add_argument("--focus-y", type=float, default=0.5, help="主体焦点纵向归一化位置 0-1")
    parser.add_argument("--zoom", type=float, default=1.0, help="在铺满裁剪基础上继续推近的倍数 >= 1.0")
    parser.add_argument("--source-size", help="素材尺寸 宽x高，例如 1920x1080；省略时自动探测")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.zoom < 1.0:
        parser.error("--zoom 必须 >= 1.0")
    if not 0.0 <= args.focus_x <= 1.0 or not 0.0 <= args.focus_y <= 1.0:
        parser.error("--focus-x / --focus-y 必须在 0 到 1 之间")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    validate_output_arguments(parser, args)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    resolve_output_arguments(args)
    try:
        duration = float(args.duration) if args.duration is not None else probe_video_duration(source)
        if args.source_size:
            source_width, source_height = parse_size(args.source_size)
        else:
            source_width, source_height = probe_video_size(source)
        timeline = build_auto_reframe_timeline(
            str(source),
            duration,
            source_width=source_width,
            source_height=source_height,
            canvas=canvas_from_args(args),
            focus_x=args.focus_x,
            focus_y=args.focus_y,
            zoom=args.zoom,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "source_size": [source_width, source_height],
        "canvas_size": [args.width, args.height],
        "focus": [args.focus_x, args.focus_y],
        "zoom": args.zoom,
        "crop": timeline.metadata["reframe"]["crop"],
        "source_preserved": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
