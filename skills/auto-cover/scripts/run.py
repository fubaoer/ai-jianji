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
    AutoCoverError,
    detect_scene_times,
    extract_cover,
    probe_video_duration,
    select_cover_time,
)
from ai_jianji.cli_support import write_report  # noqa: E402


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="从视频中选帧并生成封面图片：支持显式时间、场景切点自动选帧与兜底选帧"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="封面输出 jpg/png/webp")
    parser.add_argument("--time", type=float, help="显式选帧时间（秒）")
    parser.add_argument("--width", type=int, help="封面输出宽度，高度按比例")
    parser.add_argument("--scene-threshold", type=float, default=0.3)
    parser.add_argument("--no-scene-detect", action="store_true", help="不做场景检测，直接用兜底时间")
    parser.add_argument("--duration", type=float)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if args.width is not None and args.width <= 0:
        parser.error("--width 必须大于 0")
    if not 0.0 < args.scene_threshold <= 1.0:
        parser.error("--scene-threshold 必须在 (0, 1] 之间")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    output = args.output.expanduser().resolve()
    if args.report is not None:
        args.report = args.report.expanduser().resolve()
    try:
        duration = float(args.duration) if args.duration is not None else probe_video_duration(source)
        scenes: tuple[float, ...] = ()
        if args.time is None and not args.no_scene_detect:
            scenes = detect_scene_times(source, threshold=args.scene_threshold)
        chosen, method = select_cover_time(
            duration,
            time=args.time,
            scene_times=scenes,
        )
    except (OSError, AutoCoverError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    base = {
        "source": str(source),
        "output": str(output),
        "duration_seconds": round(duration, 3),
        "selected_time": chosen,
        "method": method,
        "scene_times": list(scenes),
        "width": args.width,
    }
    if args.dry_run:
        report = {"mode": "dry-run", **base, "planned": True}
        write_report(args.report, report)
        print(json.dumps({**base, "mode": "dry-run"}, ensure_ascii=False, indent=2))
        return 0
    try:
        result = extract_cover(source, output, chosen, width=args.width)
    except (OSError, AutoCoverError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    report = {"mode": "write", **base, "result": result}
    write_report(args.report, report)
    print(json.dumps({**base, **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
