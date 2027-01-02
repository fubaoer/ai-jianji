---
name: fuying-captions
description: 扶鹰字幕主题：Arial 优先、缺失回退微软雅黑的烟波宋式双轨关键词字幕，正文白字黑边在底部，强调词在独立轨道重复展示并用亮蓝、朱红、暖黄三色。需要口播转写 JSON 或带时间戳口播稿；缺少转写时先要求转写，不编造字幕。
---

# 扶鹰字幕主题

与 `keyword-captions` 共用同一套口播解析、自动分句、关键词语义分类与双轨组合，只把主题换成
`FUYING`：字体 `Arial`，缺失时按 `微软雅黑 → 经典雅黑` 回退，回退结果显式记录在样式、
剪映操作计划和后端操作记录里，不假装 Arial 已生效。

## 样式规则

- 正文：`Arial`（回退链同上），白字黑边，size 12，底部 `y=-0.82`，独立正文轨。
- 强调词：同字体，size 14，`y=-0.58`，无动画，独立强调轨重复展示正文中的关键词。
- 强调色只用亮蓝 `#4DA3FF`、朱红 `#FF5A4A`、暖黄 `#FFD400`，整片不超过三种。
- 每句正文一个关键词，必须是正文子串；自动提取与语义分类同 `keyword-captions`。

## 用法

```powershell
.venv\Scripts\python.exe skills\fuying-captions\scripts\run.py `
  --source "<视频绝对路径>" `
  --transcript "<口播转写.json>" `
  --project-name "<目标草稿名>" `
  --report "build\fuying_plan.json" `
  --dry-run
```

支持 `--transcript` / `--script`（`[mm:ss-mm:ss] 正文 | 关键词=blue`）、`--keywords`、
`--max-chars`（默认 18，0 关闭自动分句）、`--no-auto-keywords`、`--duration`，以及统一输出参数。
缺少口播稿或转写时脚本直接报错，不编造字幕。

先 `--dry-run` 检查：`tracks` 为 `原视频 / 正文 / 强调词`，`caption_count == keyword_count`，
`colors_used` 不超过三种，`validation.ok` 为 true，报告中的 `font`/`font_fallbacks` 与后端
操作记录的 `font_resolved`、`font_fallback_used` 一致。用户确认后再去掉 `--dry-run` 写入
专用测试草稿，规则同 `docs/TEST_DRAFT_POLICY.md`。

## 限制

- 剪映内置字体枚举中没有 Arial 和微软雅黑，实际会落到回退链最后的 `经典雅黑` 并记录；
  需要真正 Arial 字体文件时在剪映里手动指定。
- 不包含 ASR；不含自定义字号/位置；每句仅一个关键词。
