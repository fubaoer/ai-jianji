from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_comparison_card_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="A/B 对比卡片：左右底板 + 原生标题与要点文字轨")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--left-title", required=True)
    parser.add_argument("--right-title", required=True)
    parser.add_argument("--left-point", action="append", default=[])
    parser.add_argument("--right-point", action="append", default=[])
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--left-color", default="#4DA3FF")
    parser.add_argument("--right-color", default="#FF5A4A")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if not args.left_point or not args.right_point:
        parser.error("左右两侧至少各需要一条 --left-point / --right-point")
    if len(args.left_point) > 4 or len(args.right_point) > 4:
        parser.error("左右两侧各最多 4 条要点")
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
        timeline = build_comparison_card_timeline(
            str(source),
            duration,
            left_title=args.left_title,
            left_items=args.left_point,
            right_title=args.right_title,
            right_items=args.right_point,
            start=args.start,
            end=args.end,
            left_color=args.left_color,
            right_color=args.right_color,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "left_title": args.left_title,
        "right_title": args.right_title,
        "left_count": len(args.left_point),
        "right_count": len(args.right_point),
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
