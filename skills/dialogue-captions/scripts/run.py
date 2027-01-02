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

from ai_jianji import build_dialogue_captions_timeline, probe_video_duration  # noqa: E402
from ai_jianji.cli_support import (  # noqa: E402
    add_output_arguments,
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    validate_output_arguments,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="双人对话字幕：按说话人分两条原生文字轨，左右或上下分区显示"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--transcript", required=True, type=Path, help="带 speaker 的口播转写 JSON")
    parser.add_argument("--layout", choices=("left-right", "top-bottom"), default="left-right")
    parser.add_argument("--duration", type=float)
    add_output_arguments(parser, width=1080, height=1440, fps=30.0)
    args = parser.parse_args(argv)
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    validate_output_arguments(parser, args)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    transcript_path = args.transcript.expanduser().resolve()
    if not transcript_path.is_file():
        raise FileNotFoundError(transcript_path)
    resolve_output_arguments(args)
    duration = float(args.duration) if args.duration is not None else probe_video_duration(source)
    try:
        data = json.loads(transcript_path.read_text(encoding="utf-8-sig"))
        timeline = build_dialogue_captions_timeline(
            str(source),
            duration,
            data,
            layout=args.layout,
            canvas=canvas_from_args(args),
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "layout": timeline.metadata.get("layout"),
        "speakers": timeline.metadata.get("speakers"),
        "speaker_count": timeline.metadata.get("speaker_count"),
        "caption_count": timeline.metadata.get("caption_count"),
    }
    return finish_timeline(
        args,
        timeline,
        summary=summary,
        report_extra={"input": str(transcript_path)},
    )


if __name__ == "__main__":
    raise SystemExit(main())
