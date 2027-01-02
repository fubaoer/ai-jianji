---
name: chapter-title
description: 生成章节标题、小节标签和顶部栏目条：一条常驻栏目条底板加按章节切换的原生章节标题/副标题文字轨。章节时间不能重叠或越界；只叠加图层，不改原视频。
---

# 章节标题与栏目条

用一条常驻栏目条底板（半透明纯色图层）+ 原生文字轨实现章节标题：每个章节一个带时间的
标题片段，可选副标题；章节切换时文字随轨道切换。

## 输入

- 视频路径（`--source`）
- 章节列表：`--chapters <章节.json>`（`[{"start","end","title","subtitle"}]`）
  或重复 `--chapter "START-END|标题|副标题"`（时间支持秒或 `mm:ss`，副标题可省略）
- `--no-bar` 关闭栏目条；`--bar-color`、`--bar-alpha`（默认 `#000000` / 0.62）
- 章节必须按时间递增、不重叠、不超出视频时长，否则报错

## 用法

```powershell
.venv\Scripts\python.exe skills\chapter-title\scripts\run.py `
  --source "<视频绝对路径>" `
  --chapter "00:00-00:04|开场|先抛问题" `
  --chapter "00:04-00:12|方法" `
  --project-name "<目标草稿名>" `
  --report "build\chapter_title_plan.json" `
  --dry-run
```

先 `--dry-run` 检查：轨道 `原视频 / 栏目条 / 章节标题 / 章节副标题`；章节标题片段数与章节数
一致且不重叠；栏目条位置 `y=0.62`；`validation.ok=true`；确认后再写入专用测试草稿。

## 限制

- 不生成章节进度条（用 `progress-indicator`）；不改变视频内容与原声。
- 栏目条是纯色图片图层，不是矢量形状。
