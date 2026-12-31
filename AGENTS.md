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

## 目录

- `src/ai_jianji/core.py`：Canvas、Track、Timeline、TextCue 等核心模型
- `src/ai_jianji/components.py`：基础组件和 TimelineBuilder
- `src/ai_jianji/themes.py`：设计 token 与主题
- `src/ai_jianji/validator.py`：时间线和样式校验
- `src/ai_jianji/preview.py`：FFmpeg / ASS 预览适配器
- `src/ai_jianji/jianying.py`：剪映操作计划与后端协议
- `src/ai_jianji/compositions/`：由基础组件组成的模板级组件
- `schemas/`：JSON Schema
- `examples/`：最小可运行示例
- `templates/`：模板 manifest、资源和预览
- `skills/ai-jianji/`：供 Codex 读取的项目 Skill

## 验证命令

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python examples\yanbo_dual_track.py
```

## 当前边界

- 当前只包含第一份模板：`templates/follow-end-card`。
- 模板展示类视频统一使用 `FollowEndCard` 收尾，默认文案为“关注我 / 学剪辑超简单”。
- 当前剪映适配器负责生成通用操作计划，不直接依赖剪映运行中的窗口。
- 预览适配器不把预览文件冒充剪映正式导出。
