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
    PrivacyMaskError,
    build_privacy_box_timeline,
    probe_video_duration,
    redact_video,
)
from ai_jianji.cli_support import (  # noqa: E402
    canvas_from_args,
    finish_timeline,
    resolve_output_arguments,
    write_report,
)
from ai_jianji.compositions.privacy_mask import (  # noqa: E402
    FALLBACK_REASON,
    build_mosaic_filter,
    parse_box,
    probe_video_size,
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="公开预览人脸打码：mosaic 为 FFmpeg 不可逆马赛克回退；box 为草稿内可编辑遮挡块"
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument(
        "--box",
        action="append",
        default=[],
        help="人脸框 x,y,w,h（归一化 0-1，可重复，同一人多次出现需分别给框）",
    )
    parser.add_argument("--mode", choices=("mosaic", "box"), default="mosaic")
    parser.add_argument("--output", type=Path, help="mosaic 模式输出预览文件")
    parser.add_argument("--block-size", type=int, default=18)
    parser.add_argument("--source-size", help="素材尺寸 宽x高，省略时自动探测")
    parser.add_argument("--duration", type=float)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--drafts-root", type=Path)
    parser.add_argument("--project-name", default="AI剪辑_隐私遮挡")
    parser.add_argument("--replace-existing", action="store_true")
    parser.add_argument("--replace-encrypted-test-draft", action="store_true")
    parser.add_argument("--backup-root", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not args.box:
        parser.error("至少需要一个 --box x,y,w,h")
    if args.block_size < 2:
        parser.error("--block-size 必须 >= 2")
    if args.mode == "mosaic" and args.output is None:
        parser.error("mosaic 模式需要 --output 指定打码后的预览文件")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if args.width <= 0 or args.height <= 0 or args.fps <= 0:
        parser.error("--width / --height / --fps 必须大于 0")
    if args.mode == "box" and not args.dry_run and args.drafts_root is None:
        parser.error("box 模式真实写入必须提供 --drafts-root；只做计划校验请加 --dry-run")
    if args.replace_encrypted_test_draft and not args.replace_existing:
        parser.error("--replace-encrypted-test-draft 必须与 --replace-existing 同时使用")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    resolve_output_arguments(args)
    try:
        boxes = [parse_box(item) for item in args.box]
    except PrivacyMaskError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    if args.mode == "mosaic":
        try:
            if args.source_size:
                width_text, _, height_text = args.source_size.lower().partition("x")
                width, height = int(width_text), int(height_text)
            else:
                width, height = probe_video_size(source)
            filter_complex, label = build_mosaic_filter(
                width,
                height,
                boxes,
                block_size=args.block_size,
            )
        except (ValueError, PrivacyMaskError) as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2
        output = args.output.expanduser().resolve()
        base = {
            "mode": "mosaic",
            "source": str(source),
            "output": str(output),
            "boxes": [box.to_dict() for box in boxes],
            "block_size": args.block_size,
            "size": [width, height],
            "fallback": True,
            "fallback_reason": FALLBACK_REASON,
            "filter_complex": filter_complex,
            "filter_label": label,
        }
        if args.dry_run:
            report = {"mode": "dry-run", **base}
            write_report(args.report, report)
            print(json.dumps({**base, "mode": "dry-run"}, ensure_ascii=False, indent=2))
            return 0
        try:
            result = redact_video(
                source,
                output,
                boxes,
                block_size=args.block_size,
                width=width,
                height=height,
            )
        except (OSError, PrivacyMaskError) as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2
        report = {"mode": "write", **base, "result": result}
        write_report(args.report, report)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    duration = float(args.duration) if args.duration is not None else probe_video_duration(source)
    try:
        timeline = build_privacy_box_timeline(
            str(source),
            duration,
            boxes,
            canvas=canvas_from_args(args),
        )
    except (ValueError, PrivacyMaskError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    summary = {
        "mode": "box",
        "box_count": len(boxes),
        "boxes": [box.to_dict() for box in boxes],
        "reversible": True,
        "fallback": False,
        "note": timeline.metadata.get("note"),
    }
    return finish_timeline(
        args,
        timeline,
        summary=summary,
        report_extra={"fallback_reason": FALLBACK_REASON},
    )


if __name__ == "__main__":
    raise SystemExit(main())
