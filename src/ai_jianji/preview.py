from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from .core import TextCue, TextStyle, Timeline


def ass_time(seconds: float) -> str:
    centiseconds = max(0, int(round(seconds * 100)))
    hours, centiseconds = divmod(centiseconds, 360000)
    minutes, centiseconds = divmod(centiseconds, 6000)
    secs, centiseconds = divmod(centiseconds, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"


def ass_color(value: str) -> str:
    raw = value.lstrip("#")
    return f"&H00{raw[4:6]}{raw[2:4]}{raw[0:2]}&".upper()


def escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def wrap_text(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return escape_ass(text)
    midpoint = (len(text) + 1) // 2
    return escape_ass(text[:midpoint]) + r"\N" + escape_ass(text[midpoint:])


@dataclass(frozen=True)
class AssPreviewOptions:
    size_scale: float = 5.0
    outline_scale: float = 0.15
    wrap_at: int = 15
    font_substitutions: Mapping[str, str] | None = None


def build_ass(
    timeline: Timeline,
    *,
    duration: float | None = None,
    options: AssPreviewOptions | None = None,
) -> str:
    opts = options or AssPreviewOptions()
    limit = timeline.duration if duration is None else min(duration, timeline.duration)
    width = timeline.canvas.width
    height = timeline.canvas.height

    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "ScaledBorderAndShadow: yes",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,Arial,48,&H00FFFFFF,&H00FFFFFF,&H00000000,"
        "&H00000000,0,0,0,0,100,100,0,0,1,4,0,5,0,0,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    layer = 0
    for track in timeline.tracks:
        if track.kind != "text":
            continue
        layer += 1
        for cue in track.clips:
            if not isinstance(cue, TextCue):
                continue
            start = max(0.0, cue.start)
            end = min(cue.end, limit)
            if end <= start:
                continue
            font = cue.style.font
            if opts.font_substitutions and font in opts.font_substitutions:
                font = opts.font_substitutions[font]
            font_size = max(1, int(round(cue.style.size * opts.size_scale)))
            outline = max(1, int(round(cue.style.stroke.width * opts.outline_scale)))
            x = int(round(width / 2 + cue.style.transform_x * width / 2))
            y = int(round(height / 2 - cue.style.transform_y * height / 2))
            text = (
                wrap_text(cue.text, opts.wrap_at)
                if cue.style.auto_wrapping
                else escape_ass(cue.text)
            )
            override = (
                f"{{\\an5\\pos({x},{y})\\fn{font}\\fs{font_size}"
                f"\\bord{outline}\\shad0\\c{ass_color(cue.style.color.value)}"
                f"\\3c{ass_color(cue.style.stroke.color.value)}}}"
            )
            lines.append(
                f"Dialogue: {layer},{ass_time(start)},{ass_time(end)},Default,,"
                f"0,0,0,,{override}{text}"
            )

    return "\n".join(lines) + "\n"


def write_ass(
    timeline: Timeline,
    output_path: str | Path,
    *,
    duration: float | None = None,
    options: AssPreviewOptions | None = None,
) -> Path:
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        build_ass(timeline, duration=duration, options=options),
        encoding="utf-8-sig",
    )
    return target


def _filter_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace(":", r"\:")


def render_preview(
    timeline: Timeline,
    output_path: str | Path,
    *,
    video_src: str | Path | None = None,
    duration: float | None = None,
    fonts_dir: str | Path | None = None,
    ffmpeg: str = "ffmpeg",
    crf: int = 20,
    options: AssPreviewOptions | None = None,
) -> Path:
    if not timeline.tracks:
        raise ValueError("Timeline is empty")
    source = Path(video_src) if video_src else Path(timeline.video_source())
    if not source.exists():
        raise FileNotFoundError(source)

    target = Path(output_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    ass_path = target.with_suffix(".ass")
    write_ass(timeline, ass_path, duration=duration, options=options)

    width = timeline.canvas.width
    height = timeline.canvas.height
    ass_expression = f"ass=filename='{_filter_path(ass_path)}'"
    if fonts_dir:
        ass_expression += f":fontsdir='{_filter_path(Path(fonts_dir))}'"
    video_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,{ass_expression}"
    )
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source.resolve()),
    ]
    if duration is not None:
        command += ["-t", str(duration)]
    command += [
        "-vf",
        video_filter,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(target),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return target
