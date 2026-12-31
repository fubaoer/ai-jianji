# AI剪辑

**给 AI 用的剪辑库。**

`AI剪辑` 是一个面向 AI Agent 的声明式剪辑组件库。AI 不需要每次手写完整剪映草稿 JSON，而是组合
`Video`、`Caption`、`KeywordEmphasis`、`Title` 等基础组件，生成统一的时间线计划，再交给适配器输出：

- FFmpeg 本地预览
- 剪映草稿操作计划
- 未来的输出版本或其它 NLE 适配器

## 在线预览

[打开 AI剪辑组件展厅](https://fubaoer.github.io/ai-jianji/)

![AI剪辑组件展厅](docs/assets/catalog-preview.png)

| 关注引导片尾 | 二分屏（上下/左右、双媒体） | 烟波宋三色双轨字幕 |
| --- | --- | --- |
| ![关注引导片尾](catalog/assets/follow-end-card/contact_sheet.png) | ![二分屏](catalog/assets/split-screen/5x5-native-crop.png) | ![烟波宋三色双轨字幕](catalog/assets/yanbo-three-color/contact_sheet.png) |

## 给 AI 的组件 Skill

仓库采用“总入口 Skill + 操作 Skill + 共享执行层”的结构：

- `skills/ai-jianji/SKILL.md`：识别需求并路由到具体操作 Skill。
- `skills/split-screen/SKILL.md`：通用二分屏 Skill，支持上下/左右与视频、图片、文字组合。
- `catalog/components/split-screen/manifest.json`：AI 读取的参数与能力清单。
- `src/ai_jianji/jianying_local.py`：所有 Skill 共用的剪映执行层。

组件 Skill 会声明适用条件、输入、执行命令、校验项和安全边界，不会各自重复写一套草稿操作代码。

`SplitScreen` 是通用二分屏组件：`SplitPane` 承载视频或图片，`TranscriptPane` 把口播
转写按时间逐句同步到原生文字轨，`TextPane` 只用于用户明确要求的固定标题或摘要。
文字分区默认生成黑色背景板，也可以把用户图片作为背景板；文字始终独立可编辑。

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
- `SplitScreen` / `SplitPane` / `TranscriptPane` / `TextPane`：声明视频、图片或口播文字分区
- `Caption`：生成正文文字轨
- `KeywordEmphasis`：生成独立强调词轨
- `Title`：生成标题轨
- `SafeZone`：定义安全区
- `TimelineBuilder`：组合组件并生成 `Timeline`

当前主题：

- `YANBO_THREE_COLOR`
  - 字体：烟波宋
  - 正文：size 12，白字黑边，`y=-0.82`
  - 强调词：size 14，无动画，`y=-0.58`
  - 强调色：亮蓝 `#4DA3FF`、朱红 `#FF5A4A`、暖黄 `#FFD400`

当前已有第一份组合模板：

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
- 当前收录：烟波宋三色双轨字幕、关注引导片尾、通用二分屏、时间线与剪映适配基础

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

`SplitScreen` 接受 `SplitPane`、`TranscriptPane` 或 `TextPane`，支持上下或左右排列。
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

口播文字分区使用 `--transcript "<带时间戳的口播.json>"`：同一`口播文字`轨内按时间逐句
切换，默认黑色背景板。只有用户明确要求标题或固定文案时才使用 `--text "<文字>"`。
传入 `--text-background "<图片路径>"` 时，该图片只作为口播文字背景板。

确认计划后再完全退出剪映并执行真实写入。省略 `--duration` 时会自动读取原视频时长。
脚本默认不覆盖已有草稿。只有更新明确指定的专用测试草稿时才加 `--replace-existing`；
后端会在替换前自动备份，并在检测到剪映正在运行时拒绝写入。当前本地写入后端首版覆盖视频轨、
图片轨、原生文字轨、裁剪和位置；独立音频轨仍由后续适配器补齐。

如果专用测试草稿已经被新版剪映加密，可额外传入 `--replace-encrypted-test-draft`。
后端会先完整备份旧草稿目录，再用同一 `Timeline` 重新生成的明文草稿替换；该开关只用于
身份明确的专用测试草稿，不用于正式工程。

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

## 测试

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

## 仓库定位

先稳定基础组件和适配器，再由基础组件组合模板。当前已完成第一份组合模板
`FollowEndCard`；后续模板都应放在 `templates/<id>/`，并附带真实预览与 manifest。

## License

MIT
