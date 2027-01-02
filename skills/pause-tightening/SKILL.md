---
name: pause-tightening
description: 检测口播中的停顿、换气、整句口癖和重复开头，默认每处保留约 0.2 秒自然停顿，输出切点清单和 source range plan，用剪映原生多段视频轨与源素材入点收紧节奏；不预渲染代理、不吞字。支持口播转写 JSON，缺省时用本地 ffmpeg 静音检测。
---

# 口播停顿收紧

把一条口播视频里的多余停顿、换气、整句口癖和重复开头剪掉，默认每处保留约 0.2 秒自然停顿。
所有剪切都写成剪映原生多段视频轨（每段一个源素材入点 `source_start`），不生成预裁代理视频，
用户打开剪映后仍可继续拖动、调整每段。

## 需要的信息

- 视频素材本地绝对路径（`--source`）
- 可选口播转写 JSON（`--transcript`，含 `segments/start/end/text`）；省略时用本地 ffmpeg
  静音检测，只能检测停顿/换气，无法检测口癖和重复开头
- 每处保留的自然停顿秒数（`--keep-pause`，默认 `0.2`）
- 换气与停顿的标记阈值（`--breath-max`，默认 `1.0` 秒；不超过记 `breath`，超过记 `pause`）
- 剪映 `JianyingPro Drafts` 根目录（`--drafts-root`，仅真实写入需要）
- 目标草稿名（`--project-name`）

没有转写也没有音频可检测时，先明确告诉用户需要提供转写或可用的本地音频；不凭空猜测切点。

## 检测规则

- **停顿 / 换气**：相邻口播片段之间的空隙大于 `keep-pause` 时才切，切掉中间多余部分，
  在片段两侧合计保留 `keep-pause`（内部停顿各保留一半；开头保留紧邻人声的 `keep-pause`，
  结尾保留紧接人声的 `keep-pause`）。空隙不超过 `breath-max` 记 `breath`，超过记 `pause`。
- **口癖**：只删除“整句仅由口癖词和标点组成”的片段（如“嗯，那个，就是。”），记为 `filler`；
  句中夹杂口癖词但含实际内容的句子不切、不改字，避免吞字。
- **重复开头**：后一句以完整的前一句为前缀（含完全相同）时，删除前一句，记为 `repeat_start`；
  只删除被重说的那一句，保留完整说出的后一句。
- 删除片段后，相邻保留范围会合并；所有保留片段按源时间顺序输出为 `keep_ranges`，
  并计算收紧后时间线起点 `timeline_start`。
- 无转写时：用本地 `ffmpeg silencedetect`（`--noise` 默认 `-35dB`，`--silence-min` 默认 `0.3` 秒）
  检测静音区间，再按同一 `keep-pause` 规则生成切点；ffmpeg 只做分析，不生成预览或代理文件。
- 转写模式默认把保留下来的句子重映射到收紧后的时间线，写入一条原生 `口播字幕` 轨
  （烟波宋白字黑边、`y=-0.82`）；加 `--no-captions` 可关闭。字幕文字不改写、不吞字。

## 输出

- **切点清单 `cuts`**：每项含 `start`、`end`、`duration`、`reason`（`pause` / `breath` /
  `filler` / `repeat_start`）、`detail`、被删文字 `text`。
- **source range plan `keep_ranges`**：每项含源时间 `start`/`end`、`duration` 与收紧后
  `timeline_start`/`timeline_end`。
- 转写模式另含重映射后的 `cues`。完整 `plan`、`timeline`、剪映操作计划 `jianying_plan`、
  `validation` 都写入 `--report`，该报告可直接作为 `--plan` 输入复用。

## 工作流

1. 先确认素材和口播输入；有转写优先用转写模式（能检测口癖和重复开头）。
2. 先运行 `--dry-run`，只写计划和报告，不修改剪映：

```powershell
.venv\Scripts\python.exe skills\pause-tightening\scripts\run.py `
  --source "<视频绝对路径>" `
  --transcript "<口播转写.json>" `
  --project-name "<目标草稿名>" `
  --report "build\pause_plan.json" `
  --dry-run
```

没有转写时用静音检测模式：

```powershell
.venv\Scripts\python.exe skills\pause-tightening\scripts\run.py `
  --source "<视频绝对路径>" `
  --project-name "<目标草稿名>" `
  --report "build\pause_plan.json" `
  --dry-run
```

3. 检查 dry-run 输出与报告：

   - `cuts` 的原因是否符合预期，`pause`/`breath` 每处只保留约 `keep-pause` 秒
   - `filler` 与 `repeat_start` 只删整句口癖和重复开头，保留句子文字完整
   - `keep_ranges` 首尾相接、不重叠、不越界；`tightened_duration_seconds` 与
     `removed_seconds` 合理
   - 转写模式 `tracks` 为 `原视频`、`口播字幕`；`caption_count` 等于保留句子数
   - `validation.ok` 为 `true` 且无 error
4. 把切点清单和收紧后时长汇报给用户；**用户确认后**再用同一份报告写入草稿，不重新检测：

```powershell
.venv\Scripts\python.exe skills\pause-tightening\scripts\run.py `
  --source "<视频绝对路径>" `
  --plan "build\pause_plan.json" `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --report "build\pause_write_report.json"
```

5. 真实写入前确认剪映已完全退出；默认不覆盖已有草稿。只有目标草稿已存在且明确属于专用
   测试草稿时，才加 `--replace-existing`，后端会先备份。
6. 目标专用测试草稿已被新版剪映加密时，先说明并取得确认，才加 `--replace-encrypted-test-draft`。
7. 默认由用户在方便时打开剪映检查；不主动打开、激活或点击剪映窗口，不修改
   `root_meta_info.json`。新建草稿未出现在首页时按正常机制重启刷新。

## 原生优先

- 每段保留范围写入剪映原生 `source_timerange`（源素材入点 + 时长）与 `target_timerange`，
  同一条原视频被多段复用，不生成预裁代理，不把结果烧录成成片。
- ffmpeg 仅在无转写时用于静音分析；不调用付费剪映 MCP、积分或云端能力。
- 规则见 `docs/NATIVE_FIRST.md`；测试草稿规则见 `docs/TEST_DRAFT_POLICY.md`。

## 公开预览

公开截图、视频或 README 图片中的人脸必须逐处打码；未打码原始素材只保留在本机。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

必须通过 `tests/test_pause_tightening.py`、`tests/test_jianying_local.py` 与 `tests/test_catalog.py`。

## 当前限制

- 不包含语音识别（ASR）：没有转写时只能检测静音，无法检测口癖和重复开头。
- 口癖只按整句识别，不切句内夹杂的口癖词，也不做逐字时间对齐。
- 重复开头只按“前一句是后一句的完整前缀”规则判断；相似但非前缀的重复不会自动切。
- 静音检测依赖本机 ffmpeg 与阈值参数，不同录音环境可能需要调整 `--noise` / `--silence-min`。
- 默认画布 1080×1920 / 30fps，可用 `--width` / `--height` / `--fps` 覆盖。
- 本 Skill 不新增独立音频轨；视频原声随原生视频轨保留，独立音频由 `bgm-sfx` 处理。
