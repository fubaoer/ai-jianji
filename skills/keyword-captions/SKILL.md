---
name: keyword-captions
description: 用烟波宋三色主题把带时间的口播转写或口播稿整理成关键词字幕草稿：自动分句并按字符占比对齐时间，正文白字黑边放在独立正文轨，关键词按语义分类着色后在另一条强调轨重复展示，最多亮蓝、朱红、暖黄三色，无动画。需要口播转写 JSON 或带时间戳口播稿；缺少时间戳时先要求转写，不凭空编造字幕。
---

# 关键词字幕（烟波宋三色双轨）

把已有口播内容整理成剪映原生双文字轨：`Caption` 正文轨 + `KeywordEmphasis` 强调轨，统一使用
`YANBO_THREE_COLOR` 主题参数，输出同一个 `Timeline` 交给校验器和 `LocalJianyingBackend`。

## 需要的信息

- 视频素材本地绝对路径（`--source`）
- 口播转写 JSON（`--transcript`，含 `segments/start/end/text`）或带时间戳的口播稿
  （`--script`，每行 `[mm:ss-mm:ss] 正文 | 关键词=blue`），二选一
- 可选关键词表（`--keywords`），用于给正文指定关键词和颜色
- 可选单条字幕最大字数（`--max-chars`，默认 18；传 0 关闭自动分句）
- 剪映 `JianyingPro Drafts` 根目录（`--drafts-root`，仅真实写入需要）
- 目标草稿名（`--project-name`）

缺少口播稿或转写时，先明确告诉用户需要提供转写；**不要凭空编造字幕、时间轴或关键词**。
只有纯文本口播稿、没有时间戳时，脚本会直接报错并提示先转写为带时间戳的 JSON。

## 关键词规则与语义分类

- 每句正文对应**一个**强调关键词；关键词必须是该句正文的子串，只重复展示，不新增文案。
- 关键词来源优先级：转写片段自带 `keyword` > 关键词表中最长命中 > 自动提取。
  自动提取和颜色推断会在结果里标记 `keyword_source=auto`，需要精确控制时请显式给出。
- 自动提取对分句打分：含数字/结果/冲突/情绪线索 +4，含实体线索 +3，超长分句降权；
  同分取更长的分句。关键词始终是正文子串。
- 语义分类 `semantic_category` 与强调色对应关系（只允许 `blue` / `red` / `yellow`，
  也接受 蓝/红/黄 等别名）：
  - `number` 数字、数量、金额、年份 → 蓝色 `#4DA3FF`
  - `result` 结果、成果、突破 → 蓝色 `#4DA3FF`
  - `conflict` 冲突、转折、失败、真相 → 朱红 `#FF5A4A`
  - `emotion` 情绪、崩溃、后悔、感动 → 朱红 `#FF5A4A`
  - `entity` 品牌、人名、机构、书名号/引号专名、英文专名 → 暖黄 `#FFD400`
  - `topic` 其余主题词（默认） → 暖黄 `#FFD400`
- 同一关键词命中多个类别时按上面顺序取先命中的类别；整条成片强调色不超过 3 种。
  显式指定 `color` 时保留用户颜色，`semantic_category` 仍记录分类结果供核对。
- 正文轨与强调轨是两条独立原生文字轨：正文白字黑边 size 12、`y=-0.82`；强调词 size 14、
  `y=-0.58`、无动画；字体均为烟波宋。

## 自动分句与时间对齐

- 转写片段超过 `--max-chars`（默认 18 字）时自动分句：先按 `。！？；` 切句，再按
  `，、：` 切分句并贪心合并到不超过上限；单句仍超长时按标点或字数硬切，不丢字。
- 拆分后的时间按各字幕单元字符数占比，在原片段 `start-end` 内顺序分配；首尾严格落在原片段
  范围内，前一条 `end` 等于后一条 `start`，同一轨不重叠。片段过短（不足每条 0.05 秒）时
  不拆分，避免零时长。
- 拆分后 id 形如 `1.1`、`1.2`；父片段的关键词只保留在包含它的那个分句上，其余分句按
  关键词表或自动提取重新确定关键词。传 `--max-chars 0` 可关闭自动分句。
- 转写片段之间重叠或越界时会夹紧到上一条结束时间与视频时长，不产生重叠片段。

## 输入格式

口播转写 JSON（`keyword` / `keywords` 可省略；省略后走 `--keywords` 或自动提取）：

```json
{
  "segments": [
    {
      "start": 0.0,
      "end": 3.1,
      "text": "有一位老师，整整努力了三年。",
      "keyword": "整整努力了三年",
      "color": "blue"
    },
    {
      "start": 3.2,
      "end": 6.0,
      "text": "三年的时间，他才成为一个辅导老师。",
      "keywords": [{ "text": "辅导老师", "color": "yellow" }]
    }
  ]
}
```

带时间戳的口播稿（`--script`，`| 关键词=颜色` 可省略）：

```text
# 时间范围 正文 | 关键词=颜色
[00:00-00:03] 有一位老师，整整努力了三年。 | 整整努力了三年=blue
[00:03-00:06] 三年的时间，他才成为一个辅导老师。 | 辅导老师=yellow
```

关键词表（`--keywords`，JSON 数组或每行 `关键词=颜色`）：

```text
整整努力了三年=blue
辅导老师=yellow
```

## 工作流

1. 先确认素材与口播输入。没有转写或带时间戳口播稿时，停止并说明需要先提供转写。
2. 先运行 `--dry-run`，这一步只写计划，不修改剪映：

```powershell
.venv\Scripts\python.exe skills\keyword-captions\scripts\run.py `
  --source "<视频绝对路径>" `
  --transcript "<口播转写.json>" `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

口播稿 + 关键词表：

```powershell
.venv\Scripts\python.exe skills\keyword-captions\scripts\run.py `
  --source "<视频绝对路径>" `
  --script "<带时间戳口播稿.txt>" `
  --keywords "<关键词表.txt>" `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --report "build\keyword_captions_report.json" `
  --dry-run
```

3. 检查 dry-run 输出与报告：

   - `tracks` 为 `原视频`、`正文`、`强调词` 三条；正文轨与强调轨分离
   - `caption_count == keyword_count`，每条正文都有且仅有一个关键词；自动分句后
     `caption_count` 可能大于转写片段数，检查拆分文本是否连贯
   - 每条正文与关键词时间相同，同一轨内不重叠；`validation.ok` 为 `true` 且无 error
   - `colors_used` 不超过 3 种且都在主题三色内；`semantic_categories` 与关键词颜色对应
   - 自动提取的关键词带 `keyword_source=auto`，需要人工确认或改为显式指定
   - `--report` 文件包含完整 `timeline`、`plan` 与 `validation`

4. 真实写入前确认剪映已完全退出；默认不覆盖已有草稿。只有目标草稿已存在且明确属于专用
   测试草稿时，才加 `--replace-existing`，后端会先备份。
5. 目标专用测试草稿已被新版剪映加密时，先说明并取得确认，才加 `--replace-encrypted-test-draft`。
6. 默认由用户在方便时打开剪映检查；不主动打开、激活或点击剪映窗口，不修改
   `root_meta_info.json`。新建草稿未出现在首页时按正常机制重启刷新。

## 原生优先

正文与强调词全部写入剪映原生文字轨（字体、颜色、描边、位置均为原生字段），不烧录进视频，
不生成预渲染字幕层，不调用付费剪映 MCP 或云端能力。规则见 `docs/NATIVE_FIRST.md`。

## 公开预览

公开截图、视频或 README 图片中的人脸必须逐处打码；未打码原始素材只保留在本机。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

必须通过 `tests/test_keyword_captions.py` 与 `tests/test_catalog.py`。

## 当前限制

- 只支持烟波宋三色主题 `YANBO_THREE_COLOR`，不提供自定义字体/字号/位置；其他主题留待后续。
- 每句正文只支持一个强调关键词；需要多关键词时请拆句或等待后续扩展。
- 不包含语音识别（ASR）：没有转写时先由用户或本机 ASR 生成 `segments/start/end/text` JSON。
- 自动分句按字符占比估算时间，不做逐字强制对齐；单句超长硬切可能切断词语。
- 关键词识别与语义分类基于确定性规则和词典，不保证语义最优；重要成片建议人工核对或显式指定。
- 本 Skill 只写入视频轨与原生文字轨；独立音频轨由 `bgm-sfx` 等音频 Skill 负责。
