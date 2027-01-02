from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import MASK_TYPES, build_mask_shape_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="矩形/圆形/线性等剪映原生蒙版与局部显示")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--mask-type", choices=MASK_TYPES, default="矩形")
    parser.add_argument("--center-x", type=float, default=0.0)
    parser.add_argument("--center-y", type=float, default=0.0)
    parser.add_argument("--size", type=float, default=0.6)
    parser.add_argument("--rotation", type=float, default=0.0)
    parser.add_argument("--feather", type=float, default=0.0)
    parser.add_argument("--invert", action="store_true")
    parser.add_argument("--rect-width", type=float)
    parser.add_argument("--round-corner", type=float)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.size <= 0:
        parser.error("--size 必须大于 0")
    if not 0.0 <= args.feather <= 100.0:
        parser.error("--feather 必须在 0 到 100 之间")
    if args.mask_type != "矩形" and (
        args.rect_width is not None or args.round_corner is not None
    ):
        parser.error("--rect-width / --round-corner 仅适用于矩形蒙版")
    if args.round_corner is not None and not 0.0 <= args.round_corner <= 100.0:
        parser.error("--round-corner 必须在 0 到 100 之间")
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
    duration = float(args.duration) if args.duration is not None else probe_video_duration(source)
    try:
        timeline = build_mask_shape_timeline(
            str(source),
            duration,
            mask_type=args.mask_type,
            center_x=args.center_x,
            center_y=args.center_y,
            size=args.size,
            rotation=args.rotation,
            feather=args.feather,
            invert=args.invert,
            rect_width=args.rect_width,
            round_corner=args.round_corner,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "mask_type": timeline.metadata.get("mask_type"),
        "mask": timeline.metadata.get("mask"),
        "experimental": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
