# AI剪辑 Agent 指南

项目定位：给 AI 使用的声明式剪辑组件库。

## 工作原则

1. 先组件、后模板。不要为了做一个成片，把整套视觉样式硬编码进草稿 JSON。
2. 核心时间线保持工具无关；FFmpeg、剪映等差异放在适配器中。
3. 新草稿不得覆盖已有剪映草稿。
4. 预览和剪映草稿必须从同一个 `Timeline` 生成，避免预览与工程不一致。
5. 字体缺失、正文字体回退和可选动画必须显式记录，不能假装已生效。
6. 默认不调用付费剪辑 Agent 或外部云服务。
7. 任何删除源素材、旧版本或用户文档的操作都需要明确授权。
8. 这是独立组件库研发项目：不得修改、替换或重构现有 `C:\Users\Administrator\Documents\ChatGPT\剪辑`
   中的剪辑脚本、Skill、流程归档、制作报告、成片和剪映草稿，除非用户明确要求接入。
9. 组件库开发与测试只写入仓库自己的 `build/`、`tests/`、`templates/` 或单独确认的临时目录；
   不自动覆盖用户视频、审批粗剪、精修成片和现有工程。
10. 未经用户明确要求，不把仓库内实验版 Skill 复制到全局 `~/.codex/skills`，
    不写剪映当前 `root_meta_info.json`，也不创建或修改真实剪映草稿。
11. **剪映原生优先**：实现组件时先使用剪映本地、零积分、非破坏性且用户可继续调整的能力
    （裁剪、位置、缩放、蒙版、文字、音轨、关键帧等），不要先做预裁代理或烧录成片。
12. 只有剪映本地草稿确实不支持时，才使用 FFmpeg、图片合成或预渲染回退；
    回退必须记录原因、保留原素材，并明确标注它不是原生可编辑能力。
13. 草稿创建成功不等于效果成功：必须检查原生字段和引用，并让真实剪映草稿成为验收对象。
14. **测试草稿复用**：组件测试优先固定使用同一个测试草稿并更新其内容，避免每次迭代都新增草稿。
    只有正式版本、独立场景、旧草稿已加密或用户明确要求时才新建。
15. 修改测试草稿前必须检查剪映进程和明文 JSON 状态；不修改正式草稿，不覆盖无关草稿。
16. **公开人像必须打码**：提交到公开仓库的组件预览、展厅截图、README 图片和演示视频中，
    可识别人物必须先做不可逆打码。分屏中同一人物出现多次时，每一处都要分别打码。
    原始未打码素材只保留在本机，不进入 Git 历史。
17. **默认后台处理**：生成、校验、备份和写入草稿优先全部在后台文件层完成，不主动打开、
    激活、关闭或点击剪映窗口，不抢占用户前台。只有后台结构检查和自动化测试无法确认、
    确实必须核对剪映真实表现时，用户已授权进行必要的最小化界面操作；不得触碰无关草稿，
    不得强制退出未保存的工程。

## 目录

- `src/ai_jianji/core.py`：Canvas、Track、Timeline、TextCue 等核心模型
- `src/ai_jianji/components.py`：基础组件和 TimelineBuilder
- `src/ai_jianji/themes.py`：设计 token 与主题
- `src/ai_jianji/validator.py`：时间线和样式校验
- `src/ai_jianji/preview.py`：FFmpeg / ASS 预览适配器
- `src/ai_jianji/jianying.py`：剪映操作计划与后端协议
- `src/ai_jianji/jianying_local.py`：本机剪映草稿后端、进程检查、备份与替换
- `src/ai_jianji/compositions/`：由基础组件组成的模板级组件
- `schemas/`：JSON Schema
- `examples/`：最小可运行示例
- `templates/`：模板 manifest、资源和预览
- `catalog/`：ElementUI 风格静态组件展厅、预览资源和 AI manifest
- `scripts/build_catalog.py`：从组件 manifest 生成 `catalog/index.json` 与页面数据
- `examples/split_screen_demo.py`：调用二分屏 Skill 的兼容演示入口
- `docs/NATIVE_FIRST.md`：原生优先与回退决策规则
- `docs/TEST_DRAFT_POLICY.md`：测试草稿复用和新建条件
- `docs/PUBLIC_MEDIA_PRIVACY.md`：公开预览中的人脸打码和肖像权规则
- `skills/ai-jianji/`：供 Codex 读取的项目 Skill
- `skills/split-screen/`：上下/左右、视频/图片/文字 50:50 二分屏操作 Skill 与执行入口
- `skills/keyword-captions/`：烟波宋三色关键词字幕操作 Skill 与执行入口
- `skills/pause-tightening/`：口播停顿收紧操作 Skill 与执行入口
- `skills/fuying-captions/`、`summary-card/`、`opening-hook/`、`chapter-title/`、`quote-card/`、`key-point-popup/`、`comparison-card/`、`step-card/`、`progress-indicator/`：文字包装类操作 Skill
- `skills/zoom-emphasis/`、`auto-reframe/`、`speed-ramp/`、`picture-in-picture/`、`broll-insert/`：画面强调与多画面操作 Skill
- `skills/bgm-sfx/`、`follow-end-card/`、`transition/`、`color-preset/`、`mask-shape/`、`privacy-mask/`、`dialogue-captions/`、`auto-cover/`：声音、包装、合规与工具类操作 Skill
- `src/ai_jianji/compositions/keyword_captions.py`：关键词字幕的口播解析、关键词匹配与 Timeline 组合
- `src/ai_jianji/compositions/pause_tightening.py`：停顿/口癖/重复开头检测、切点计划与原生多段视频轨
- `src/ai_jianji/compositions/cards.py`：摘要卡、钩子、章节、金句、弹窗、对比、步骤、进度条等文字包装组合
- `src/ai_jianji/compositions/overlay_kit.py`：纯色图层、文字轨与时间线拼装的共享工具
- `src/ai_jianji/compositions/zoom_emphasis.py`、`auto_reframe.py`、`speed_ramp.py`、`pip.py`、`broll.py`、`audio_mix.py`、`looks.py`、`privacy_mask.py`、`dialogue_captions.py`、`auto_cover.py`：其余组件组合
- `src/ai_jianji/cli_support.py`：各 Skill 脚本共享的输出参数、校验、dry-run 报告与写入流程
- `docs/WORKBUDDY_PROGRESS.md`：剩余组件开发进度与已知限制

## 验证命令

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python examples\yanbo_dual_track.py
python scripts\build_catalog.py
```

## 当前边界

- 当前只包含第一份模板：`templates/follow-end-card`。
- 模板展示类视频统一使用 `FollowEndCard` 收尾，默认文案为“关注我 / 学剪辑超简单”。
- 当前剪映适配器负责生成通用操作计划，不直接依赖剪映运行中的窗口。
- 预览适配器不把预览文件冒充剪映正式导出。
