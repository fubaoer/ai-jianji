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

- 用户要求上下或左右二分屏，素材为两条视频、视频加图片、两个图片或一条同源视频：
  读取 [../split-screen/SKILL.md](../split-screen/SKILL.md)。
- 用户要求视频对文字或图片对文字：当前文字 Pane 尚未接入，明确说明缺失能力。
- 用户要求烟波宋三色双轨字幕：当前读取
  [references/components.md](references/components.md) 中的 `Caption / KeywordEmphasis`；
  后续独立 Skill 尚未建立。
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
   剪映运行时写入，更新专用测试草稿前自动备份；当前首版只支持视频轨、原生裁剪和位置。

## 当前主题

- `YANBO_THREE_COLOR`
- 烟波宋；正文 size 12、白字黑边、`y=-0.82`
- 强调词 size 14、无动画、`y=-0.58`
- 强调色最多三种：`#4DA3FF`、`#FF5A4A`、`#FFD400`

## 现有模板与组合

- `skills/split-screen`：通用 50:50 二分屏 Skill，支持上下/左右与视频/图片双媒体组合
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
