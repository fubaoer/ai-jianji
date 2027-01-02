from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import (  # noqa: E402
    TRANSITION_PRESETS,
    build_transition_timeline,
    probe_video_duration,
)
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_cuts(value: str) -> list[float]:
    return [float(item.strip()) for item in value.split(",") if item.strip()]


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="原生转场、切镜与节奏衔接")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--cuts", required=True, help="切点秒数，逗号分隔，例如 2,5")
    parser.add_argument(
        "--type",
        default="dissolve",
        help="转场名称或预设：dissolve/flash_white/push/slide/blur 或剪映中文转场名",
    )
    parser.add_argument("--transition-duration", type=float)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.transition_duration is not None and args.transition_duration <= 0:
        parser.error("--transition-duration 必须大于 0")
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
        cuts = parse_cuts(args.cuts)
        timeline = build_transition_timeline(
            str(source),
            duration,
            cuts=cuts,
            transition_type=args.type,
            transition_duration=args.transition_duration,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "cut_count": timeline.metadata.get("cut_count"),
        "cuts": timeline.metadata.get("cuts"),
        "transition_type": timeline.metadata.get("transition_type"),
        "transition_duration": timeline.metadata.get("transition_duration"),
        "segment_count": len(timeline.tracks[0].clips),
        "presets": TRANSITION_PRESETS,
        "experimental": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
