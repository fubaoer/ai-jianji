from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_jianji import (  # noqa: E402
    Canvas,
    ClipTransform,
    Color,
    Cue,
    LocalJianyingBackend,
    SpeechCaptions,
    SplitPane,
    SplitScreen,
    Stroke,
    TextBlock,
    TextPane,
    TextStyle,
    TimelineBuilder,
    TimelineValidator,
    VideoCrop,
    execute_jianying_plan,
    probe_video_duration,
    to_jianying_plan,
)

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def parse_vertical_crop(value: str) -> VideoCrop:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(
            "裁剪参数必须为 left,top,right,bottom 四个 0-1 数值"
        )
    try:
        left, top, right, bottom = (float(part) for part in parts)
        return VideoCrop.vertical(
            left=left,
            top=top,
            right=right,
            bottom=bottom,
        )
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"无效裁剪参数：{value}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="用 SplitScreen 生成剪映原生 50:50 二分屏草稿"
    )
    parser.add_argument(
        "--source",
        type=Path,
        help="同源模式：使用一条视频同时生成两个 50:50 分区",
    )
    parser.add_argument(
        "--first",
        "--top",
        dest="first",
        type=Path,
        help="独立素材模式：第一分区视频或图片",
    )
    parser.add_argument(
        "--second",
        "--bottom",
        dest="second",
        type=Path,
        help="独立素材模式：第二分区视频或图片",
    )
    parser.add_argument(
        "--direction",
        choices=("top-bottom", "left-right"),
        default="top-bottom",
    )
    parser.add_argument("--drafts-root", required=True, type=Path)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--duration", type=float)
    parser.add_argument(
        "--first-crop",
        "--top-crop",
        dest="first_crop",
        type=parse_vertical_crop,
    )
    parser.add_argument(
        "--second-crop",
        "--bottom-crop",
        dest="second_crop",
        type=parse_vertical_crop,
    )
    parser.add_argument("--first-volume", "--top-volume", dest="first_volume", type=float, default=1.0)
    parser.add_argument(
        "--second-volume",
        "--bottom-volume",
        dest="second_volume",
        type=float,
        default=0.0,
    )
    parser.add_argument("--first-track-name", "--top-track-name", dest="first_track_name")
    parser.add_argument("--second-track-name", "--bottom-track-name", dest="second_track_name")
    parser.add_argument(
        "--text",
        help="在另一个分区创建文字 Pane；默认放在第二分区（下/右）",
    )
    parser.add_argument(
        "--transcript",
        type=Path,
        help="口播转写 JSON（含 segments/start/end/text），生成逐句同步文字轨",
    )
    parser.add_argument("--text-font", default="烟波宋")
    parser.add_argument("--text-size", type=float, default=10.0)
    parser.add_argument("--caption-size", type=float, default=12.0)
    parser.add_argument("--text-color", default="#FFFFFF")
    parser.add_argument("--text-stroke-color", default="#000000")
    parser.add_argument("--text-stroke-width", type=float, default=30.0)
    parser.add_argument("--text-align", type=int, choices=(0, 1, 2), default=1)
    parser.add_argument("--text-x", type=float, default=0.0)
    parser.add_argument("--text-y", type=float, default=0.0)
    parser.add_argument(
        "--text-background",
        type=Path,
        help="文字 Pane 的背景图片；省略时使用纯黑背景板",
    )
    parser.add_argument("--text-background-crop", type=parse_vertical_crop)
    parser.add_argument("--text-background-color", default="#000000")
    parser.add_argument("--text-block-id", default="main")
    parser.add_argument("--text-pane-prefix", default="text_pane")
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
    has_source = args.source is not None
    has_text = args.text is not None
    media_count = int(args.first is not None) + int(args.second is not None)
    if has_source:
        if has_text or media_count:
            parser.error("--source 不能与 --first / --second / --text 同时使用")
    elif has_text:
        if media_count != 1:
            parser.error("文字模式必须只提供一个媒体分区：--first 或 --second")
    elif media_count != 2:
        parser.error("双媒体模式必须同时提供 --first 和 --second")
    if args.text_background_crop is not None and args.text_background is None:
        parser.error("--text-background-crop 需要同时提供 --text-background")
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")
    if args.replace_encrypted_test_draft and not args.replace_existing:
        parser.error("--replace-encrypted-test-draft 必须与 --replace-existing 同时使用")
    return args


def resolve_duration(args: argparse.Namespace) -> float:
    if args.duration is not None:
        return float(args.duration)
    if args.source is not None:
        return probe_video_duration(args.source)

    media_paths = [args.source] if args.source is not None else [
        path for path in (args.first, args.second) if path is not None
    ]
    video_paths = [
        path
        for path in media_paths
        if path.suffix.lower() not in IMAGE_SUFFIXES
    ]
    if not video_paths:
        raise ValueError("没有视频素材时必须显式提供 --duration")
    return min(probe_video_duration(path) for path in video_paths)


def default_crop(direction: str) -> VideoCrop:
    if direction == "top-bottom":
        return VideoCrop.vertical(top=0.04, bottom=0.54)
    return VideoCrop.vertical(left=0.25, right=0.75, top=0.0, bottom=1.0)


def default_transforms(direction: str) -> tuple[ClipTransform, ClipTransform]:
    if direction == "top-bottom":
        return ClipTransform(y=0.5), ClipTransform(y=-0.5)
    return ClipTransform(x=-0.5), ClipTransform(x=0.5)


def load_transcript(path: Path, duration: float) -> tuple[Cue, ...]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取口播转写 JSON：{path}") from exc

    segments = data.get("segments") if isinstance(data, dict) else None
    if not isinstance(segments, list):
        raise ValueError("口播转写 JSON 必须包含 segments 数组")

    cues: list[Cue] = []
    previous_end = 0.0
    for index, segment in enumerate(segments, start=1):
        if not isinstance(segment, dict):
            continue
        text = str(segment.get("text") or "").strip()
        if not text:
            continue
        start = max(previous_end, float(segment.get("start", 0.0)))
        end = min(duration, float(segment.get("end", start)))
        if end <= start:
            continue
        cue_id = str(segment.get("id") or index)
        cues.append(Cue(cue_id, text, start, end))
        previous_end = end

    if not cues:
        raise ValueError(f"口播转写中没有可用句子：{path}")
    return tuple(cues)


def build_text_style(args: argparse.Namespace) -> TextStyle:
    return TextStyle(
        font=args.text_font,
        size=args.text_size,
        color=Color(args.text_color),
        stroke=Stroke(
            Color(args.text_stroke_color),
            args.text_stroke_width,
        ),
        transform_x=args.text_x,
        transform_y=args.text_y,
        align=args.text_align,
        auto_wrapping=True,
        max_line_width=0.82,
    )


def build_component(args: argparse.Namespace, duration: float) -> SplitScreen:
    captions = None
    if args.transcript is not None:
        media_paths = [args.source] if args.source is not None else [
            path for path in (args.first, args.second) if path is not None
        ]
        if not any(
            path.suffix.lower() not in IMAGE_SUFFIXES for path in media_paths
        ):
            raise ValueError("口播字幕需要至少一个视频素材")
        captions = SpeechCaptions(
            cues=load_transcript(args.transcript, duration),
            style=replace(
                build_text_style(args),
                size=args.caption_size,
                transform_x=0.0,
                transform_y=0.0,
            ),
        )

    if args.source is not None:
        if (
            args.first_crop is not None
            and args.second_crop is not None
            and args.first_crop != args.second_crop
        ):
            raise ValueError("同源模式的两个分区必须使用同一裁剪区域")
        crop = args.first_crop or args.second_crop or default_crop(args.direction)
        component = SplitScreen.same_source_50_50(
            str(args.source),
            direction=args.direction,
            duration=duration,
            crop=crop,
            first_volume=args.first_volume,
            second_volume=args.second_volume,
            first_track_name=args.first_track_name,
            second_track_name=args.second_track_name,
        )
        if captions is not None:
            component = replace(
                component,
                first=replace(component.first, captions=captions),
            )
        return component

    first_name, second_name = (
        ("上方素材", "下方素材")
        if args.direction == "top-bottom"
        else ("左方素材", "右方素材")
    )
    first_transform, second_transform = default_transforms(args.direction)

    if args.text is not None:
        style = build_text_style(args)
        background_source = (
            str(args.text_background)
            if args.text_background is not None
            else None
        )
        text_pane = TextPane(
            blocks=(
                TextBlock(
                    id=args.text_block_id,
                    text=args.text,
                    style=style,
                ),
            ),
            duration=duration,
            background_source=background_source,
            background_color=Color(args.text_background_color),
            background_crop=args.text_background_crop,
            track_prefix=args.text_pane_prefix,
        )
        if args.first is not None:
            media_pane = SplitPane(
                src=str(args.first),
                track_name=args.first_track_name or first_name,
                clip_id="split_first",
                crop=args.first_crop or default_crop(args.direction),
                transform=first_transform,
                volume=args.first_volume,
                duration=duration,
                captions=captions,
            )
            return SplitScreen(
                direction=args.direction,
                first=media_pane,
                second=text_pane,
            )

        media_pane = SplitPane(
            src=str(args.second),
            track_name=args.second_track_name or second_name,
            clip_id="split_second",
            crop=args.second_crop or default_crop(args.direction),
            transform=second_transform,
            volume=args.second_volume,
            duration=duration,
            captions=captions,
        )
        return SplitScreen(
            direction=args.direction,
            first=text_pane,
            second=media_pane,
        )

    return SplitScreen(
        direction=args.direction,
        first=SplitPane(
            src=str(args.first),
            track_name=args.first_track_name or first_name,
            clip_id="split_first",
            crop=args.first_crop or default_crop(args.direction),
            transform=first_transform,
            volume=args.first_volume,
            duration=duration,
            captions=captions,
        ),
        second=SplitPane(
            src=str(args.second),
            track_name=args.second_track_name or second_name,
            clip_id="split_second",
            crop=args.second_crop or default_crop(args.direction),
            transform=second_transform,
            volume=args.second_volume,
            duration=duration,
            captions=None,
        ),
    )


def main() -> int:
    args = parse_args()
    inputs = (
        [args.source]
        if args.source is not None
        else [path for path in (args.first, args.second) if path is not None]
    )
    if args.text_background is not None:
        inputs.append(args.text_background)
    if args.transcript is not None:
        inputs.append(args.transcript)
    for path in inputs:
        path = path.expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
    if args.source is not None:
        args.source = args.source.expanduser().resolve()
    else:
        if args.first is not None:
            args.first = args.first.expanduser().resolve()
        if args.second is not None:
            args.second = args.second.expanduser().resolve()
    if args.text_background is not None:
        args.text_background = args.text_background.expanduser().resolve()
    if args.transcript is not None:
        args.transcript = args.transcript.expanduser().resolve()

    duration = resolve_duration(args)
    component = build_component(args, duration)

    timeline = (
        TimelineBuilder(
            "SplitScreen 原生二分屏",
            Canvas(width=1080, height=1920, fps=30),
        )
        .add(component)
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
                    "direction": args.direction,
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
