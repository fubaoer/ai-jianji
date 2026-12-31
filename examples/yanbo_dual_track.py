from __future__ import annotations

import json
from pathlib import Path

from ai_jianji import (
    Canvas,
    Caption,
    Cue,
    KeywordCue,
    KeywordEmphasis,
    SafeZone,
    TimelineBuilder,
    TimelineValidator,
    Title,
    Video,
    to_jianying_plan,
    write_ass,
)


def build_example():
    return (
        TimelineBuilder(
            "AI剪辑示例",
            Canvas(width=1080, height=1440, fps=30),
            safe_zone=SafeZone(),
        )
        .add(Video("sample-input.mp4"))
        .add(
            Title(
                (
                    Cue("title-1", "给 AI 用的剪辑库", 0.0, 2.0),
                )
            )
        )
        .add(
            Caption(
                (
                    Cue("body-1", "有一位老师，整整努力了三年。", 0.0, 3.1),
                    Cue("body-2", "三年的时间，他才成为一个辅导老师。", 3.2, 6.0),
                )
            )
        )
        .add(
            KeywordEmphasis(
                (
                    KeywordCue("kw-1", "整整努力了三年", 0.4, 3.1, "blue"),
                    KeywordCue("kw-2", "辅导老师", 3.5, 6.0, "yellow"),
                )
            )
        )
        .build(duration=10.0)
    )


def main() -> None:
    output_dir = Path("build")
    output_dir.mkdir(exist_ok=True)

    timeline = build_example()
    report = TimelineValidator().validate(timeline)
    if not report.ok:
        raise SystemExit(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))

    (output_dir / "yanbo_timeline.json").write_text(
        timeline.to_json(),
        encoding="utf-8",
    )
    write_ass(timeline, output_dir / "yanbo_preview.ass")
    plan = to_jianying_plan(timeline, project_name="AI剪辑示例草稿")
    (output_dir / "yanbo_jianying_plan.json").write_text(
        json.dumps(plan.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "timeline": str(output_dir / "yanbo_timeline.json"),
                "preview_ass": str(output_dir / "yanbo_preview.ass"),
                "jianying_plan": str(output_dir / "yanbo_jianying_plan.json"),
                "validation": report.to_dict(),
                "jianying_operations": len(plan.operations),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
