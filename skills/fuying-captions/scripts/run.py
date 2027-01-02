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
    DEFAULT_MAX_CHARS,
    FUYING,
    KeywordCaptionInputError,
    build_keyword_captions_timeline,
    keyword_captions_summary,
    load_keyword_captions,
    probe_video_duration,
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
        description="扶鹰字幕主题：Arial（缺失回退微软雅黑）双轨关键词字幕，三色强调"
    )
    parser.add_argument("--source", required=True, type=Path, help="视频素材绝对路径")
    parser.add_argument("--transcript", type=Path, help="口播转写 JSON")
    parser.add_argument("--script", type=Path, help="带时间戳口播稿：[mm:ss-mm:ss] 正文 | 关键词=blue")
    parser.add_argument("--keywords", type=Path, help="可选关键词表")
    parser.add_argument("--duration", type=float)
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--no-auto-keywords", action="store_true")
    add_output_arguments(parser, width=1080, height=1440, fps=30.0)
    args = parser.parse_args(argv)
    if args.transcript is not None and args.script is not None:
        parser.error("--transcript 与 --script 只能提供一个")
    if args.transcript is None and args.script is None:
        parser.error(
            "缺少口播稿或口播转写：请先提供 --transcript 或带时间戳的 --script；不会凭空编造字幕"
        )
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if args.max_chars < 0:
        parser.error("--max-chars 不能为负数")
    validate_output_arguments(parser, args)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    input_path = (args.transcript or args.script).expanduser().resolve()
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    if args.keywords is not None:
        args.keywords = args.keywords.expanduser().resolve()
        if not args.keywords.is_file():
            raise FileNotFoundError(args.keywords)
    resolve_output_arguments(args)
    duration = (
        float(args.duration)
        if args.duration is not None
        else probe_video_duration(source)
    )
    try:
        captions = load_keyword_captions(
            input_path,
            duration,
            keywords_path=args.keywords,
            auto_keywords=not args.no_auto_keywords,
            max_chars=args.max_chars,
        )
    except KeywordCaptionInputError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    timeline = build_keyword_captions_timeline(
        source=str(source),
        captions=captions,
        duration=duration,
        theme=FUYING,
        canvas=canvas_from_args(args),
        name="扶鹰关键词字幕",
    )
    summary = keyword_captions_summary(captions)
    summary.update(
        {
            "theme": FUYING.name,
            "font": FUYING.font,
            "font_fallbacks": list(FUYING.font_fallbacks),
            "theme_font_note": "Arial 缺失时回退微软雅黑，再缺失回退剪映内置经典雅黑并显式记录",
        }
    )
    return finish_timeline(
        args,
        timeline,
        summary=summary,
        report_extra={
            "input": str(input_path),
            "theme": FUYING.to_dict(),
            "keywords": summary["captions"],
        },
    )


if __name__ == "__main__":
    raise SystemExit(main())
