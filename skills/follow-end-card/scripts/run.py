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

from ai_jianji import FollowEndCard, render_follow_end_card  # noqa: E402
from ai_jianji.cli_support import write_report  # noqa: E402


def parse_crop(value: str) -> tuple[int, int, int, int]:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("--avatar-crop 需要 left,top,right,bottom 四个整数")
    try:
        left, top, right, bottom = (int(part) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"无效裁剪：{value}") from exc
    return left, top, right, bottom


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="关注片尾操作 Skill：头像、文案、颜色、时长参数化，渲染关注引导片尾视频"
    )
    parser.add_argument("--avatar", required=True, type=Path, help="圆形头像图片")
    parser.add_argument("--line1", default="关注我")
    parser.add_argument("--line2", default="学剪辑超简单")
    parser.add_argument("--duration", type=float, default=1.3)
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--background", default="#000000")
    parser.add_argument("--accent", default="#FC254B")
    parser.add_argument("--text-color", default="#F6D403")
    parser.add_argument("--ring-color", default="#FFFFFF")
    parser.add_argument("--avatar-crop", type=parse_crop)
    parser.add_argument("--font-path")
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--output", type=Path, help="输出 mp4 路径")
    parser.add_argument("--contact-sheet", type=Path, help="可选接触表图片输出")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not args.dry_run and args.output is None:
        parser.error("真实渲染需要 --output；只检查参数请加 --dry-run")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    avatar = args.avatar.expanduser().resolve()
    if args.report is not None:
        args.report = args.report.expanduser().resolve()
    if args.output is not None:
        args.output = args.output.expanduser().resolve()
    if args.contact_sheet is not None:
        args.contact_sheet = args.contact_sheet.expanduser().resolve()
    if args.audio is not None:
        args.audio = args.audio.expanduser().resolve()
    try:
        card = FollowEndCard(
            avatar_image=str(avatar),
            line1=args.line1,
            line2=args.line2,
            duration=args.duration,
            width=args.width,
            height=args.height,
            fps=args.fps,
            background=args.background,
            accent=args.accent,
            text_color=args.text_color,
            ring_color=args.ring_color,
            avatar_crop=args.avatar_crop,
            font_path=args.font_path,
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    card_dict = card.to_dict()
    base = {
        "card": card_dict,
        "frame_count": card.frame_count,
        "output": str(args.output) if args.output else None,
        "renderer": "FollowEndCard(Pillow + ffmpeg 本地渲染)",
        "draft_native": False,
    }
    if args.dry_run:
        report = {"mode": "dry-run", **base}
        write_report(args.report, report)
        print(json.dumps({**base, "mode": "dry-run"}, ensure_ascii=False, indent=2))
        return 0
    if not avatar.is_file():
        print(f"错误：头像文件不存在：{avatar}", file=sys.stderr)
        return 2
    if args.audio is not None and not args.audio.is_file():
        print(f"错误：音频文件不存在：{args.audio}", file=sys.stderr)
        return 2
    try:
        output_path = render_follow_end_card(
            card,
            args.output,
            audio_path=args.audio,
            contact_sheet_path=args.contact_sheet,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    result = {
        "output": str(output_path),
        "contact_sheet": str(args.contact_sheet) if args.contact_sheet else None,
        "frame_count": card.frame_count,
        "duration_seconds": card.duration,
    }
    report = {"mode": "write", **base, "result": result}
    write_report(args.report, report)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
