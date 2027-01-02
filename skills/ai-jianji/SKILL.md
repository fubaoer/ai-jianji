---
name: ai-jianji
description: AI剪辑组件库总入口。根据用户需求选择并读取对应操作 Skill，组合统一 Timeline、校验并执行剪映草稿写入；用户要求分屏、关键词字幕、片尾或扩展组件库时使用。
---

# AI剪辑组件库

项目定位：给 AI 用的剪辑库。优先组合基础组件和主题 token，不直接手写大段剪映草稿 JSON。

## 先读什么

1. 仓库根目录 `AGENTS.md`。
2. `README.md` 的当前组件与适配器说明。
3. 需要基础 props 时读 [references/components.md](references/components.md)。
4. 根据操作能力加载组件 Skill；不要凭记忆重写其实现。

## 组件 Skill 路由

- 用户要求上下或左右二分屏，素材包含视频、图片或文字：
  读取 [../split-screen/SKILL.md](../split-screen/SKILL.md)。
  有主视频时口播字幕默认放视频内部底部；另一侧文字板展示静态摘要或要点。
- 用户要求烟波宋三色双轨字幕、关键词字幕或给口播加正文/强调词：
  读取 [../keyword-captions/SKILL.md](../keyword-captions/SKILL.md)。
  需要口播转写 JSON 或带时间戳口播稿；缺少转写时先要求转写，不凭空编造字幕。
  只需要基础 props 时再参考 [references/components.md](references/components.md) 的
  `Caption / KeywordEmphasis`。
- 用户要求去停顿、收紧口播节奏、去气口/口癖或重复开头：
  读取 [../pause-tightening/SKILL.md](../pause-tightening/SKILL.md)。
  默认每处保留约 0.2 秒自然停顿；先 `--dry-run` 输出切点清单和 source range plan，
  用户确认后再用同一份 `--plan` 报告写入草稿，不预渲染代理、不吞字。
- 用户要求扶鹰字幕主题（Arial，缺失回退微软雅黑）：
  读取 [../fuying-captions/SKILL.md](../fuying-captions/SKILL.md)。
- 用户要求静态摘要卡片、标题+摘要+2–4 条要点：
  读取 [../summary-card/SKILL.md](../summary-card/SKILL.md)。
- 用户要求开头标题/钩子/前三秒重点包装：
  读取 [../opening-hook/SKILL.md](../opening-hook/SKILL.md)。
- 用户要求章节标题、小节标签或栏目条：
  读取 [../chapter-title/SKILL.md](../chapter-title/SKILL.md)。
- 用户要求金句/引用卡片：读取 [../quote-card/SKILL.md](../quote-card/SKILL.md)。
- 用户要求关键词/数字/结论重点弹窗：读取 [../key-point-popup/SKILL.md](../key-point-popup/SKILL.md)。
- 用户要求关键词/数字/结论处推近、缩放或位置强调：
  读取 [../zoom-emphasis/SKILL.md](../zoom-emphasis/SKILL.md)（原生关键帧，实验性）。
- 用户要求横屏转竖屏、主体聚焦或裁剪重构：
  读取 [../auto-reframe/SKILL.md](../auto-reframe/SKILL.md)（原生 crop，保留原素材）。
- 用户要求局部加速、慢放或关键动作变速：
  读取 [../speed-ramp/SKILL.md](../speed-ramp/SKILL.md)（原生 speed，实验性）。
- 用户要求画中画、小窗、圆角/圆形蒙版小窗：
  读取 [../picture-in-picture/SKILL.md](../picture-in-picture/SKILL.md)（实验性）。
- 用户要求在指定时间插入补充画面/B-roll 且保留主口播与原声：
  读取 [../broll-insert/SKILL.md](../broll-insert/SKILL.md)。
- 用户要求加 BGM、音效、淡入淡出或按口播自动压低背景音乐：
  读取 [../bgm-sfx/SKILL.md](../bgm-sfx/SKILL.md)。
- 用户要求关注片尾（头像、两行文案、颜色、时长可参数化）：
  读取 [../follow-end-card/SKILL.md](../follow-end-card/SKILL.md)。
- 用户要求原生转场、切镜衔接：读取 [../transition/SKILL.md](../transition/SKILL.md)（实验性）。
- 用户要求调色预设（自然/通透/暖色/对比增强等）：读取 [../color-preset/SKILL.md](../color-preset/SKILL.md)（实验性）。
- 用户要求矩形/圆形/线性等形状蒙版：读取 [../mask-shape/SKILL.md](../mask-shape/SKILL.md)（实验性）。
- 用户要求公开预览人脸打码/遮挡：读取 [../privacy-mask/SKILL.md](../privacy-mask/SKILL.md)。
- 用户要求双人对话按说话人/分区显示字幕：读取 [../dialogue-captions/SKILL.md](../dialogue-captions/SKILL.md)。
- 用户要求从视频选帧生成封面：读取 [../auto-cover/SKILL.md](../auto-cover/SKILL.md)。
- 用户要求关注片尾：当前使用 `templates/follow-end-card` 与 `FollowEndCard`；
  后续独立 Skill 尚未建立。

## 工作流

1. 从时间线需求拆出画布、视频源、正文、强调词、标题和安全区。
2. 先用总入口识别用户操作，再加载对应组件 Skill，并用 `TimelineBuilder` 组合
   `Video / SplitScreen / Caption / KeywordEmphasis / Title / SafeZone`。
3. 用 `TimelineValidator` 校验；有 error 不继续输出草稿。
4. 生成剪映草稿前先读 `docs/NATIVE_FIRST.md`：
   - 优先使用剪映原生、零积分、非破坏性能力。
   - 不先用预裁代理、烧录文字或合成图片替代原生功能。
   - 只有原生确实不支持时才写回退方案。
5. 测试迭代前读 `docs/TEST_DRAFT_POLICY.md`：
   - 优先复用同一个测试草稿。
   - 修改前确认剪映已退出且草稿仍是明文 JSON。
   - 不修改正式草稿或无关草稿。
6. 把同一个 `Timeline` 输出为：
   - JSON 时间线计划
   - ASS 或 FFmpeg 本地预览
   - `to_jianying_plan(...)` 剪映操作计划
7. 预览通过后，再由可用的 `JianyingBackend` 执行操作计划；测试优先更新测试草稿。
8. 不覆盖正式草稿；不使用付费剪辑 Agent，除非用户明确授权。
9. 各组件 Skill 都调用共享的 `LocalJianyingBackend`，不要各自复制草稿写入逻辑。它会拒绝在
   剪映运行时写入，更新专用测试草稿前自动备份；当前支持视频轨（源素材入点、多段切分、变速、
   关键帧、蒙版、转场、滤镜、淡入淡出）、图片轨、原生文字轨（含字体回退链）和独立音频轨
   （音量、淡入淡出、音量关键帧）。

## 当前主题

- `YANBO_THREE_COLOR`
- 烟波宋；正文 size 12、白字黑边、`y=-0.82`
- 强调词 size 14、无动画、`y=-0.58`
- 强调色最多三种：`#4DA3FF`、`#FF5A4A`、`#FFD400`

## 现有模板与组合

- `skills/split-screen`：通用 50:50 二分屏 Skill，支持上下/左右与视频、图片、文字组合
- `skills/keyword-captions`：烟波宋三色关键词字幕 Skill，正文轨与强调词轨分离，输出统一 `Timeline`
- `skills/pause-tightening`：口播停顿收紧 Skill，切点清单 + source range plan，原生多段视频轨
- `skills/fuying-captions`：扶鹰字幕主题（Arial 回退微软雅黑，三色双轨）
- `skills/summary-card`：静态摘要卡片（背景板 + 原生标题/摘要/要点轨）
- `skills/opening-hook`：开头钩子/标题包装（不改原视频节奏与原声）
- `skills/chapter-title`：章节标题与栏目条
- `skills/quote-card`：金句/引用卡片
- `skills/key-point-popup`：重点弹窗（原生蒙版 + 缩放关键帧，实验性）
- `skills/zoom-emphasis`：原生缩放/位置关键帧强调（实验性）
- `skills/auto-reframe`：原生裁剪聚焦（保留原素材）
- `skills/speed-ramp`：原生变速节奏（实验性）
- `skills/picture-in-picture`：画中画小窗（原生蒙版/变换，实验性）
- `skills/broll-insert`：补充画面插入（保留主轨与原声）
- `skills/bgm-sfx`：BGM/音效独立音频轨、淡入淡出、口播自动压低（原生音量关键帧）
- `skills/follow-end-card`：关注片尾操作 Skill（头像/文案/颜色/时长参数化）
- `skills/transition`：原生转场（实验性）
- `skills/color-preset`：原生调色预设（实验性）
- `skills/mask-shape`：原生形状蒙版（实验性）
- `skills/privacy-mask`：隐私打码（mosaic 为 FFmpeg 回退，box 为草稿遮挡）
- `skills/dialogue-captions`：双人对话分说话人字幕
- `skills/auto-cover`：视频选帧生成封面
- `templates/follow-end-card`：模板展示视频的标准关注片尾
- 默认文案：`关注我` / `学剪辑超简单`
- 默认效果：黑底、圆形头像、白圈、红色加号切对勾、黄色两行文字、1.3 秒
- 用户要求展示模板、生成片尾或关注引导时，优先使用 `FollowEndCard`

## 扩展规则

- 新视觉能力先做基础组件或主题 token，再做完整模板。
- 核心 `Timeline` 不依赖剪映；剪映、FFmpeg、未来的网页预览分别写适配器。
- 修改组件后运行：

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

## 边界

- 当前只包含第一份组合模板 `FollowEndCard`，不包含大量成品模板集合。
- 预览文件不能冒充剪映正式导出。
- 剪映打开后会迁移或加密草稿；此时不尝试本地热改，修订时从同一 `Timeline` 创建新草稿。
