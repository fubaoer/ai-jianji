---
name: transition
description: 原生转场、切镜与节奏衔接：按切点把原视频切成多段，在每段末尾写入剪映原生转场（叠化/闪白/推近/滑动/模糊或任意内置中文转场名），最后一段不加。状态：实验性（转场结构已测试，需真实剪映确认效果）。
---

# 原生转场（transition）

按 `--cuts` 把原视频切成连续多段（保留原声、无预渲染），在除最后一段外的每段末尾写入剪映原生
`transition`（类型 + 可选时长），最后一段不加转场。

## 输入

- 视频 `--source`
- `--cuts`：切点秒数，逗号分隔（如 `2,5`），必须在 `(0, duration)` 内
- `--type`：预设别名 `dissolve`（叠化）、`flash_white`（闪白）、`push`（推近）、
  `slide`（滑动）、`blur`（模糊），或直接传剪映内置中文转场名
- `--transition-duration`：转场时长（秒，可选，默认用剪映默认值）

## 用法

```powershell
.venv\Scripts\python.exe skills\transition\scripts\run.py `
  --source "<视频>" --cuts 2,5 --type dissolve --transition-duration 0.5 `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查 `segment_count`、`transition_type`、`validation.ok=true`；确认后再写入
专用测试草稿。

## 状态与限制

- **实验性**：原生转场写入 `materials.transitions` 并通过草稿结构测试，需真实剪映确认视觉效果。
- 转场只加在段末（剪映约定）；不支持跨素材多轨转场。
- 切点不能重叠或越界；不修改原素材。
