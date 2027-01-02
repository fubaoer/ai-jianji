from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_pip_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="画中画：原生位置、缩放、圆角/圆形蒙版与独立音量控制"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--overlay", required=True, type=Path, help="画中画视频或图片")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float, help="默认到视频结尾")
    parser.add_argument("--x", type=float, default=0.72, help="横向位置 -1..1")
    parser.add_argument("--y", type=float, default=-0.72, help="纵向位置 -1..1")
    parser.add_argument("--overlay-width", type=float, default=0.36, help="小窗宽度比例 0-1")
    parser.add_argument("--mask", choices=("rounded", "circle", "rect", "none"), default="rounded")
    parser.add_argument("--corner-radius", type=float, default=20.0)
    parser.add_argument("--volume", type=float, default=0.0, help="画中画音量，0 为静音")
    parser.add_argument("--overlay-source-start", type=float, default=0.0)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if not 0.0 < args.overlay_width <= 1.0:
        parser.error("--overlay-width 必须在 0 到 1 之间")
    if args.volume < 0:
        parser.error("--volume 不能为负数")
    if args.overlay_source_start < 0:
        parser.error("--overlay-source-start 不能为负数")
    if not 0.0 <= args.corner_radius <= 100.0:
        parser.error("--corner-radius 必须在 0 到 100 之间")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    validate_output_arguments(parser, args)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    overlay = args.overlay.expanduser().resolve()
    if not overlay.is_file():
        raise FileNotFoundError(overlay)
    resolve_output_arguments(args)
    duration = float(args.duration) if args.duration is not None else probe_video_duration(source)
    try:
        timeline = build_pip_timeline(
            str(source),
            duration,
            str(overlay),
            start=args.start,
            end=args.end,
            x=args.x,
            y=args.y,
            width=args.overlay_width,
            mask=args.mask,
            corner_radius=args.corner_radius,
            volume=args.volume,
            overlay_source_start=args.overlay_source_start,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
        "mask": args.mask,
        "volume": args.volume,
        "muted": args.volume == 0,
        "overlay_type": timeline.metadata.get("overlay_type"),
        "experimental": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
