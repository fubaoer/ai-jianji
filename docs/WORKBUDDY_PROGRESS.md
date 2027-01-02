# WorkBuddy 组件开发进度

工作分支：`workbuddy/remaining-components`（不直接改 `main`，不自动 push）。
统一交付：`skills/<name>/SKILL.md` + `scripts/run.py`（或公共 API）+ `catalog/components/<name>/manifest.json`
+ `--dry-run` + 单元测试与草稿结构测试 + 总入口路由 + README/文档。

状态说明：**完成** = 结构测试与真实本地草稿结构测试通过；**实验性** = 原生字段已写入并通过结构测试，
但需在真实剪映中人工确认视觉效果；**阻塞** = 外部条件暂不具备。
所有组件均**不依赖付费能力**（不调用付费剪映 MCP、积分、会员或云端 Agent），均**已接入 catalog 与总入口 Skill**。

## 进度表

| # | Skill | 状态 | 修改文件 | 测试 | 已知限制 | 付费能力 | catalog / 路由 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | keyword-captions | 完成 | `compositions/keyword_captions.py`、`skills/keyword-captions/`、`catalog/components/keyword-captions/`、`tests/test_keyword_captions.py` | 26 项通过 | 无 ASR；每句一个关键词；分句按字符占比 | 否 | 是 / 是 |
| 2 | fuying-captions | 完成 | `themes.py`（FUYING）、`skills/fuying-captions/`、`catalog/.../fuying-captions/`、`tests/test_fuying_captions.py` | 4 项通过 | 剪映内置字体无 Arial/微软雅黑，实际落到经典雅黑并记录 | 否 | 是 / 是 |
| 3 | summary-card | 完成 | `compositions/cards.py`、`skills/summary-card/`、`catalog/.../summary-card/`、`tests/test_cards.py` | 5 项通过 | 静态卡片；最多 4 条要点 | 否 | 是 / 是 |
| 4 | opening-hook | 完成 | `compositions/cards.py`、`skills/opening-hook/`、`catalog/.../opening-hook/`、`tests/test_opening_chapter.py` | 3 项通过 | 无逐字动画 | 否 | 是 / 是 |
| 5 | chapter-title | 完成 | `compositions/cards.py`、`skills/chapter-title/`、`catalog/.../chapter-title/`、`tests/test_opening_chapter.py` | 4 项通过 | 章节不能重叠；栏目条为纯色图层 | 否 | 是 / 是 |
| 6 | quote-card | 完成 | `compositions/cards.py`、`skills/quote-card/`、`catalog/.../quote-card/`、`tests/test_cards.py` | 通过 | 静态卡片；不支持多色富文本 | 否 | 是 / 是 |
| 7 | key-point-popup | 实验性 | `compositions/cards.py`、`skills/key-point-popup/`、`catalog/.../key-point-popup/`、`tests/test_cards.py` | 通过（蒙版+关键帧结构） | 文字本身无弹出关键帧；视觉效果需真实剪映确认 | 否 | 是 / 是 |
| 8 | pause-tightening | 完成 | `compositions/pause_tightening.py`、`core.py`、`jianying_local.py`、`skills/pause-tightening/`、`catalog/.../pause-tightening/`、`tests/test_pause_tightening.py` | 12 项通过 | 无 ASR；口癖只按整句识别；重复开头仅完整前缀 | 否 | 是 / 是 |
| 9 | zoom-emphasis | 实验性 | `compositions/zoom_emphasis.py`、`skills/zoom-emphasis/`、`catalog/.../zoom-emphasis/`、`tests/test_camera.py` | 4 项通过 | 只推近（scale>=1）；关键帧视觉需真实剪映确认 | 否 | 是 / 是 |
| 10 | auto-reframe | 完成 | `compositions/auto_reframe.py`、`skills/auto-reframe/`、`catalog/.../auto-reframe/`、`tests/test_camera.py` | 3 项通过 | 不内置人脸检测，焦点需外部提供；静态裁剪 | 否 | 是 / 是 |
| 11 | speed-ramp | 实验性 | `compositions/speed_ramp.py`、`skills/speed-ramp/`、`catalog/.../speed-ramp/`、`tests/test_camera.py` | 3 项通过 | 0.25–4.0 倍；变速画面与音调需真实剪映确认 | 否 | 是 / 是 |
| 12 | picture-in-picture | 实验性 | `compositions/pip.py`、`skills/picture-in-picture/`、`catalog/.../picture-in-picture/`、`tests/test_pip_broll.py` | 3 项通过 | 圆角/圆形蒙版视觉需真实剪映确认；不抠像 | 否 | 是 / 是 |
| 13 | broll-insert | 完成 | `compositions/broll.py`、`skills/broll-insert/`、`catalog/.../broll-insert/`、`tests/test_pip_broll.py` | 3 项通过 | B-roll 时间窗不能重叠 | 否 | 是 / 是 |
| 14 | comparison-card | 完成 | `compositions/cards.py`、`skills/comparison-card/`、`catalog/.../comparison-card/`、`tests/test_cards.py` | 通过 | 每列最多 4 条，整列为多行文字块 | 否 | 是 / 是 |
| 15 | step-card | 完成 | `compositions/cards.py`、`skills/step-card/`、`catalog/.../step-card/`、`tests/test_cards.py` | 通过 | 最多 5 步；每步独立轨道 | 否 | 是 / 是 |
| 16 | progress-indicator | 完成 | `compositions/cards.py`、`skills/progress-indicator/`、`catalog/.../progress-indicator/`、`tests/test_cards.py` | 通过 | 静态或章节分段，无连续增长关键帧 | 否 | 是 / 是 |
| 17 | follow-end-card | 完成 | `skills/follow-end-card/`、`catalog/.../follow-end-card/`、`tests/test_privacy_dialogue_cover.py` | 通过（dry-run + 渲染 mp4） | Pillow+ffmpeg 模板渲染，非剪映原生草稿；带音频时本机 AAC 编码器异常需注意 | 否 | 是 / 是 |
| 18 | bgm-sfx | 完成 | `compositions/audio_mix.py`、`jianying_local.py`（add_audio）、`skills/bgm-sfx/`、`catalog/.../bgm-sfx/`、`tests/test_audio_looks.py` | 3 项通过 | 听感需真实剪映确认；压低依赖转写或显式区间 | 否 | 是 / 是 |
| 19 | transition | 实验性 | `compositions/looks.py`、`skills/transition/`、`catalog/.../transition/`、`tests/test_audio_looks.py` | 2 项通过 | 转场仅段末；视觉需真实剪映确认 | 否 | 是 / 是 |
| 20 | color-preset | 实验性 | `compositions/looks.py`、`skills/color-preset/`、`catalog/.../color-preset/`、`tests/test_audio_looks.py` | 通过 | 仅整段滤镜；观感需真实剪映确认 | 否 | 是 / 是 |
| 21 | mask-shape | 实验性 | `compositions/looks.py`、`skills/mask-shape/`、`catalog/.../mask-shape/`、`tests/test_audio_looks.py` | 通过 | 每片段一个蒙版；视觉需真实剪映确认 | 否 | 是 / 是 |
| 22 | privacy-mask | 实验性（回退） | `compositions/privacy_mask.py`、`skills/privacy-mask/`、`catalog/.../privacy-mask/`、`tests/test_privacy_dialogue_cover.py` | 3 项通过 | mosaic 为 FFmpeg 回退（记录 fallback_reason）；无内置人脸检测；box 可逆仅内部 | 否 | 是 / 是 |
| 23 | dialogue-captions | 完成 | `compositions/dialogue_captions.py`、`skills/dialogue-captions/`、`catalog/.../dialogue-captions/`、`tests/test_privacy_dialogue_cover.py` | 3 项通过 | 最多两位说话人；speaker 需转写提供 | 否 | 是 / 是 |
| 24 | auto-cover | 完成 | `compositions/auto_cover.py`、`skills/auto-cover/`、`catalog/.../auto-cover/`、`tests/test_privacy_dialogue_cover.py` | 2 项通过 | 只抽帧不叠文字；场景检测耗时随视频增长 | 否 | 是 / 是 |

## 底层能力补齐（关键设计变更）

- `MediaClip` 新增 `source_start`、`speed`、`fade_in/out`、`keyframes`、`mask`、`transition`、`filter`；
  `Video` 组件同步透传；`Audio` 组件与 `add_audio` 本地后端补齐独立音频轨（音量、淡入淡出、音量关键帧）。
- `LocalJianyingBackend` 支持源素材入点与多段切分、变速、关键帧、蒙版、转场、滤镜、字体回退链
  （`font_fallbacks` 与 `font_resolved` / `font_fallback_used` 显式记录）、`solid_width/solid_height`
  自定义纯色图层；修复 `Cue/KeywordCue.to_dict` 递归与 Windows `tasklist` 解码问题。
- 新增 `compositions/overlay_kit.py`（纯色图层、文字轨、时间线拼装）与 `cli_support.py`（统一输出参数、
  校验、dry-run 报告与写入流程），各 Skill 脚本只保留参数解析与组件调用。

## 需要在真实剪映中人工确认的项目

1. 所有标注「实验性」的原生字段视觉效果：`zoom-emphasis`（关键帧）、`speed-ramp`（变速与音调）、
   `picture-in-picture`（圆角/圆形蒙版）、`transition`（转场）、`color-preset`（滤镜）、
   `mask-shape`（蒙版）、`key-point-popup`（蒙版+缩放关键帧）。
2. `bgm-sfx` 的音量关键帧自动压低听感与淡入淡出。
3. `fuying-captions` 字体回退到经典雅黑后的观感（剪映内置无 Arial/微软雅黑）。
4. `follow-end-card` 渲染 mp4 的观感（Pillow 模板渲染，非原生草稿）。
5. `privacy-mask` 的 mosaic 像素化范围与 box 遮挡位置。

## 新增浏览器效果预览

- 动画舞台：`catalog/preview.html`、`preview-runtime.js`、`preview-runtime.css`
- 动画规格：`catalog/preview-specs/split-screen.json`、`keyword-captions.json`
- 全量动态场景页：`catalog/showcase/index.html`（24 个 Canvas 场景，可自动播放和拖动时间轴）
- 生成脚本：`scripts/build_previews.mjs`（Playwright 逐帧截图 + FFmpeg 编码）
- 生成产物：每个组件的 MP4、WebM、GIF 和封面图
- 命令：`npm install`、`npm run build:previews`
- 已接入：`split-screen`、`keyword-captions` 的展厅卡片、详情 GIF 与实时 HTML 入口
- 限制：示意动画不是真实剪映成片；实验性组件的真实观感仍需在剪映中确认。
