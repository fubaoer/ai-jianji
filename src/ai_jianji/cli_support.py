from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .core import Canvas, Timeline
from .jianying import execute_jianying_plan, to_jianying_plan
from .jianying_local import LocalJianyingBackend
from .validator import TimelineValidator


def add_output_arguments(
    parser: argparse.ArgumentParser,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: float = 30.0,
) -> None:
    """为 Skill 脚本添加统一的画布、草稿写入与 dry-run 参数。"""
    parser.add_argument("--width", type=int, default=width)
    parser.add_argument("--height", type=int, default=height)
    parser.add_argument("--fps", type=float, default=fps)
    parser.add_argument("--drafts-root", type=Path, help="剪映 JianyingPro Drafts 根目录")
    parser.add_argument("--project-name", required=True, help="目标剪映草稿名")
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
        help="只输出计划与校验报告，不写入草稿",
    )


def validate_output_arguments(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.width <= 0 or args.height <= 0 or args.fps <= 0:
        parser.error("--width / --height / --fps 必须大于 0")
    if not args.dry_run and args.drafts_root is None:
        parser.error("真实写入必须提供 --drafts-root；只做计划校验请加 --dry-run")
    if args.replace_encrypted_test_draft and not args.replace_existing:
        parser.error("--replace-encrypted-test-draft 必须与 --replace-existing 同时使用")


def resolve_output_arguments(args: argparse.Namespace) -> None:
    if args.drafts_root is not None:
        args.drafts_root = args.drafts_root.expanduser().resolve()
    if args.backup_root is not None:
        args.backup_root = args.backup_root.expanduser().resolve()
    if args.report is not None:
        args.report = args.report.expanduser().resolve()


def canvas_from_args(args: argparse.Namespace) -> Canvas:
    return Canvas(width=args.width, height=args.height, fps=args.fps)


def write_report(path: Path | None, report: dict[str, Any]) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def finish_timeline(
    args: argparse.Namespace,
    timeline: Timeline,
    *,
    summary: dict[str, Any] | None = None,
    report_extra: dict[str, Any] | None = None,
) -> int:
    """统一完成校验、剪映操作计划、dry-run 报告或真实草稿写入。"""
    validation = TimelineValidator().validate(timeline)
    if not validation.ok:
        raise RuntimeError(json.dumps(validation.to_dict(), ensure_ascii=False))
    plan = to_jianying_plan(
        timeline,
        project_name=args.project_name,
        overwrite=args.replace_existing,
    )
    base_report: dict[str, Any] = {
        "summary": summary or {},
        "timeline": timeline.to_dict(),
        "validation": validation.to_dict(),
        **(report_extra or {}),
    }
    if args.dry_run:
        report = {"mode": "dry-run", **base_report, "jianying_plan": plan.to_dict()}
        write_report(args.report, report)
        payload = {
            "mode": "dry-run",
            "tracks": [track.name for track in timeline.tracks],
            "duration_seconds": timeline.duration,
            "validation": validation.to_dict(),
            **(summary or {}),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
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
