---
name: progress-indicator
description: 进度条、章节进度和步骤进度：底条加填充条（原生纯色图层）与可选进度标签文字轨；支持静态进度值或按章节分段进度，不预渲染动画。
---

# 进度指示条

用底条（半透明白色纯色图层）+ 填充条（主题色纯色图层）+ 可选标签文字轨做进度指示。支持：
- 静态进度：`--progress 0..1` 计算填充宽度与左对齐位置，标签默认显示百分比；
- 章节/步骤进度：传章节表，每章在各自时间窗填充一段进度条，标签显示 `标题（i/N）`。

## 输入

- 视频路径（`--source`）
- `--progress`（0–1）或 `--chapters <章节.json>`（`[{start,end,title}]`）
- `--label`：自定义标签（静态模式）
- `--position-y`（默认 0.86）、`--bar-width`（900）、`--bar-height`（18）、`--color`（默认 `#4DA3FF`）

## 用法

```powershell
.venv\Scripts\python.exe skills\progress-indicator\scripts\run.py `
  --source "<视频绝对路径>" `
  --progress 0.65 `
  --label "已完成 65%" `
  --project-name "<目标草稿名>" --dry-run
```

章节模式：

```powershell
.venv\Scripts\python.exe skills\progress-indicator\scripts\run.py `
  --source "<视频绝对路径>" `
  --chapters "<chapters.json>" `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查轨道 `原视频 / 进度条底 / 进度条填充 / 进度标签` 与 `fill_width`，确认后再写入
专用测试草稿。

## 限制

- 没有连续增长关键帧：静态进度为固定值，章节进度为按章节跳变的分段填充。
- 进度条为纯色图片图层，不是矢量形状。
