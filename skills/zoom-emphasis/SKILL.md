---
name: zoom-emphasis
description: 在关键词、数字、结论时间窗做剪映原生推近/缩放与位置强调：把原视频切成多段，强调段写入 uniform_scale（及可选 position_x/position_y）关键帧，其余段保持原样，不预渲染成视频。状态：实验性（关键帧结构已测试，需真实剪映确认视觉效果）。
---

# 原生缩放强调

把原视频按时间窗切成多段：普通段无任何变换；强调段写入剪映原生关键帧——`uniform_scale`
从 1.0 推到 `scale` 再回落（默认 1.12，进出各 0.18 秒），可选 `position_x` / `position_y`
平移。原声保留（每段 `volume=1.0`），不预渲染、不烧录。

## 输入

- 视频路径（`--source`）
- 时间窗：`--focus "start-end[:scale[:x[:y]]]"`（可重复，不能重叠）
  或 `--transcript <口播转写.json>`：自动挑数字/结果类句子（`number`/`result`），
  `--all-keywords` 包含所有句子
- `--scale`（默认 1.12，必须 ≥ 1.0）、`--ramp` / `--release`（默认 0.18 秒）

## 用法

```powershell
.venv\Scripts\python.exe skills\zoom-emphasis\scripts\run.py `
  --source "<视频绝对路径>" `
  --focus "2-4:1.15:0.08" `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查：`原视频` 轨被切成普通段 + 强调段，强调段 `keyframes` 含 4 个
`uniform_scale` 关键帧（1.0 → scale → scale → 1.0）与可选位置关键帧，`validation.ok=true`；
确认后再写入专用测试草稿。

## 状态与限制

- **实验性**：关键帧已写入草稿 `common_keyframes` 并通过结构测试，但未在真实剪映窗口人工确认。
- 只做推近强调（`scale >= 1.0`）；时间窗不能重叠；`--focus` 与 `--transcript` 二选一。
- 转写自动挑句依赖 `keyword-captions` 的确定性关键词分类。
