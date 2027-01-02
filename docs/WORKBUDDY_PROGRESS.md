# WorkBuddy 组件开发进度

工作分支：`workbuddy/remaining-components`（不直接改 `main`，不自动 push）。
统一交付：`skills/<name>/SKILL.md` + `scripts/run.py`（或公共 API）+ `catalog/components/<name>/manifest.json`
+ `--dry-run` + 单元测试与草稿结构测试 + 总入口路由 + README/文档。
所有组件均不使用付费剪映 MCP、积分、会员或云端付费 Agent；默认只做后台文件操作与临时目录草稿结构测试。

状态说明：**完成** = 结构测试与真实本地草稿结构测试通过；**实验性** = 原生字段已写入并通过结构测试，
但需在真实剪映中人工确认视觉效果；**阻塞** = 外部条件暂不具备。

## 进度表

| # | Skill | 状态 | 依赖付费能力 | catalog | 总入口路由 |
| --- | --- | --- | --- | --- | --- |
| 1 | keyword-captions | 完成 | 否 | 是 | 是 |
| 2 | fuying-captions | 完成 | 否 | 是 | 是 |
| 3 | summary-card | 完成 | 否 | 是 | 是 |
| 4 | opening-hook | 完成 | 否 | 是 | 是 |
| 5 | chapter-title | 完成 | 否 | 是 | 是 |
| 6 | quote-card | 完成 | 否 | 是 | 是 |
| 7 | key-point-popup | 实验性 | 否 | 是 | 是 |
| 8 | pause-tightening | 完成 | 否 | 是 | 是 |
| 9 | zoom-emphasis | 待更新 | 否 | 待更新 | 待更新 |
| 10 | auto-reframe | 待更新 | 否 | 待更新 | 待更新 |
| 11 | speed-ramp | 待更新 | 否 | 待更新 | 待更新 |
| 12 | picture-in-picture | 待更新 | 否 | 待更新 | 待更新 |
| 13 | broll-insert | 待更新 | 否 | 待更新 | 待更新 |
| 14 | comparison-card | 完成 | 否 | 是 | 是 |
| 15 | step-card | 完成 | 否 | 是 | 是 |
| 16 | progress-indicator | 完成 | 否 | 是 | 是 |
| 17 | follow-end-card | 待更新 | 否 | 待更新 | 待更新 |
| 18 | bgm-sfx | 待更新 | 否 | 待更新 | 待更新 |
| 19 | transition | 待更新 | 否 | 待更新 | 待更新 |
| 20 | color-preset | 待更新 | 否 | 待更新 | 待更新 |
| 21 | mask-shape | 待更新 | 否 | 待更新 | 待更新 |
| 22 | privacy-mask | 待更新 | 否 | 待更新 | 待更新 |
| 23 | dialogue-captions | 待更新 | 否 | 待更新 | 待更新 |
| 24 | auto-cover | 待更新 | 否 | 待更新 | 待更新 |

## 分组明细

### 第一组：字幕和文字

#### keyword-captions
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/keyword_captions.py`、`skills/keyword-captions/`、`catalog/components/keyword-captions/`、`tests/test_keyword_captions.py`
- 测试：`tests/test_keyword_captions.py`（26 项）
- 已知限制：无 ASR；每句一个关键词；自动分句按字符占比估算；语义分类为确定性规则。

#### fuying-captions
- 状态：完成
- 修改文件：`src/ai_jianji/themes.py`（`FUYING` + 回退链）、`skills/fuying-captions/`、`catalog/components/fuying-captions/`、`tests/test_fuying_captions.py`
- 测试：`tests/test_fuying_captions.py`（4 项，含真实草稿字体回退记录）
- 已知限制：剪映内置字体没有 Arial/微软雅黑，实际落到回退链末尾的经典雅黑并记录；无 ASR。

#### summary-card
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/summary-card/`、`catalog/components/summary-card/`、`tests/test_cards.py`
- 测试：`tests/test_cards.py::SummaryCardTests`（5 项）
- 已知限制：静态卡片；最多 4 条要点；纯色底板是图片素材图层。

#### opening-hook
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/opening-hook/`、`catalog/components/opening-hook/`、`tests/test_opening_chapter.py`
- 测试：`tests/test_opening_chapter.py::OpeningHookTests`（3 项）
- 已知限制：无逐字动画；只做静态文字叠加与遮罩。

#### chapter-title
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/chapter-title/`、`catalog/components/chapter-title/`、`tests/test_opening_chapter.py`
- 测试：`tests/test_opening_chapter.py::ChapterTitleTests`（4 项）
- 已知限制：章节不能重叠；栏目条为纯色图片图层。

#### quote-card
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/quote-card/`、`catalog/components/quote-card/`、`tests/test_cards.py`
- 测试：`tests/test_cards.py::QuoteAndPopupTests`、`CardDraftStructureTests`
- 已知限制：静态卡片，不支持多色富文本。

#### key-point-popup
- 状态：实验性
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/key-point-popup/`、`catalog/components/key-point-popup/`、`tests/test_cards.py`
- 测试：`tests/test_cards.py::QuoteAndPopupTests`、`CardDraftStructureTests`（原生蒙版 + 关键帧结构）
- 已知限制：文字本身暂无弹出关键帧；蒙版/关键帧视觉效果需真实剪映确认。

### 第二组：口播节奏和画面强调

#### pause-tightening
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/pause_tightening.py`、`src/ai_jianji/core.py`（`MediaClip.source_start`）、`src/ai_jianji/jianying_local.py`、`skills/pause-tightening/`、`catalog/components/pause-tightening/`、`tests/test_pause_tightening.py`
- 测试：`tests/test_pause_tightening.py`（12 项，含真实多段草稿结构测试）
- 已知限制：无 ASR；口癖只按整句识别；重复开头只按完整前缀规则。

### 第三组：多画面和补充素材

#### comparison-card
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/comparison-card/`、`catalog/components/comparison-card/`、`tests/test_cards.py`
- 测试：`tests/test_cards.py::ComparisonStepProgressTests`
- 已知限制：左右各最多 4 条，整列要点为单个多行文字块。

#### step-card
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/step-card/`、`catalog/components/step-card/`、`tests/test_cards.py`
- 测试：`tests/test_cards.py::ComparisonStepProgressTests`
- 已知限制：最多 5 步；每步底板与文字各占独立轨道。

#### progress-indicator
- 状态：完成
- 修改文件：`src/ai_jianji/compositions/cards.py`、`skills/progress-indicator/`、`catalog/components/progress-indicator/`、`tests/test_cards.py`
- 测试：`tests/test_cards.py::ComparisonStepProgressTests`
- 已知限制：静态进度或按章节分段填充，无连续增长关键帧。

### 第四组：声音和包装

（其余条目在后续开发后更新）
