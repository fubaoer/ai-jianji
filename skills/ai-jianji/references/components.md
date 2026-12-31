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
)
```

生成视频轨。正式剪映输出默认保持原画面比例，不裁切、不拉伸。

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
