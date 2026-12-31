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
    volume=1.0,
    fit="contain",
    crop=None,
    transform=None,
)
```

生成视频轨。需要指定裁剪或位置时，可传 `VideoCrop` 与 `ClipTransform`。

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

## StackSplit

```python
StackSplit.same_source_5x5(
    "input.mp4",
    duration=49.386,
    top_volume=1.0,
    bottom_volume=0.0,
)
```

生成两条引用同一原始素材的视频轨：上方轨 `transform_y=0.5`，下方轨
`transform_y=-0.5`，两轨共享原生裁剪区域。公开预览中的人物必须逐处打码。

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
当前首版实现 `create_project / add_video / save`，音频轨和文字轨暂未接入。
