from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_quote_card_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="金句/引用卡片：背景板 + 强调线 + 原生金句与出处文字轨"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--quote", required=True, help="金句正文")
    parser.add_argument("--attribution", help="出处/作者")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float, help="默认到视频结尾")
    parser.add_argument("--position-y", type=float, default=0.0)
    parser.add_argument("--background-color", default="#000000")
    parser.add_argument("--background-image", type=Path)
    parser.add_argument("--accent-color", default="#FFD400")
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
    if args.background_image is not None:
        args.background_image = args.background_image.expanduser().resolve()
        if not args.background_image.is_file():
            raise FileNotFoundError(args.background_image)
    resolve_output_arguments(args)
    duration = (
        float(args.duration)
        if args.duration is not None
        else probe_video_duration(source)
    )
    try:
        timeline = build_quote_card_timeline(
            str(source),
            duration,
            quote=args.quote,
            start=args.start,
            end=args.end,
            attribution=args.attribution,
            position_y=args.position_y,
            background_color=args.background_color,
            background_image=(
                str(args.background_image) if args.background_image else None
            ),
            accent_color=args.accent_color,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "quote": args.quote,
        "attribution": args.attribution or "",
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
        "background": "image" if args.background_image else args.background_color,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
