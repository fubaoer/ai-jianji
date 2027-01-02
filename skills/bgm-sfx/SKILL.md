---
name: bgm-sfx
description: 独立音频轨：BGM、音效、淡入淡出与按口播区间自动压低背景音乐。使用剪映原生音频轨、音量与音量关键帧，不调用付费能力。状态：已实现（结构测试通过，需真实剪映确认听感）。
---

# BGM 与音效（bgm-sfx）

在独立原生音频轨上添加背景音乐与音效：BGM 支持音量、淡入淡出、源入点与按口播区间自动压低
（写入原生音量关键帧 `KFTypeVolume`，口播时降到 `bgm_volume * duck_level`，间隙恢复）；
每个音效独立一条音频轨，支持开始时间、音量、淡入淡出与源入点。主视频原声保持不变。

## 输入

- 主视频 `--source`、可选 `--bgm <音频>`、`--sfx "start|路径[|音量]"`（可重复）
- BGM：`--bgm-volume`（默认 0.25）、`--bgm-fade-in`（1.0）、`--bgm-fade-out`（1.5）、
  `--bgm-duration`、`--bgm-source-start`
- 自动压低：`--duck` + `--transcript <口播转写.json>`（取各句区间）和/或
  `--duck-range start-end`；`--duck-level`（默认 0.35）

## 用法

```powershell
.venv\Scripts\python.exe skills\bgm-sfx\scripts\run.py `
  --source "<主视频>" --bgm "<bgm.wav>" --bgm-volume 0.25 `
  --duck --transcript "<口播转写.json>" --duck-level 0.35 `
  --sfx "0.5|<音效.wav>|0.8" `
  --project-name "<目标草稿名>" --report "build\bgm_plan.json" --dry-run
```

先 `--dry-run` 检查轨道 `原视频 / 背景音乐 / 音效1…`、`ducking`、`bgm_keyframe_count`、
`validation.ok=true`；确认后再写入专用测试草稿。

## 限制

- 淡入淡出时长会被夹紧到 BGM 时长的一半以内；BGM 与音效源素材需本地存在。
- 自动压低依赖转写或显式区间；无转写时请给 `--duck-range`。
- 音频编码与听感（压低声是否自然）需真实剪映人工确认。
