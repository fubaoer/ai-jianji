---
name: summary-card
description: 从口播稿或转写提炼静态标题、摘要和 2–4 条要点，生成黑色或图片背景板 + 原生文字轨的摘要卡片；文字始终是剪映原生文字轨，不烘焙进图片。缺少标题/要点且没有转写时报错，不编造内容。
---

# 静态摘要卡片

用剪映原生文字轨做一张静态摘要卡：背景板（默认纯黑，可换图片）+ 标题轨 + 摘要轨 + 每条要点
一条独立原生文字轨。文字不烧录进背景图，用户可在剪映里逐条编辑。

## 输入

- 视频路径（`--source`）
- 显式文案：`--title`、`--summary`、`--point`（可重复 2–4 次）
- 或口播转写 JSON（`--transcript`）：未给标题/要点时用 `summary_from_transcript`
  确定性提炼——标题取首句首个分句，摘要取首句，要点取其余句子中最长的 2–4 句（不改写、不新增文案）
- 时间窗口 `--start` / `--end`（默认整段视频）
- 背景 `--background-color`（默认 `#000000`）或 `--background-image <图片>`

## 用法

```powershell
.venv\Scripts\python.exe skills\summary-card\scripts\run.py `
  --source "<视频绝对路径>" `
  --title "三句话讲清楚" `
  --summary "这段口播的核心结论" `
  --point "先收紧停顿" --point "关键词单独强调" --point "结尾加关注片尾" `
  --project-name "<目标草稿名>" `
  --report "build\summary_card_plan.json" `
  --dry-run
```

也支持只给 `--transcript` 自动提炼。先 `--dry-run` 检查轨道：`原视频 / 卡片背景板 / 标题 /
摘要 / 要点1…`，背景板为 `solid:#000000` 或图片素材，所有文字轨为 `kind=text`，`validation.ok`
为 true；用户确认后再去掉 `--dry-run` 写入专用测试草稿。

## 限制

- 最多 4 条要点、至少 1 条；转写提炼是确定性规则，不保证文案最佳，重要成片请人工确认或显式传入。
- 静态卡片，不逐句切换；需要逐句字幕请用 `keyword-captions` / `split-screen`。
- 纯色底板以后端生成的 Resources 图片素材写入，是原生可调整图层，不是矢量形状。
