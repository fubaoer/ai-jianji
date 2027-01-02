---
name: key-point-popup
description: 在关键词、数字或结论出现时弹出重点提示：圆角底板使用剪映原生矩形蒙版，文字为原生文字轨，可选原生缩放关键帧做弹出效果。状态：实验性（原生蒙版与关键帧已写入草稿结构，需真实剪映确认视觉效果）。
---

# 重点弹窗

在指定时间窗内，用一块圆角底板 + 原生文字轨突出关键词、数字或结论；开启 `pop` 时给底板
写入剪映原生 `uniform_scale` 关键帧（0.85 → 1.0，约 0.18 秒）做弹出效果，不预渲染动画视频。

## 输入

- 视频路径（`--source`）
- `--keyword`：关键词/数字/结论文案（必填）
- `--start` / `--end`：展示时间窗（必填）
- `--label`：上方小标签（可选，暖黄色）
- `--color`：`blue` / `red` / `yellow`（默认 yellow，取主题三色）
- `--x` / `--y`：底板中心位置，默认 `0.0 / 0.35`
- `--no-pop`：关闭缩放关键帧

## 用法

```powershell
.venv\Scripts\python.exe skills\key-point-popup\scripts\run.py `
  --source "<视频绝对路径>" `
  --keyword "三年" --label "数字" `
  --start 1 --end 3 `
  --project-name "<目标草稿名>" `
  --report "build\keypoint_plan.json" `
  --dry-run
```

先 `--dry-run` 检查：轨道 `原视频 / 强调底板 / 强调文字 / 强调标签`；`强调底板` 片段带
`mask`（矩形、圆角 50）与 2 个 `uniform_scale` 关键帧；`validation.ok=true`；确认后再写入
专用测试草稿。

## 状态与限制

- **实验性**：原生蒙版（`materials.masks`）与关键帧（`common_keyframes`）已通过草稿结构测试，
  但尚未在真实剪映窗口里人工确认视觉表现。
- 文字本身没有弹出关键帧（后端文字轨暂未接关键帧），只有底板做缩放。
- 一次只弹出一个重点；多个重点请多次调用或拆时间窗。
