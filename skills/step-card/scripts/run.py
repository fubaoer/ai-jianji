from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_step_card_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_step(value: str) -> tuple[str, str]:
    title, _, detail = value.partition("|")
    return title.strip(), detail.strip()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="编号步骤/清单卡片：每步底板 + 编号标题与说明文字轨")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--step", action="append", default=[], help="步骤：标题|说明（可重复 1-5 次）")
    parser.add_argument("--title", help="卡片标题")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--accent-color", default="#4DA3FF")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if not args.step:
        parser.error("至少需要一个 --step")
    if len(args.step) > 5:
        parser.error("--step 最多 5 个")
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
    steps = [parse_step(item) for item in args.step]
    try:
        timeline = build_step_card_timeline(
            str(source),
            duration,
            steps,
            title=args.title,
            start=args.start,
            end=args.end,
            accent_color=args.accent_color,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "title": args.title or "",
        "step_count": len(steps),
        "steps": [{"title": title, "detail": detail} for title, detail in steps],
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
