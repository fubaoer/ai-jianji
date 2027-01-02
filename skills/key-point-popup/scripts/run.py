from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_key_point_popup_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="重点弹窗：圆角底板（原生蒙版）+ 原生关键词文字 + 可选缩放关键帧"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--keyword", required=True, help="关键词/数字/结论文案")
    parser.add_argument("--label", help="上方小标签")
    parser.add_argument("--start", required=True, type=float)
    parser.add_argument("--end", required=True, type=float)
    parser.add_argument("--color", choices=("blue", "red", "yellow"), default="yellow")
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.35)
    parser.add_argument("--no-pop", action="store_true", help="关闭缩放关键帧")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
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
    duration = (
        float(args.duration)
        if args.duration is not None
        else probe_video_duration(source)
    )
    try:
        timeline = build_key_point_popup_timeline(
            str(source),
            duration,
            keyword=args.keyword,
            start=args.start,
            end=args.end,
            label=args.label,
            color_role=args.color,
            position_x=args.x,
            position_y=args.y,
            pop=not args.no_pop,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "keyword": args.keyword,
        "label": args.label or "",
        "color_role": args.color,
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
        "pop_keyframes": bool(timeline.metadata.get("pop_keyframes")),
        "experimental": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
