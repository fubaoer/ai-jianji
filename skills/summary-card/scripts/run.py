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
    build_summary_card_timeline,
    probe_video_duration,
    summary_from_transcript,
)
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="静态摘要卡片：黑色/图片背景板 + 原生标题、摘要与 2-4 条要点"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--transcript", type=Path, help="口播转写 JSON，可自动提炼标题/摘要/要点")
    parser.add_argument("--title")
    parser.add_argument("--summary")
    parser.add_argument("--point", action="append", default=[], help="要点，可重复 2-4 次")
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--background-color", default="#000000")
    parser.add_argument("--background-image", type=Path)
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser)
    args = parser.parse_args(argv)
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if len(args.point) > 4:
        parser.error("--point 最多 4 条")
    validate_output_arguments(parser, args)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if args.background_image is not None:
        args.background_image = args.background_image.expanduser().resolve()
        if not args.background_image.is_file():
            raise FileNotFoundError(args.background_image)
    if args.transcript is not None:
        args.transcript = args.transcript.expanduser().resolve()
        if not args.transcript.is_file():
            raise FileNotFoundError(args.transcript)
    resolve_output_arguments(args)
    duration = (
        float(args.duration)
        if args.duration is not None
        else probe_video_duration(source)
    )
    title = (args.title or "").strip()
    summary = (args.summary or "").strip() or None
    points = [item.strip() for item in args.point if item.strip()]
    extracted = None
    if args.transcript is not None and (not title or not points):
        try:
            data = json.loads(args.transcript.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"错误：无法读取口播转写 JSON：{args.transcript}", file=sys.stderr)
            return 2
        try:
            extracted = summary_from_transcript(data, duration)
        except ValueError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2
        title = title or extracted["title"]
        summary = summary or extracted["summary"]
        points = points or extracted["points"]
    if not title:
        print("错误：需要 --title 或 --transcript 提供标题", file=sys.stderr)
        return 2
    if not points:
        print("错误：需要至少 1 条 --point 或 --transcript 提炼要点", file=sys.stderr)
        return 2

    timeline = build_summary_card_timeline(
        str(source),
        duration,
        title=title,
        summary=summary,
        points=points,
        start=args.start,
        end=args.end,
        background_image=str(args.background_image) if args.background_image else None,
        background_color=args.background_color,
        canvas=canvas_from_args(args),
    )
    summary_payload = {
        "title": title,
        "summary": summary or "",
        "points": points,
        "background": "image" if args.background_image else args.background_color,
        "window_start": timeline.metadata.get("window_start"),
        "window_end": timeline.metadata.get("window_end"),
        "point_count": len(points),
    }
    return finish_timeline(
        args,
        timeline,
        summary=summary_payload,
        report_extra={"extracted_from_transcript": extracted is not None},
    )


if __name__ == "__main__":
    raise SystemExit(main())
