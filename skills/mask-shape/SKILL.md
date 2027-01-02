---
name: mask-shape
description: 矩形、圆形、线性、镜面、爱心、星形等剪映原生蒙版与局部显示，写入原生 mask 字段（中心、大小、旋转、羽化、反转、矩形宽度与圆角）。状态：实验性（蒙版结构已测试，需真实剪映确认视觉）。
---

# 原生形状蒙版（mask-shape）

给视频片段写入一个剪映原生蒙版：支持 `矩形 / 圆形 / 线性 / 镜面 / 爱心 / 星形`，可设置中心
位置、主尺寸、旋转、羽化（0–100）、反转，以及仅矩形可用的宽度 `rect_width` 与圆角
`round_corner`（0–100）。

## 用法

```powershell
.venv\Scripts\python.exe skills\mask-shape\scripts\run.py `
  --source "<视频>" --mask-type 圆形 --size 0.6 --feather 10 `
  --project-name "<目标草稿名>" --dry-run
```

圆形/矩形局部显示示例：

```powershell
.venv\Scripts\python.exe skills\mask-shape\scripts\run.py `
  --source "<视频>" --mask-type 矩形 --size 0.5 --rect-width 0.8 --round-corner 20 `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查 `mask_type`、`mask` 参数与 `validation.ok=true`；确认后再写入专用测试草稿。

## 状态与限制

- **实验性**：原生蒙版写入 `materials.masks` 并通过草稿结构测试，需真实剪映确认蒙版范围与羽化。
- 每个片段只支持一个蒙版；`rect_width` / `round_corner` 仅矩形蒙版可用。
- 蒙版中心坐标单位沿用剪映草稿字段（默认 0 表示素材中心）。
