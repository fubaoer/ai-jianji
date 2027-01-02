from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_progress_indicator_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="进度指示条：静态进度或章节分段进度")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--progress", type=float, help="0-1 的静态进度值")
    parser.add_argument("--label", help="静态进度标签，默认显示百分比")
    parser.add_argument("--chapters", type=Path, help="章节 JSON：[{start,end,title}]")
    parser.add_argument("--position-y", type=float, default=0.86)
    parser.add_argument("--bar-width", type=int, default=900)
    parser.add_argument("--bar-height", type=int, default=18)
    parser.add_argument("--color", default="#4DA3FF")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.progress is None and args.chapters is None:
        parser.error("需要 --progress 或 --chapters")
    if args.progress is not None and args.chapters is not None:
        parser.error("--progress 与 --chapters 只能提供一个")
    if args.progress is not None and not 0.0 <= args.progress <= 1.0:
        parser.error("--progress 必须在 0 到 1 之间")
    if args.bar_width <= 0 or args.bar_height <= 0:
        parser.error("--bar-width / --bar-height 必须大于 0")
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
    chapters: list = []
    if args.chapters is not None:
        try:
            path = args.chapters.expanduser().resolve()
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, list):
                raise ValueError("章节 JSON 必须是数组")
            chapters = data
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2
    try:
        timeline = build_progress_indicator_timeline(
            str(source),
            duration,
            progress=args.progress,
            label=args.label,
            chapters=chapters,
            position_y=args.position_y,
            bar_width=args.bar_width,
            bar_height=args.bar_height,
            color=args.color,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "mode": timeline.metadata.get("mode"),
        "progress": timeline.metadata.get("progress"),
        "fill_width": timeline.metadata.get("fill_width"),
        "bar_width": timeline.metadata.get("bar_width", args.bar_width),
        "chapter_count": timeline.metadata.get("chapter_count", 0),
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
