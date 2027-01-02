from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_speed_ramp_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_ramp(value: str) -> tuple[float, float, float]:
    time_part, separator, speed_part = value.strip().partition(":")
    start_text, dash, end_text = time_part.partition("-")
    if not separator or not dash:
        raise ValueError(f"--ramp 格式应为 start-end:speed：{value!r}")
    try:
        return float(start_text), float(end_text), float(speed_part)
    except ValueError as exc:
        raise ValueError(f"--ramp 数值无效：{value!r}") from exc


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="局部加速/慢放：用剪映原生 speed 分段，不预渲染"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument(
        "--ramp",
        action="append",
        default=[],
        help="变速时间窗：start-end:speed，例如 2-4:2.0，可重复",
    )
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if not args.ramp:
        parser.error("至少需要一个 --ramp")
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
        ramps = [parse_ramp(item) for item in args.ramp]
        timeline = build_speed_ramp_timeline(
            str(source),
            duration,
            ramps,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    clips = timeline.tracks[0].clips
    summary = {
        "source_duration_seconds": timeline.metadata.get("source_duration"),
        "output_duration_seconds": timeline.metadata.get("output_duration"),
        "ramp_count": timeline.metadata.get("ramp_count"),
        "segment_count": timeline.metadata.get("segment_count"),
        "native_speed": True,
        "experimental": True,
        "segments": [
            {
                "id": clip.id,
                "source_start": clip.source_start,
                "source_end": round(clip.source_start + clip.duration * clip.speed, 3),
                "speed": clip.speed,
                "target_start": clip.start,
                "target_duration": clip.duration,
            }
            for clip in clips
        ],
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
