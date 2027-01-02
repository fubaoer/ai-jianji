---
name: broll-insert
description: 在指定时间插入补充画面（B-roll）：主口播轨保持完整时长、原声与节奏不变，补充画面在独立上层轨道按时间窗出现，默认静音，可单独设置音量。
---

# 补充画面插入（B-roll）

主口播视频轨完全保留（`start=0`、完整时长、`volume=1.0`、无裁剪、无变速），在独立上层轨道
`补充画面` 上按时间窗放置 B-roll 视频或图片；补充画面默认静音（`volume=0`），也可单独设置
音量。B-roll 视觉覆盖主画面时，主口播原声继续播放，节奏不变。

## 输入

- 主视频 `--source`
- 补充画面：`--broll "start-end|路径[|音量]"`（可重复）或 `--brolls <json>`
  （`[{"src","start","end","volume","source_start"}]`）
- 时间窗不能重叠、不能超出主视频时长

## 用法

```powershell
.venv\Scripts\python.exe skills\broll-insert\scripts\run.py `
  --source "<主视频>" `
  --broll "2-4|<broll 视频或图片>" `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查轨道 `原视频 / 补充画面`、`main_track_preserved=true`、
`validation.ok=true`；确认后再写入专用测试草稿。

## 限制

- 补充画面时间窗不能重叠（需要叠加多个 B-roll 请拆时间窗或后续扩展多轨）。
- 主轨保持原样，不会为了插入 B-roll 而切分或移动主口播。
- 不自动给 B-roll 加转场（用 `transition` 另行处理）。
