# AI剪辑基础组件参考

## Canvas

```python
Canvas(width=1080, height=1440, fps=30)
```

定义画布分辨率和帧率。

## Video

```python
Video(
    src="input.mp4",
    clip_id="source_video",
    track_name="原视频",
    start=0.0,
    duration=None,
    source_start=0.0,
    volume=1.0,
    fit="contain",
    crop=None,
    transform=None,
)
```

生成视频轨。需要指定裁剪或位置时，可传 `VideoCrop` 与 `ClipTransform`。
`source_start` 是源素材入点（秒），写入剪映原生 `source_timerange`。

## TightenedVideo

```python
from ai_jianji import KeepRange, TightenedVideo

TightenedVideo(
    source="input.mp4",
    keep_ranges=(
        KeepRange(start=0.0, end=2.1, timeline_start=0.0),
        KeepRange(start=2.4, end=4.1, timeline_start=2.1),
    ),
)
```

把同一条源视频按保留范围切成多段原生片段：每段写入 `source_start` 与收紧后时间线位置，
不生成预裁代理。通常由 `skills/pause-tightening` 的切点计划生成，不手工拼装。

## VideoCrop

```python
VideoCrop.vertical(top=0.04, bottom=0.54)
```

使用归一化四角坐标描述原生裁剪区域。

## ClipTransform

```python
ClipTransform(x=0.0, y=0.5, scale_x=1.0, scale_y=1.0)
```

表示剪映片段的原生位置、缩放、旋转、透明度和翻转。

## SplitScreen

```python
SplitScreen.same_source_50_50(
    "input.mp4",
    direction="top-bottom",
    duration=49.386,
    first_volume=1.0,
    second_volume=0.0,
)
```

通用 50:50 二分屏组件。两个分区可以是 `SplitPane`、`TranscriptPane` 或 `TextPane`，其中
`SplitPane.captions` 承载主视频内部底部的 `SpeechCaptions`；`direction` 支持
`top-bottom` 和 `left-right`。同源上下预设使用
`transform_y=0.5/-0.5`；左右预设使用 `transform_x=-0.5/0.5`。

```python
SplitScreen(
    first=SplitPane(
        "left.mp4",
        "左方视频",
        "left",
        VideoCrop.vertical(left=0.25, right=0.75),
        ClipTransform(x=-0.5),
    ),
    second=SplitPane(
        "right.png",
        "右方图片",
        "right",
        VideoCrop.vertical(left=0.25, right=0.75),
        ClipTransform(x=0.5),
    ),
    direction="left-right",
)
```

## SpeechCaptions

```python
SpeechCaptions(
    cues=(
        Cue("c1", "第一句口播", 0.0, 2.0),
        Cue("c2", "第二句口播", 2.2, 4.0),
    ),
    style=TextStyle(...),
)
```

加到主视频 `SplitPane(captions=...)` 上，默认贴在该视频分区内部底部；
上下布局使用分区下沿，左右布局使用分区底部并限制行宽。

## TranscriptPane

```python
TranscriptPane(
    cues=(
        Cue("c1", "第一句口播", 0.0, 2.0),
        Cue("c2", "第二句口播", 2.2, 4.0),
    ),
    style=TextStyle(...),
    duration=49.85,
    background_source=None,
)
```

用同一剪映原生文字轨把逐句口播显示在另一侧黑色内容板上。这是用户明确要求的特殊模式；
普通二分屏默认使用主视频内部 `SpeechCaptions`，不要自动把逐句字幕放到另一侧黑板。

## TextBlock 与 TextPane

```python
TextPane(
    blocks=(
        TextBlock(
            id="title",
            text="标题",
            style=TextStyle(
                font="烟波宋",
                size=12,
                color=Color("#FFFFFF"),
                stroke=Stroke(Color("#000000"), 30),
                transform_y=0.0,
            ),
        ),
    ),
    duration=49.85,
    background_source=None,       # 省略时使用纯黑板
    background_color=Color("#000000"),
)
```

`TextPane` 用于另一侧的静态摘要、标题或要点；默认使用黑色背景板，也可用图片做背景板。
`TranscriptPane` 只用于“逐句字幕直接在黑色内容板”的特殊模式。

旧接口 `StackSplit.same_source_5x5(...)` 仍保留为上下同源兼容入口。公开预览中的人物必须逐处打码。

## Cue

```python
Cue(id="b1", text="正文内容", start=0.0, end=3.0)
```

正文和标题的时间片段。

## Caption

```python
Caption(
    cues=(Cue(...),),
    theme=YANBO_THREE_COLOR,
    track_name="正文",
)
```

生成独立正文轨。关键词仍保留在正文中，不在正文样式里改色。

## KeywordCue

```python
KeywordCue(
    id="k1",
    text="关键词",
    start=0.0,
    end=3.0,
    color_role="blue",
)
```

`color_role` 只允许主题定义的 `blue / red / yellow`。

## KeywordEmphasis

```python
KeywordEmphasis(
    cues=(KeywordCue(...),),
    theme=YANBO_THREE_COLOR,
    track_name="强调词",
)
```

生成独立强调轨，不修改正文；默认最多三色、无动画。

需要完整可执行流程（口播转写/口播稿 → 正文轨 + 强调轨 → dry-run 计划）时，直接使用
`skills/keyword-captions/SKILL.md` 与其 `scripts/run.py`，不要手工拼这两条轨。

## Title

```python
Title(
    cues=(Cue(...),),
    theme=YANBO_THREE_COLOR,
    track_name="标题",
)
```

生成标题轨。

## SafeZone

```python
SafeZone()
```

默认 3:4 竖屏安全区：上 0、下 120、左 60、右 60。

## TimelineBuilder

```python
timeline = (
    TimelineBuilder("项目名", Canvas(1080, 1440, 30))
    .add(Video("input.mp4"))
    .add(Caption(...))
    .add(KeywordEmphasis(...))
    .build(duration=60.0)
)
```

## TimelineValidator

```python
report = TimelineValidator().validate(timeline)
```

主要错误码：

- `timeline.overlap`
- `clip.start`
- `clip.end`
- `clip.duration`
- `text.transform_x`
- `text.transform_y`
- `emphasis.colors`
- `safe_area.width`
- `safe_area.height`

## FFmpeg 预览

```python
write_ass(timeline, "build/preview.ass")
render_preview(
    timeline,
    "build/preview.mp4",
    duration=10.0,
    fonts_dir="fonts",
    options=AssPreviewOptions(
        font_substitutions={"烟波宋": "猫啃网烟波宋-B"}
    ),
)
```

## 剪映操作计划

```python
plan = to_jianying_plan(timeline, project_name="新剪映草稿")
result = execute_jianying_plan(plan, backend)
```

后端协议：

- `create_project(payload)`
- `add_video(payload)`
- `add_audio(payload)`
- `add_text(payload)`
- `save(payload)`

## LocalJianyingBackend

```python
backend = LocalJianyingBackend(
    drafts_root,
    allow_replace=False,
)
result = execute_jianying_plan(plan, backend)
```

默认在新草稿目录中生成，不覆盖已有草稿；只更新专用测试草稿时显式设置
`allow_replace=True` 并让计划携带 `overwrite=True`。检测到剪映正在运行时后端会拒绝写入。
当前已实现 `create_project / add_video / add_text / save`；`add_video` 同时支持视频和图片，
`add_text` 写入剪映原生文字轨；独立音频轨尚未接入。
