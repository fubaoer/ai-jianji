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
    build_bgm_sfx_timeline,
    duck_ranges_from_transcript,
    probe_video_duration,
)
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_sfx(value: str) -> dict:
    parts = [part.strip() for part in value.split("|")]
    if len(parts) < 2 or not parts[1]:
        raise ValueError(f"--sfx 格式应为 start|路径[|音量]：{value!r}")
    try:
        start = float(parts[0])
        volume = float(parts[2]) if len(parts) > 2 and parts[2] else 0.8
    except ValueError as exc:
        raise ValueError(f"--sfx 数值无效：{value!r}") from exc
    return {"start": start, "src": str(Path(parts[1]).expanduser().resolve()), "volume": volume}


def parse_duck_range(value: str) -> tuple[float, float]:
    start_text, separator, end_text = value.strip().partition("-")
    if not separator:
        raise ValueError(f"--duck-range 格式应为 start-end：{value!r}")
    try:
        return float(start_text), float(end_text)
    except ValueError as exc:
        raise ValueError(f"--duck-range 数值无效：{value!r}") from exc


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="独立音频轨：BGM、音效、淡入淡出与按口播区间自动压低 BGM"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--bgm", type=Path, help="背景音乐文件")
    parser.add_argument("--bgm-volume", type=float, default=0.25)
    parser.add_argument("--bgm-fade-in", type=float, default=1.0)
    parser.add_argument("--bgm-fade-out", type=float, default=1.5)
    parser.add_argument("--bgm-source-start", type=float, default=0.0)
    parser.add_argument("--bgm-duration", type=float)
    parser.add_argument("--duck", action="store_true", help="按口播区间压低 BGM")
    parser.add_argument("--transcript", type=Path, help="口播转写 JSON，用于 --duck 的压低区间")
    parser.add_argument("--duck-range", action="append", default=[], help="压低区间 start-end，可重复")
    parser.add_argument("--duck-level", type=float, default=0.35, help="压低比例 0-1")
    parser.add_argument("--sfx", action="append", default=[], help="音效：start|路径[|音量]，可重复")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.bgm is None and not args.sfx:
        parser.error("至少需要 --bgm 或一个 --sfx")
    if args.bgm_volume < 0:
        parser.error("--bgm-volume 不能为负数")
    if args.bgm_fade_in < 0 or args.bgm_fade_out < 0:
        parser.error("淡入淡出不能为负数")
    if args.duck and args.bgm is None:
        parser.error("--duck 需要同时提供 --bgm")
    if args.duck and args.transcript is None and not args.duck_range:
        parser.error("--duck 需要 --transcript 或至少一个 --duck-range")
    if not 0.0 < args.duck_level <= 1.0:
        parser.error("--duck-level 必须在 (0, 1] 之间")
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
        bgm = args.bgm.expanduser().resolve() if args.bgm is not None else None
        if bgm is not None and not bgm.is_file():
            raise FileNotFoundError(bgm)
        sfx = [parse_sfx(item) for item in args.sfx]
        for entry in sfx:
            if not Path(entry["src"]).is_file():
                raise FileNotFoundError(entry["src"])
        duck_ranges: list[tuple[float, float]] = []
        if args.duck:
            if args.transcript is not None:
                transcript = args.transcript.expanduser().resolve()
                data = json.loads(transcript.read_text(encoding="utf-8-sig"))
                duck_ranges.extend(duck_ranges_from_transcript(data, duration))
            duck_ranges.extend(parse_duck_range(item) for item in args.duck_range)
            if not duck_ranges:
                raise ValueError("没有可用的压低区间")
        timeline = build_bgm_sfx_timeline(
            str(source),
            duration,
            bgm=str(bgm) if bgm is not None else None,
            bgm_volume=args.bgm_volume,
            bgm_fade_in=args.bgm_fade_in,
            bgm_fade_out=args.bgm_fade_out,
            bgm_source_start=args.bgm_source_start,
            bgm_duration=args.bgm_duration,
            duck_ranges=duck_ranges,
            duck_level=args.duck_level,
            sfx=sfx,
            canvas=canvas_from_args(args),
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "has_bgm": timeline.metadata.get("has_bgm"),
        "bgm_volume": timeline.metadata.get("bgm_volume"),
        "bgm_fade_in": timeline.metadata.get("bgm_fade_in"),
        "bgm_fade_out": timeline.metadata.get("bgm_fade_out"),
        "ducking": timeline.metadata.get("ducking"),
        "duck_ranges": timeline.metadata.get("duck_ranges", []),
        "duck_level": timeline.metadata.get("duck_level"),
        "bgm_keyframe_count": timeline.metadata.get("bgm_keyframe_count", 0),
        "sfx_count": timeline.metadata.get("sfx_count", 0),
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
