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

from ai_jianji import build_broll_insert_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_broll(value: str) -> dict:
    parts = [part.strip() for part in value.split("|")]
    if len(parts) < 2 or not parts[1]:
        raise ValueError(f"--broll 格式应为 start-end|路径[|音量]：{value!r}")
    start_text, separator, end_text = parts[0].partition("-")
    if not separator:
        raise ValueError(f"--broll 时间范围无效：{parts[0]!r}")
    try:
        start, end = float(start_text), float(end_text)
        volume = float(parts[2]) if len(parts) > 2 and parts[2] else 0.0
    except ValueError as exc:
        raise ValueError(f"--broll 数值无效：{value!r}") from exc
    return {
        "start": start,
        "end": end,
        "src": str(Path(parts[1]).expanduser().resolve()),
        "volume": volume,
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="在指定时间插入补充画面，保留主口播轨、原声与原有节奏"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument(
        "--broll",
        action="append",
        default=[],
        help="补充画面：start-end|路径[|音量]，可重复",
    )
    parser.add_argument("--brolls", type=Path, help="补充画面 JSON：[{src,start,end,volume}]")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.brolls is None and not args.broll:
        parser.error("需要 --broll 或 --brolls")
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
    brolls: list[dict] = []
    try:
        if args.brolls is not None:
            data = json.loads(args.brolls.expanduser().resolve().read_text(encoding="utf-8-sig"))
            if not isinstance(data, list):
                raise ValueError("补充画面 JSON 必须是数组")
            brolls.extend(data)
        brolls.extend(parse_broll(item) for item in args.broll)
        for entry in brolls:
            if not isinstance(entry, dict):
                raise ValueError("补充画面必须是对象")
            src = Path(str(entry.get("src") or "")).expanduser()
            if not src.is_file():
                raise FileNotFoundError(f"补充画面素材不存在：{src}")
            entry["src"] = str(src.resolve())
        timeline = build_broll_insert_timeline(
            str(source),
            duration,
            brolls,
            canvas=canvas_from_args(args),
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "broll_count": timeline.metadata.get("broll_count"),
        "broll_windows": timeline.metadata.get("broll_windows"),
        "main_track_preserved": True,
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
