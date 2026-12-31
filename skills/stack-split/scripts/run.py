from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import (  # noqa: E402
    Canvas,
    LocalJianyingBackend,
    StackSplit,
    TimelineBuilder,
    TimelineValidator,
    execute_jianying_plan,
    probe_video_duration,
    to_jianying_plan,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="用 StackSplit 生成剪映原生上下 5:5 分屏草稿"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--drafts-root", required=True, type=Path)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--duration", type=float)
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
        help="只生成校验和剪映计划，不写入草稿",
    )
    args = parser.parse_args()
    if args.replace_encrypted_test_draft and not args.replace_existing:
        parser.error("--replace-encrypted-test-draft 必须与 --replace-existing 同时使用")
    return args


def main() -> int:
    args = parse_args()
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)

    duration = args.duration
    if duration is None:
        duration = probe_video_duration(source)
    if duration <= 0:
        raise ValueError("duration 必须大于 0")

    timeline = (
        TimelineBuilder(
            "StackSplit 原生上下分屏",
            Canvas(width=1080, height=1920, fps=30),
        )
        .add(
            StackSplit.same_source_5x5(
                str(source),
                duration=duration,
            )
        )
        .build(duration=duration)
    )
    validation = TimelineValidator().validate(timeline)
    if not validation.ok:
        raise RuntimeError(json.dumps(validation.to_dict(), ensure_ascii=False))

    plan = to_jianying_plan(
        timeline,
        project_name=args.project_name,
        overwrite=args.replace_existing,
    )

    if args.dry_run:
        report = {
            "mode": "dry-run",
            "timeline": timeline.to_dict(),
            "validation": validation.to_dict(),
            "plan": plan.to_dict(),
        }
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        print(
            json.dumps(
                {
                    "mode": "dry-run",
                    "duration_seconds": duration,
                    "tracks": [track.name for track in timeline.tracks],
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
    report = {
        "mode": "write",
        "timeline": timeline.to_dict(),
        "validation": validation.to_dict(),
        "result": result,
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps(result["saved"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
