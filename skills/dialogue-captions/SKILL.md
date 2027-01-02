---
name: dialogue-captions
description: 双人对话时按说话人分别显示字幕：转写片段带 speaker 字段，生成两条独立剪映原生文字轨，按左右分区或上下分区摆放，第一位白色、第二位暖黄色。最多两位说话人。
---

# 双人对话字幕（dialogue-captions）

读取带 `speaker` 的口播转写 JSON，按说话人分成两条独立原生文字轨：
- `left-right`：说话人 A 在左下（`x=-0.48, y=-0.82`，行宽 ≤ 0.42），说话人 B 在右下
  （`x=0.48, y=-0.82`），适合左右分屏或左右站位。
- `top-bottom`：说话人 A 在上半区底部（`y=0.16`），说话人 B 在下半区底部（`y=-0.82`），
  适合上下分屏或上下站位。
- 颜色：第一位白色白字黑边，第二位暖黄 `#FFD400`；字号/描边/字体取烟波宋主题参数。

## 输入

- 视频 `--source`、转写 `--transcript`（`segments/start/end/text/speaker`）
- `--layout left-right|top-bottom`（默认 `left-right`）
- 缺少 `speaker` 时默认归入说话人 `A`；超过两位说话人直接报错

## 用法

```powershell
.venv\Scripts\python.exe skills\dialogue-captions\scripts\run.py `
  --source "<视频>" --transcript "<对话转写.json>" `
  --layout left-right `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查 `speakers`、`caption_count`、轨道 `原视频 / 说话人A字幕 / 说话人B字幕` 与
`validation.ok=true`；确认后再写入专用测试草稿。

## 限制

- 最多两位说话人；不支持三人及以上或动态说话人识别（speaker 需转写提供）。
- 两条文字轨可能在同一时刻各有一条字幕（对话重叠时），剪映可正常显示；不做自动避让。
