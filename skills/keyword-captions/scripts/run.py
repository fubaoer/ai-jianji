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
    Canvas,
    DEFAULT_MAX_CHARS,
    KeywordCaptionInputError,
    LocalJianyingBackend,
    TimelineValidator,
    YANBO_THREE_COLOR,
    build_keyword_captions_timeline,
    execute_jianying_plan,
    keyword_captions_summary,
    load_keyword_captions,
    probe_video_duration,
    to_jianying_plan,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="用烟波宋三色主题生成正文轨 + 关键词强调轨的剪映原生字幕草稿"
    )
    parser.add_argument(
        "--source",
        required=True,
        type=Path,
        help="视频素材绝对路径",
    )
    parser.add_argument(
        "--transcript",
        type=Path,
        help="口播转写 JSON（含 segments/start/end/text，可选 keyword/keywords）",
    )
    parser.add_argument(
        "--script",
        type=Path,
        help="带时间戳的口播稿文本：[mm:ss-mm:ss] 正文 | 关键词=blue",
    )
    parser.add_argument(
        "--keywords",
        type=Path,
        help="可选关键词表：JSON 数组/对象，或每行 关键词=颜色 的文本文件",
    )
    parser.add_argument("--drafts-root", type=Path, help="剪映 JianyingPro Drafts 根目录")
    parser.add_argument("--project-name", required=True, help="目标剪映草稿名")
    parser.add_argument("--duration", type=float, help="省略时自动读取视频时长")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1440)
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_CHARS,
        help=(
            f"自动分句时单条字幕的最大字数（默认 {DEFAULT_MAX_CHARS}）；"
            "超长片段按标点和字数拆分并按字符占比对齐时间；传 0 关闭自动分句"
        ),
    )
    parser.add_argument(
        "--no-auto-keywords",
        action="store_true",
        help="禁止自动从正文提取关键词；没有显式关键词时报错",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="仅用于更新已明确指定的专用测试草稿",
    )
    parser.add_argument(
        "--replace-encrypted-test-draft",
        action="store_true",
        help="仅用于整目录备份后替换已加密的专用测试草稿",
    )
    parser.add_argument("--backup-root", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只生成计划、校验报告和关键词清单，不写入草稿",
    )
    args = parser.parse_args(argv)

    if args.transcript is not None and args.script is not None:
        parser.error("--transcript 与 --script 只能提供一个")
    if args.transcript is None and args.script is None:
        parser.error(
            "缺少口播稿或口播转写：请先提供 --transcript（含 segments/start/end/text "
            "的转写 JSON）或带时间戳的 --script 口播稿；不会凭空编造字幕。"
        )
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if args.width <= 0 or args.height <= 0 or args.fps <= 0:
        parser.error("--width / --height / --fps 必须大于 0")
    if args.max_chars < 0:
        parser.error("--max-chars 不能为负数；传 0 表示关闭自动分句")
    if not args.dry_run and args.drafts_root is None:
        parser.error("真实写入必须提供 --drafts-root；只做计划校验请加 --dry-run")
    if args.replace_encrypted_test_draft and not args.replace_existing:
        parser.error("--replace-encrypted-test-draft 必须与 --replace-existing 同时使用")
    return args


def resolve_duration(args: argparse.Namespace) -> float:
    if args.duration is not None:
        return float(args.duration)
    return probe_video_duration(args.source)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)

    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    args.source = source

    input_path = args.transcript if args.transcript is not None else args.script
    assert input_path is not None
    input_path = input_path.expanduser().resolve()
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    if args.keywords is not None:
        args.keywords = args.keywords.expanduser().resolve()
        if not args.keywords.is_file():
            raise FileNotFoundError(args.keywords)
    if args.drafts_root is not None:
        args.drafts_root = args.drafts_root.expanduser().resolve()
    if args.backup_root is not None:
        args.backup_root = args.backup_root.expanduser().resolve()
    if args.report is not None:
        args.report = args.report.expanduser().resolve()

    duration = resolve_duration(args)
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
        canvas=Canvas(width=args.width, height=args.height, fps=args.fps),
    )
    validation = TimelineValidator().validate(timeline)
    if not validation.ok:
        raise RuntimeError(json.dumps(validation.to_dict(), ensure_ascii=False))

    plan = to_jianying_plan(
        timeline,
        project_name=args.project_name,
        overwrite=args.replace_existing,
    )
    summary = keyword_captions_summary(captions)
    base_report = {
        "source": str(source),
        "input": str(input_path),
        "keywords_file": str(args.keywords) if args.keywords is not None else None,
        "duration_seconds": duration,
        "max_chars": args.max_chars,
        "theme": YANBO_THREE_COLOR.to_dict(),
        "summary": summary,
        "timeline": timeline.to_dict(),
        "validation": validation.to_dict(),
    }

    if args.dry_run:
        report = {"mode": "dry-run", **base_report, "plan": plan.to_dict()}
        write_report(args.report, report)
        print(
            json.dumps(
                {
                    "mode": "dry-run",
                    "source": str(source),
                    "duration_seconds": duration,
                    "theme": YANBO_THREE_COLOR.name,
                    "tracks": [track.name for track in timeline.tracks],
                    "caption_count": summary["caption_count"],
                    "keyword_count": summary["keyword_count"],
                    "colors_used": summary["colors_used"],
                    "semantic_categories": summary["semantic_categories"],
                    "keywords": [
                        {
                            "id": item["id"],
                            "keyword": item["keyword"],
                            "color_role": item["color_role"],
                            "semantic_category": item["semantic_category"],
                            "keyword_source": item["keyword_source"],
                            "start": item["start"],
                            "end": item["end"],
                        }
                        for item in summary["captions"]
                    ],
                    "validation": validation.to_dict(),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    backend = LocalJianyingBackend(
        args.drafts_root,
        allow_replace=args.replace_existing,
        allow_encrypted_replace=args.replace_encrypted_test_draft,
        backup_root=args.backup_root,
    )
    result = execute_jianying_plan(plan, backend)
    report = {"mode": "write", **base_report, "result": result}
    write_report(args.report, report)
    print(json.dumps(result["saved"], ensure_ascii=False, indent=2))
    return 0


def write_report(path: Path | None, report: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    raise SystemExit(main())
