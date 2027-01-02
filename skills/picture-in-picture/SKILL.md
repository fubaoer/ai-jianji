---
name: picture-in-picture
description: 画中画/小窗：主视频保持原样，叠加视频或图片小窗，支持剪映原生位置、缩放、圆角（矩形蒙版）、圆形蒙版、矩形蒙版与独立音量（可静音或保留原声）。状态：实验性（原生蒙版与变换结构已测试，需真实剪映确认视觉）。
---

# 画中画（Picture-in-Picture）

在主视频上叠加一个小窗视频/图片：主视频轨完整保留；小窗轨写入原生 `clip.transform`
（位置 `x/y`、等比缩放 `scale_x/scale_y`）、原生蒙版（圆角/圆形/矩形/无）和独立音量
（`volume=0` 静音，或 >0 保留小窗原声）。

## 输入

- 主视频 `--source`、小窗素材 `--overlay`（视频或图片）
- 时间窗 `--start` / `--end`（默认整段）
- 位置 `--x` / `--y`（-1..1，默认右下角 `0.72 / -0.72`）
- 小窗宽度比例 `--overlay-width`（0–1，默认 0.36）
- 蒙版 `--mask rounded|circle|rect|none`（默认 rounded），`--corner-radius`（0–100，默认 20）
- 音量 `--volume`（默认 0 静音）；`--overlay-source-start` 小窗素材入点

## 用法

```powershell
.venv\Scripts\python.exe skills\picture-in-picture\scripts\run.py `
  --source "<主视频>" --overlay "<小窗视频或图片>" `
  --start 1 --end 4 --x 0.72 --y -0.72 --overlay-width 0.36 `
  --mask rounded --corner-radius 20 --volume 0 `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查轨道 `原视频 / 画中画`、`muted`、`validation.ok=true`；确认后再写入
专用测试草稿。

## 状态与限制

- **实验性**：原生位置/缩放/蒙版/音量字段已通过草稿结构测试，需真实剪映确认圆角与叠放效果。
- 小窗按画布比例缩放，素材比例与画布差异较大时需在剪映微调。
- 不自动抠像/去背景；不做画中画关键帧移动。
