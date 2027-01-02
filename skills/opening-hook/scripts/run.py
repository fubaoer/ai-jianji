from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_opening_hook_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="开头钩子包装：叠加原生标题/副标题/标签与遮罩，不剪原视频、不改原声"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--hook", required=True, help="开头主标题/钩子文案")
    parser.add_argument("--subhook", help="副标题")
    parser.add_argument("--tag", help="顶部小标签")
    parser.add_argument("--hook-duration", type=float, default=3.0)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--scrim-alpha", type=float, default=0.42)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.hook_duration <= 0:
        parser.error("--hook-duration 必须大于 0")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if not 0.0 <= args.scrim_alpha <= 1.0:
        parser.error("--scrim-alpha 必须在 0 到 1 之间")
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
    timeline = build_opening_hook_timeline(
        str(source),
        duration,
        hook=args.hook,
        subhook=args.subhook,
        tag=args.tag,
        hook_duration=args.hook_duration,
        start=args.start,
        scrim_alpha=args.scrim_alpha,
        canvas=canvas_from_args(args),
    )
    summary = {
        "hook": args.hook,
        "subhook": args.subhook or "",
        "tag": args.tag or "",
        "hook_duration_seconds": timeline.metadata.get("hook_duration"),
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
        "source_preserved": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
