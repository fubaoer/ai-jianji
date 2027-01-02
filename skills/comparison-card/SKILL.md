---
name: comparison-card
description: A/B、前后对比、两个观点或两组数据的对比卡片：左右两块原生纯色底板 + 各自标题与要点原生文字轨 + 中间 VS 标识。静态展示，不改原视频。
---

# 对比卡片

在指定时间窗叠加左右双栏对比卡：左右底板（深色纯色图层）、左右标题（蓝/红分色）、左右要点
（各 1–4 条，多行原生文字块）和中间 VS 标识。文字全部为独立原生文字轨，不烘焙进底板。

## 输入

- 视频路径（`--source`）
- `--left-title` / `--right-title`（必填）
- `--left-point` / `--right-point`（可重复，各 1–4 条）
- `--start` / `--end`（默认整段）
- `--left-color` / `--right-color`（默认 `#4DA3FF` / `#FF5A4A`）

## 用法

```powershell
.venv\Scripts\python.exe skills\comparison-card\scripts\run.py `
  --source "<视频绝对路径>" `
  --left-title "之前" --left-point "没有字幕" --left-point "节奏拖沓" `
  --right-title "之后" --right-point "双轨字幕" --right-point "节奏紧凑" `
  --start 1 --end 6 `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查轨道 `原视频 / 左侧底板 / 右侧底板 / 左侧标题 / 右侧标题 / 左侧要点 /
右侧要点 / 对比标识`，`validation.ok=true`，确认后再写入专用测试草稿。

## 限制

- 每列最多 4 条要点，整列为单个多行文字块（不能逐条混色）。
- 底板为纯色图片图层，可在剪映继续调整。
