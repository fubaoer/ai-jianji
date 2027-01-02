from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Sequence


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import build_chapter_title_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)

_TIME_RANGE = re.compile(
    r"^\s*(\d+(?::\d+){0,2}(?:\.\d+)?)\s*[-–—~至]\s*(\d+(?::\d+){0,2}(?:\.\d+)?)\s*$"
)


def parse_time(token: str) -> float:
    text = token.strip()
    if ":" in text:
        total = 0.0
        for part in text.split(":"):
            total = total * 60 + float(part)
        return total
    return float(text)


def parse_chapter(value: str) -> dict:
    parts = [part.strip() for part in value.split("|")]
    if len(parts) < 2 or not parts[1]:
        raise ValueError(f"章节格式应为 START-END|标题|副标题：{value!r}")
    match = _TIME_RANGE.match(parts[0])
    if not match:
        raise ValueError(f"章节时间范围无效：{parts[0]!r}")
    return {
        "start": parse_time(match.group(1)),
        "end": parse_time(match.group(2)),
        "title": parts[1],
        "subtitle": parts[2] if len(parts) > 2 else "",
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="章节标题与栏目条：顶部原生栏目条 + 按章节切换的原生标题/副标题轨"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--chapters", type=Path, help="章节 JSON：[{start,end,title,subtitle}]")
    parser.add_argument(
        "--chapter",
        action="append",
        default=[],
        help="章节：START-END|标题|副标题（可重复，时间可用秒或 mm:ss）",
    )
    parser.add_argument("--no-bar", action="store_true", help="不生成顶部栏目条底板")
    parser.add_argument("--bar-color", default="#000000")
    parser.add_argument("--bar-alpha", type=float, default=0.62)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.chapters is None and not args.chapter:
        parser.error("需要 --chapters JSON 或至少一个 --chapter")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if not 0.0 <= args.bar_alpha <= 1.0:
        parser.error("--bar-alpha 必须在 0 到 1 之间")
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
    chapters: list[dict] = []
    try:
        if args.chapters is not None:
            path = args.chapters.expanduser().resolve()
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, list):
                raise ValueError("章节 JSON 必须是数组")
            chapters.extend(data)
        chapters.extend(parse_chapter(item) for item in args.chapter)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    try:
        timeline = build_chapter_title_timeline(
            str(source),
            duration,
            chapters,
            bar=not args.no_bar,
            bar_color=args.bar_color,
            bar_alpha=args.bar_alpha,
            canvas=canvas_from_args(args),
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "chapter_count": timeline.metadata.get("chapter_count"),
        "has_bar": timeline.metadata.get("has_bar"),
        "chapters": [
            {"start": round(item[0], 3), "end": round(item[1], 3), "title": item[2]}
            for item in [
                (
                    float(chapter["start"]),
                    float(chapter["end"]),
                    str(chapter["title"]),
                )
                for chapter in chapters
            ]
        ],
    }
    return finish_timeline(args, timeline, summary=summary)


if __name__ == "__main__":
    raise SystemExit(main())
