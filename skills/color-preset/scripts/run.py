from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import COLOR_PRESETS, build_color_preset_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="常用原生调色预设：自然/通透/暖色/对比增强等")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument(
        "--preset",
        choices=tuple(COLOR_PRESETS.keys()),
        default="natural",
    )
    parser.add_argument("--intensity", type=float, help="滤镜强度 0-100，默认取预设值")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.intensity is not None and not 0.0 <= args.intensity <= 100.0:
        parser.error("--intensity 必须在 0 到 100 之间")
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
        timeline = build_color_preset_timeline(
            str(source),
            duration,
            preset=args.preset,
            intensity=args.intensity,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "preset": timeline.metadata.get("preset"),
        "preset_name": timeline.metadata.get("preset_name"),
        "filter_type": timeline.metadata.get("filter_type"),
        "intensity": timeline.metadata.get("intensity"),
        "presets": {key: item.name for key, item in COLOR_PRESETS.items()},
        "experimental": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
