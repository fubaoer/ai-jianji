---
name: quote-card
description: 在指定时间窗口展示金句/引用卡片：背景板（纯黑或图片）+ 强调线 + 原生金句文字轨 + 出处文字轨，文字不烘焙进背景图。适合口播金句、名言、结论强调。
---

# 金句 / 引用卡片

在指定时间段叠加一张金句卡片：背景板 + 左侧强调线 + 原生金句文字轨（带引号）+ 可选出处轨。
文字始终是独立原生文字轨，背景板可以是纯色或用户提供的图片。

## 输入

- 视频路径（`--source`）
- `--quote`：金句正文（必填）
- `--attribution`：出处/作者（可选）
- `--start` / `--end`：展示时间窗（`--end` 省略时到视频结尾）
- `--position-y`：卡片垂直位置，默认 0.0（居中）
- `--background-color`（默认 `#000000`）或 `--background-image <图片>`
- `--accent-color`：强调线颜色，默认 `#FFD400`

## 用法

```powershell
.venv\Scripts\python.exe skills\quote-card\scripts\run.py `
  --source "<视频绝对路径>" `
  --quote "坚持就是胜利" `
  --attribution "某位老师" `
  --start 2 --end 6 `
  --project-name "<目标草稿名>" `
  --report "build\quote_card_plan.json" `
  --dry-run
```

先 `--dry-run` 检查：轨道 `原视频 / 金句底板 / 金句强调线 / 金句 / 金句出处`；底板与文字时间窗
一致；`validation.ok=true`；确认后再写入专用测试草稿。

## 限制

- 静态卡片，不逐句切换；不支持富文本多色混排。
- 底板为纯色图片图层或用户图片，位置和缩放可在剪映继续调整。
