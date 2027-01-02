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

from ai_jianji import (  # noqa: E402
    ZoomWindow,
    build_zoom_emphasis_timeline,
    probe_video_duration,
    windows_from_transcript,
)
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_focus(value: str) -> dict:
    head, _, tail = value.strip().partition(":")
    start_text, separator, end_text = head.partition("-")
    if not separator:
        raise ValueError(f"--focus 格式应为 start-end[:scale[:x[:y]]]：{value!r}")
    try:
        start, end = float(start_text), float(end_text)
        numbers = [float(item) for item in tail.split(":")] if tail else []
    except ValueError as exc:
        raise ValueError(f"--focus 数值无效：{value!r}") from exc
    if len(numbers) > 3:
        raise ValueError(f"--focus 参数过多：{value!r}")
    return {
        "start": start,
        "end": end,
        "scale": numbers[0] if len(numbers) > 0 else None,
        "x": numbers[1] if len(numbers) > 1 else 0.0,
        "y": numbers[2] if len(numbers) > 2 else 0.0,
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="在关键词/数字/结论时间窗写入剪映原生缩放与位置关键帧，不预渲染"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument(
        "--focus",
        action="append",
        default=[],
        help="时间窗：start-end[:scale[:x[:y]]]，可重复",
    )
    parser.add_argument("--transcript", type=Path, help="口播转写 JSON，自动挑数字/结论句")
    parser.add_argument("--all-keywords", action="store_true", help="转写模式包含所有句子")
    parser.add_argument("--scale", type=float, default=1.12)
    parser.add_argument("--ramp", type=float, default=0.18)
    parser.add_argument("--release", type=float, default=0.18)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if not args.focus and args.transcript is None:
        parser.error("需要 --focus 时间窗或 --transcript")
    if args.focus and args.transcript is not None:
        parser.error("--focus 与 --transcript 只能提供一个")
    if args.scale < 1.0:
        parser.error("--scale 必须 >= 1.0")
    if args.ramp <= 0 or args.release <= 0:
        parser.error("--ramp / --release 必须大于 0")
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
        if args.transcript is not None:
            transcript = args.transcript.expanduser().resolve()
            data = json.loads(transcript.read_text(encoding="utf-8-sig"))
            windows = list(
                windows_from_transcript(
                    data,
                    duration,
                    scale=args.scale,
                    include_all=args.all_keywords,
                )
            )
        else:
            windows = []
            for raw in args.focus:
                item = parse_focus(raw)
                windows.append(
                    ZoomWindow(
                        start=item["start"],
                        end=item["end"],
                        scale=item["scale"] if item["scale"] is not None else args.scale,
                        x=item["x"],
                        y=item["y"],
                    )
                )
        timeline = build_zoom_emphasis_timeline(
            str(source),
            duration,
            windows,
            default_scale=args.scale,
            ramp=args.ramp,
            release=args.release,
            canvas=canvas_from_args(args),
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "window_count": timeline.metadata.get("window_count"),
        "segment_count": timeline.metadata.get("segment_count"),
        "native_keyframes": True,
        "experimental": True,
        "windows": [
            {
                "start": window.start,
                "end": window.end,
                "scale": window.scale,
                "x": window.x,
                "y": window.y,
            }
            for window in windows
        ],
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
