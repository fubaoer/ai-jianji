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
    DEFAULT_BREATH_MAX,
    DEFAULT_KEEP_PAUSE,
    DEFAULT_SILENCE_MIN,
    DEFAULT_SILENCE_NOISE,
    LocalJianyingBackend,
    PauseTighteningError,
    TimelineValidator,
    build_pause_tightening_timeline,
    execute_jianying_plan,
    load_pause_plan,
    pause_tightening_summary,
    plan_from_audio,
    plan_from_transcript,
    probe_video_duration,
    to_jianying_plan,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "检测口播停顿、换气、整句口癖和重复开头，输出切点清单与 source range plan，"
            "用剪映原生多段视频轨收紧节奏"
        )
    )
    parser.add_argument("--source", required=True, type=Path, help="视频素材绝对路径")
    parser.add_argument(
        "--transcript",
        type=Path,
        help="可选口播转写 JSON（segments/start/end/text）；省略时用本地静音检测",
    )
    parser.add_argument(
        "--keep-pause",
        type=float,
        default=DEFAULT_KEEP_PAUSE,
        help=f"每处停顿保留的自然停顿秒数（默认 {DEFAULT_KEEP_PAUSE}）",
    )
    parser.add_argument(
        "--breath-max",
        type=float,
        default=DEFAULT_BREATH_MAX,
        help=f"不超过该秒数的停顿标记为换气 breath，超过标记为 pause（默认 {DEFAULT_BREATH_MAX}）",
    )
    parser.add_argument("--noise", default=DEFAULT_SILENCE_NOISE, help="ffmpeg silencedetect 噪声阈值")
    parser.add_argument(
        "--silence-min",
        type=float,
        default=DEFAULT_SILENCE_MIN,
        help="ffmpeg silencedetect 最短静音时长",
    )
    parser.add_argument(
        "--no-captions",
        action="store_true",
        help="不把转写字幕写入草稿（默认转写模式下生成一条原生口播字幕轨）",
    )
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--drafts-root", type=Path, help="剪映 JianyingPro Drafts 根目录")
    parser.add_argument("--project-name", required=True, help="目标剪映草稿名")
    parser.add_argument("--duration", type=float, help="省略时自动读取视频时长")
    parser.add_argument(
        "--plan",
        type=Path,
        help="复用已确认的 dry-run 报告或切点计划 JSON 进行写入，不重新检测",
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
        help="只输出切点清单、source range plan、剪映操作计划和校验报告，不写入草稿",
    )
    args = parser.parse_args(argv)

    if args.keep_pause < 0:
        parser.error("--keep-pause 不能为负数")
    if args.breath_max <= 0:
        parser.error("--breath-max 必须大于 0")
    if args.breath_max < args.keep_pause:
        parser.error("--breath-max 不能小于 --keep-pause")
    if args.silence_min <= 0:
        parser.error("--silence-min 必须大于 0")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if args.width <= 0 or args.height <= 0 or args.fps <= 0:
        parser.error("--width / --height / --fps 必须大于 0")
    if args.plan is not None and args.transcript is not None:
        parser.error("--plan 与 --transcript 不能同时使用")
    if not args.dry_run and args.drafts_root is None:
        parser.error("真实写入必须提供 --drafts-root；只做计划校验请加 --dry-run")
    if args.replace_encrypted_test_draft and not args.replace_existing:
        parser.error("--replace-encrypted-test-draft 必须与 --replace-existing 同时使用")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)

    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    args.source = source
    if args.transcript is not None:
        args.transcript = args.transcript.expanduser().resolve()
        if not args.transcript.is_file():
            raise FileNotFoundError(args.transcript)
    if args.plan is not None:
        args.plan = args.plan.expanduser().resolve()
        if not args.plan.is_file():
            raise FileNotFoundError(args.plan)
    if args.drafts_root is not None:
        args.drafts_root = args.drafts_root.expanduser().resolve()
    if args.backup_root is not None:
        args.backup_root = args.backup_root.expanduser().resolve()
    if args.report is not None:
        args.report = args.report.expanduser().resolve()

    try:
        if args.plan is not None:
            plan = load_pause_plan(args.plan)
            plan_source = Path(plan.source).expanduser().resolve()
            if plan_source != source:
                raise PauseTighteningError(
                    f"切点计划的源视频与 --source 不一致：{plan_source} != {source}"
                )
            duration = plan.source_duration
        else:
            duration = (
                float(args.duration)
                if args.duration is not None
                else probe_video_duration(source)
            )
            if args.transcript is not None:
                try:
                    data = json.loads(
                        args.transcript.read_text(encoding="utf-8-sig")
                    )
                except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise PauseTighteningError(
                        f"无法读取口播转写 JSON：{args.transcript}"
                    ) from exc
                plan = plan_from_transcript(
                    source,
                    duration,
                    data,
                    keep_pause=args.keep_pause,
                    breath_max=args.breath_max,
                )
            else:
                plan = plan_from_audio(
                    source,
                    duration,
                    keep_pause=args.keep_pause,
                    breath_max=args.breath_max,
                    noise=args.noise,
                    min_duration=args.silence_min,
                )
    except PauseTighteningError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    timeline = build_pause_tightening_timeline(
        plan,
        canvas=Canvas(width=args.width, height=args.height, fps=args.fps),
        include_captions=not args.no_captions,
    )
    validation = TimelineValidator().validate(timeline)
    if not validation.ok:
        raise RuntimeError(json.dumps(validation.to_dict(), ensure_ascii=False))

    jianying_plan = to_jianying_plan(
        timeline,
        project_name=args.project_name,
        overwrite=args.replace_existing,
    )
    summary = pause_tightening_summary(plan)
    base_report = {
        "source": str(source),
        "transcript": str(args.transcript) if args.transcript is not None else None,
        "plan_file": str(args.plan) if args.plan is not None else None,
        "duration_seconds": duration,
        "keep_pause": plan.keep_pause,
        "summary": summary,
        "plan": plan.to_dict(),
        "timeline": timeline.to_dict(),
        "validation": validation.to_dict(),
    }

    if args.dry_run:
        report = {
            "mode": "dry-run",
            **base_report,
            "jianying_plan": jianying_plan.to_dict(),
        }
        write_report(args.report, report)
        print(
            json.dumps(
                {
                    "mode": "dry-run",
                    "source": str(source),
                    "source_duration_seconds": summary["source_duration_seconds"],
                    "tightened_duration_seconds": summary["tightened_duration_seconds"],
                    "removed_seconds": summary["removed_seconds"],
                    "keep_pause_seconds": summary["keep_pause_seconds"],
                    "cut_count": summary["cut_count"],
                    "cuts_by_reason": summary["cuts_by_reason"],
                    "keep_range_count": summary["keep_range_count"],
                    "caption_count": summary["caption_count"],
                    "tracks": [track.name for track in timeline.tracks],
                    "cuts": summary["cuts"],
                    "keep_ranges": summary["keep_ranges"],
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
    result = execute_jianying_plan(jianying_plan, backend)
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
