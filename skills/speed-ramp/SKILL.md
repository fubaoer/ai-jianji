---
name: speed-ramp
description: 局部加速、慢放和关键动作强调：把原视频按时间窗切成多段，每段写入剪映原生 speed 与对应源素材范围，普通段保持 1.0 倍，不预渲染成视频。状态：实验性（原生 speed 结构已测试，需真实剪映确认变速与音调效果）。
---

# 原生变速节奏（Speed Ramp）

按时间窗把原视频切成多段，每段用剪映原生 `speed` 变速（0.25–4.0 倍）：加速段目标时长 =
源时长 / speed，慢放段目标时长 = 源时长 / speed，普通段保持 1.0 倍；每段保留源素材范围与
原声（`volume=1.0`），不预渲染代理。

## 输入

- 视频路径（`--source`）
- `--ramp "start-end:speed"`（可重复，不能重叠，必须在视频时长内）
- `--duration` 省略时自动探测

## 用法

```powershell
.venv\Scripts\python.exe skills\speed-ramp\scripts\run.py `
  --source "<视频绝对路径>" `
  --ramp "2-4:2.0" `
  --ramp "6-7:0.5" `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查 `segments`（源范围、speed、目标起点与时长）、`output_duration_seconds`
与 `validation.ok=true`，确认后再写入专用测试草稿。

## 状态与限制

- **实验性**：原生 `speed`、源/目标时间范围已通过草稿结构测试，需真实剪映确认变速后的画面与音调。
- speed 范围 0.25–4.0；时间窗不能重叠；不改变原素材文件。
- 变速后音频是否变调由剪映处理（当前未显式设置 change_pitch）。
