# AI剪辑

**给 AI 用的剪辑库。**

`AI剪辑` 是一个面向 AI Agent 的声明式剪辑组件库。AI 不需要每次手写完整剪映草稿 JSON，而是组合
`Video`、`Caption`、`KeywordEmphasis`、`Title` 等基础组件，生成统一的时间线计划，再交给适配器输出：

- FFmpeg 本地预览
- 剪映草稿操作计划
- 未来的输出版本或其它 NLE 适配器

## 在线预览

[打开 AI剪辑组件展厅](https://fubaoer.github.io/ai-jianji/)

[打开 24 个组件动态场景页](https://fubaoer.github.io/ai-jianji/showcase/index.html)

![AI剪辑组件展厅](docs/assets/catalog-preview.png)

| 关注引导片尾 | 二分屏（上下/左右、双媒体） | 烟波宋三色双轨字幕 |
| --- | --- | --- |
| ![关注引导片尾](catalog/assets/follow-end-card/contact_sheet.png) | ![二分屏动态预览](catalog/assets/split-screen/preview.gif) | ![关键词字幕动态预览](catalog/assets/keyword-captions/preview.gif) |

组件动态预览由 `catalog/preview.html` 和 `catalog/preview-specs/*.json` 中的 HTML/CSS/JS 动画生成，
再通过 Playwright 逐帧截图和 FFmpeg 编码为 MP4、WebM、GIF 与封面图。重新生成：

```powershell
npm install
npm run build:previews
```

## 给 AI 的组件 Skill

仓库采用“总入口 Skill + 操作 Skill + 共享执行层”的结构：

- `skills/ai-jianji/SKILL.md`：识别需求并路由到具体操作 Skill。
- `skills/split-screen/SKILL.md`：通用二分屏 Skill，支持上下/左右与视频、图片、文字组合。
- `skills/keyword-captions/SKILL.md`：关键词字幕 Skill，把口播转写或带时间戳口播稿整理成正文轨 + 强调轨，使用烟波宋三色主题。
- `skills/pause-tightening/SKILL.md`：口播停顿收紧 Skill，输出切点清单和 source range plan，用原生多段视频轨收紧节奏。
- `skills/fuying-captions/SKILL.md`：扶鹰字幕主题（Arial 回退微软雅黑，三色双轨关键词字幕）。
- `skills/summary-card/SKILL.md`：静态摘要卡片（黑板/图片底板 + 原生标题、摘要、要点轨）。
- `skills/opening-hook/SKILL.md`：开头钩子包装（不改原视频节奏与原声）。
- `skills/chapter-title/SKILL.md`：章节标题与栏目条。
- `skills/quote-card/SKILL.md`：金句/引用卡片。
- `skills/key-point-popup/SKILL.md`：重点弹窗（原生蒙版 + 缩放关键帧，实验性）。
- `skills/comparison-card/SKILL.md`：A/B 对比卡片。
- `skills/step-card/SKILL.md`：编号步骤/清单卡片。
- `skills/progress-indicator/SKILL.md`：进度条/章节进度。
- `skills/zoom-emphasis/SKILL.md`：原生缩放/位置关键帧强调（实验性）。
- `skills/auto-reframe/SKILL.md`：原生裁剪聚焦（保留原素材与可调裁剪）。
- `skills/speed-ramp/SKILL.md`：原生变速节奏（实验性）。
- `skills/picture-in-picture/SKILL.md`：画中画小窗（原生位置/缩放/蒙版/音量，实验性）。
- `skills/broll-insert/SKILL.md`：补充画面插入（保留主口播轨与原声）。
- `skills/bgm-sfx/SKILL.md`：BGM/音效独立音频轨、淡入淡出与口播自动压低。
- `skills/follow-end-card/SKILL.md`：关注片尾操作 Skill。
- `skills/transition/SKILL.md`：原生转场（实验性）。
- `skills/color-preset/SKILL.md`：原生调色预设（实验性）。
- `skills/mask-shape/SKILL.md`：原生形状蒙版（实验性）。
- `skills/privacy-mask/SKILL.md`：隐私打码（mosaic 回退 / box 草稿遮挡）。
- `skills/dialogue-captions/SKILL.md`：双人对话分说话人字幕。
- `skills/auto-cover/SKILL.md`：选帧生成封面。
- `catalog/components/split-screen/manifest.json`：AI 读取的参数与能力清单。
- `catalog/components/keyword-captions/manifest.json`：关键词字幕的参数与能力清单。
- `catalog/components/pause-tightening/manifest.json`：口播停顿收紧的参数与能力清单。
- `src/ai_jianji/jianying_local.py`：所有 Skill 共用的剪映执行层。

组件 Skill 会声明适用条件、输入、执行命令、校验项和安全边界，不会各自重复写一套草稿操作代码。

`SplitScreen` 是通用二分屏组件：`SplitPane` 承载视频或图片及视频内口播字幕，
`TextPane` 承载另一侧的静态摘要、标题或要点。`TranscriptPane` 只用于用户明确要求
“逐句字幕显示在黑色内容板”的特殊模式。文字始终独立可编辑。

## 公开素材与肖像权

公开仓库中的组件预览、展厅截图、README 图片和演示视频，凡涉及可识别人物的，均须先完成
不可逆的人脸打码。分屏中同一人物同时出现在多个区域时，每一处人脸都要分别处理。
原始未打码素材只保留在本机，不提交到 Git。完整规则见
[docs/PUBLIC_MEDIA_PRIVACY.md](docs/PUBLIC_MEDIA_PRIVACY.md)。

## 设计思路

它更接近 React/Vue 的 Headless 组件库：

| 前端组件库 | AI剪辑 |
|---|---|
| 组件 | Video、Caption、KeywordEmphasis、Title、SafeZone |
| Props | 视频路径、字幕、关键词、颜色、字号、位置 |
| Slots | 视频轨、正文轨、强调轨、标题轨 |
| Design Tokens | 字体、颜色、描边、位置、安全区 |
| Theme | 烟波宋三色口播、后续更多主题 |
| Renderer | FFmpeg 预览适配器、剪映适配器 |
| Snapshot | 时间线 JSON、剪映操作计划和校验报告 |

基础组件和核心时间线不绑定剪映格式；剪映版本变化时，只需修改适配器。

## 剪映原生优先

组件默认优先使用剪映本地、零积分、非破坏性且用户可继续调整的能力，例如原生裁剪、位置、
缩放、蒙版、文字、音轨和关键帧。不会为了开发方便先做预裁代理或把效果烧进视频。

只有剪映草稿确实不支持时，才允许使用 FFmpeg 或图片合成回退，并记录原因、保留原始素材。
详细规则见 [docs/NATIVE_FIRST.md](docs/NATIVE_FIRST.md)。

组件测试默认复用同一个测试草稿，不因每次参数修改不断新增草稿。只有正式版本、独立场景、
旧草稿已加密或用户明确要求时才新建。详细规则见 [docs/TEST_DRAFT_POLICY.md](docs/TEST_DRAFT_POLICY.md)。

## 当前组件

- `Video`：导入视频素材，保持原比例容纳到目标画布
- `SplitScreen` / `SplitPane` / `SpeechCaptions` / `TranscriptPane` / `TextPane`
- `Caption`：生成正文文字轨
- `KeywordEmphasis`：生成独立强调词轨
- `Title`：生成标题轨
- `SafeZone`：定义安全区
- `TightenedVideo`：按 source range 把同一条视频切成多段原生片段（源素材入点 `source_start`）
- `TimelineBuilder`：组合组件并生成 `Timeline`

当前主题：

- `YANBO_THREE_COLOR`
  - 字体：烟波宋
  - 正文：size 12，白字黑边，`y=-0.82`
  - 强调词：size 14，无动画，`y=-0.58`
  - 强调色：亮蓝 `#4DA3FF`、朱红 `#FF5A4A`、暖黄 `#FFD400`

当前已有组合模板：

- `templates/follow-end-card`
  - 模板展示视频的标准关注引导片尾
  - 720×1280 / 30fps / 1.3 秒
  - 圆形头像、白圈、红色加号切对勾、黄色两行文案
  - 文案：`关注我` / `学剪辑超简单`

## 静态组件展厅

仓库内提供 ElementUI 风格的原生静态组件展厅：

```powershell
python scripts\build_catalog.py
```

生成后启动本地静态服务：

```powershell
python -m http.server 8000 --directory catalog
```

然后打开 `http://localhost:8000/`，可查看当前已有能力的效果预览、参数表、支持变体和给 AI 的使用描述。
浏览器可能会拦截直接以 `file://` 打开页面时的脚本和资源，因此本地预览统一使用 HTTP 服务。

- 人看：`catalog/index.html`
- AI 读：`catalog/index.json` 与 `catalog/components/*/manifest.json`
- 当前收录：烟波宋三色双轨字幕、关键词字幕、扶鹰字幕、静态摘要卡片、开头钩子、章节标题、金句卡片、重点弹窗、A/B 对比卡片、步骤卡片、进度条、口播停顿收紧、原生缩放强调、原生裁剪聚焦、原生变速、画中画、补充画面、BGM 与音效、原生转场、原生调色预设、原生形状蒙版、隐私打码、双人对话字幕、自动封面、关注引导片尾、通用二分屏、时间线与剪映适配基础

## 快速开始

```powershell
$env:PYTHONPATH = "src"
python examples\yanbo_dual_track.py
```

示例会输出：

```text
build/yanbo_timeline.json
build/yanbo_preview.ass
build/yanbo_jianying_plan.json
```

关注片尾示例：

```powershell
python examples\follow_end_card_demo.py
```

## 组件组合

```python
from ai_jianji import (
    Canvas,
    Caption,
    Cue,
    KeywordCue,
    KeywordEmphasis,
    SafeZone,
    TimelineBuilder,
    TimelineValidator,
    Video,
)

timeline = (
    TimelineBuilder(
        "示例视频",
        Canvas(width=1080, height=1440, fps=30),
        safe_zone=SafeZone(),
    )
    .add(Video("input.mp4"))
    .add(Caption((Cue("c1", "有一位老师，整整努力了三年。", 0.0, 3.1),)))
    .add(
        KeywordEmphasis(
            (
                KeywordCue("k1", "整整努力了三年", 0.4, 3.1, "blue"),
            )
        )
    )
    .build(duration=63.7)
)

report = TimelineValidator().validate(timeline)
assert report.ok
```

## 原生二分屏演示

`SplitScreen` 支持上下或左右排列；有主视频时默认把口播字幕放在主视频内部底部。
一条视频复用时默认使用以下上下 50:50 预设：

- 两条轨分别设置剪映原生 `crop`
- 第一分区 `transform_y=0.5`、第二分区静音
- 第二分区 `transform_y=-0.5`
- 不生成预裁代理视频，打开剪映后仍可继续调整裁剪和位置

首次安装剪映写入依赖：

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv\Scripts\python.exe -e ".[jianying]"
```

先运行校验模式，不影响剪映：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --source "<原视频路径>" `
  --drafts-root "<JianyingPro Drafts 路径>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

不同素材也可以直接组合，例如视频和图片做左右二分：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --first "<左方视频路径>" `
  --second "<右方图片路径>" `
  --direction left-right `
  --drafts-root "<JianyingPro Drafts 路径>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

`--transcript "<带时间戳的口播.json>"` 控制主视频内部底部的逐句口播字幕。
`--text "<摘要或要点>"` 控制另一侧静态内容板；默认黑色背景，传入
`--text-background "<图片路径>"` 时使用图片做内容板背景。

确认计划后再完全退出剪映并执行真实写入。省略 `--duration` 时会自动读取原视频时长。
脚本默认不覆盖已有草稿。只有更新明确指定的专用测试草稿时才加 `--replace-existing`；
后端会在替换前自动备份，并在检测到剪映正在运行时拒绝写入。当前本地写入后端首版覆盖视频轨、
图片轨、原生文字轨、裁剪和位置；独立音频轨仍由后续适配器补齐。

如果专用测试草稿已经被新版剪映加密，可额外传入 `--replace-encrypted-test-draft`。
后端会先完整备份旧草稿目录，再用同一 `Timeline` 重新生成的明文草稿替换；该开关只用于
身份明确的专用测试草稿，不用于正式工程。

## 关键词字幕（烟波宋三色双轨）

`skills/keyword-captions` 把带时间的口播转写 JSON 或带时间戳口播稿整理成两条独立剪映原生文字轨：
超过 `--max-chars`（默认 18 字）的片段自动按标点分句并按字符占比对齐时间；正文白字黑边，
关键词按语义分类着色后在强调轨重复展示——`number/result` 亮蓝、`conflict/emotion` 朱红、
`entity/topic` 暖黄，最多三色、无动画。每句正文只对应一个关键词，关键词必须是正文子串；
缺少转写或时间戳时脚本直接报错，不凭空编造字幕。

先运行 `--dry-run` 输出计划与校验报告：

```powershell
.venv\Scripts\python.exe skills\keyword-captions\scripts\run.py `
  --source "<视频路径>" `
  --transcript "<口播转写.json>" `
  --drafts-root "<JianyingPro Drafts 路径>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

也支持 `--script "<带时间戳口播稿.txt>"`（每行 `[mm:ss-mm:ss] 正文 | 关键词=blue`）和
`--keywords "<关键词表>"`。未显式提供关键词时按分句打分自动提取（数字/结果/冲突/情绪/实体线索优先），
并在报告里标记 `keyword_source=auto` 与 `semantic_category`；需要精确控制时用
`--no-auto-keywords` 关闭自动提取，用 `--max-chars 0` 关闭自动分句。完整说明见
`skills/keyword-captions/SKILL.md`。

## 口播停顿收紧（pause-tightening）

`skills/pause-tightening` 检测口播里的停顿、换气、整句口癖和重复开头，默认每处保留约 0.2 秒自然
停顿（`--keep-pause`），输出切点清单（`cuts`）和 source range plan（`keep_ranges`），再用剪映原生
多段视频轨与源素材入点收紧节奏，不生成预裁代理、不吞字。有口播转写 JSON 时检测停顿、整句口癖和
重复开头；没有转写时用本地 ffmpeg 静音检测，只收紧停顿/换气。

先 `--dry-run` 输出切点清单和校验报告，用户确认后用同一份报告写入草稿：

```powershell
.venv\Scripts\python.exe skills\pause-tightening\scripts\run.py `
  --source "<视频路径>" `
  --transcript "<口播转写.json>" `
  --project-name "<目标草稿名>" `
  --report "build\pause_plan.json" `
  --dry-run

.venv\Scripts\python.exe skills\pause-tightening\scripts\run.py `
  --source "<视频路径>" `
  --plan "build\pause_plan.json" `
  --drafts-root "<JianyingPro Drafts 路径>" `
  --project-name "<目标草稿名>"
```

本地后端已支持 `source_start`（剪映原生 `source_timerange`）与同一素材的多段切分；转写模式默认把
保留句子重映射为原生 `口播字幕` 轨（`--no-captions` 关闭）。完整说明见
`skills/pause-tightening/SKILL.md`。

## 文字包装类 Skill（第一组）

以下 Skill 共用 `src/ai_jianji/compositions/cards.py` 的原生文字轨 + 纯色/图片底板组合，
全部支持 `--dry-run`，默认只做后台文件操作，不修改原视频内容：

- `fuying-captions`：扶鹰字幕主题，Arial 优先、缺失回退微软雅黑（实际回退到剪映内置经典雅黑并记录），正文白字黑边、强调词独立轨三色。
- `summary-card`：静态摘要卡片，支持显式文案或从口播转写确定性提炼标题、摘要与 2–4 条要点。
- `opening-hook`：开头钩子/标题/标签 + 半透明遮罩，基础视频轨保持完整时长与原声。
- `chapter-title`：顶部栏目条 + 按章节切换的原生章节标题/副标题轨。
- `quote-card`：金句底板 + 强调线 + 金句/出处文字轨。
- `key-point-popup`：圆角底板（原生矩形蒙版）+ 文字轨 + 可选缩放关键帧（实验性，需真实剪映确认）。
- `comparison-card` / `step-card` / `progress-indicator`：A/B 对比、编号步骤清单、进度条与章节进度。

## 画面强调与多画面 Skill（第二、三组）

- `zoom-emphasis`：关键词/数字/结论时间窗写入原生 `uniform_scale` / `position` 关键帧（实验性）。
- `auto-reframe`：按焦点与目标画布比例计算原生 `crop`，不生成预裁代理。
- `speed-ramp`：按时间窗切段并写入原生 `speed`（0.25–4.0，实验性）。
- `picture-in-picture`：主视频 + 小窗，原生位置/缩放/圆角或圆形蒙版/音量（实验性）。
- `broll-insert`：上层补充画面轨按时间窗出现，主口播轨与原声完整保留。

本地后端已补齐 `MediaClip` 的 `speed`、`keyframes`、`mask`、`transition`、`filter`、`fade_in/out`
与独立 `add_audio`（见 `src/ai_jianji/jianying_local.py`）。

## 声音与包装 Skill（第四组）

- `bgm-sfx`：BGM/音效独立原生音频轨，淡入淡出，按口播区间用音量关键帧自动压低 BGM。
- `follow-end-card`：封装 `FollowEndCard` 模板，头像/文案/颜色/时长参数化，输出渲染 mp4。
- `transition`：按切点分段并在段末写原生转场（实验性）。
- `color-preset`：自然/通透/暖色/对比增强/电影感/黑白原生滤镜预设（实验性）。
- `mask-shape`：矩形/圆形/线性/镜面/爱心/星形原生蒙版（实验性）。
- `privacy-mask`：公开预览用 FFmpeg 不可逆马赛克回退（记录 fallback_reason）；草稿内遮挡块模式可逆仅内部用。
- `dialogue-captions`：双人对话按说话人分两条原生文字轨，左右或上下分区。
- `auto-cover`：显式时间 / 场景检测 / 兜底选帧，本地 ffmpeg 抽帧生成封面。

## 输出适配器

### FFmpeg 预览

```python
from ai_jianji import write_ass, render_preview

write_ass(timeline, "build/preview.ass")
render_preview(
    timeline,
    "build/preview.mp4",
    duration=10,
)
```

`render_preview` 支持指定预览字体目录和字体映射。预览与正式剪映草稿应使用同一个
`Timeline`。

### 剪映操作计划

```python
from ai_jianji import to_jianying_plan

plan = to_jianying_plan(timeline, project_name="新剪映草稿")
payload = plan.to_dict()
```

`to_jianying_plan` 输出与剪映实现无关的操作序列。后续由 `JianyingBackend` 执行：

```text
create_project
add_video / add_audio
add_text
save
```

剪映本地库、`pyJianYingDraft` 或未来兼容层都只需实现这四个后端方法。

## 校验

`TimelineValidator` 当前检查：

- 时间线时长
- 安全区是否有效
- 轨道名称重复
- 单个轨道时间重叠
- 时间越界或负时长
- 文字位置是否超出归一化范围
- 强调色是否超过 3 种
- 正文与强调轨是否在垂直方向有效分开

## 效果预览

项目包含一个浏览器实时示意预览页：

```powershell
cd build/demo_showcase
python -m http.server 8765 --directory . --bind 127.0.0.1
# 浏览器打开 http://127.0.0.1:8765
```

- 共 24 个组件场景，每个场景自动播放。
- 画面由浏览器按 `Timeline` 数据实时生成，不是真实剪映成片；人物为剪影图形，无真实人脸。
- 标注「实验性」的组件已写入剪映原生字段，真实观感仍需在剪映中确认。

静态长截图：`build/demo_showcase/showcase-preview.png`（前 9 个场景示意）。

## 测试

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

## 仓库定位

先稳定基础组件和适配器，再由基础组件组合模板。当前已完成 `FollowEndCard`
以及多个操作 Skill；后续模板都应放在 `templates/<id>/`，并附带真实预览与 manifest。

## License

MIT
