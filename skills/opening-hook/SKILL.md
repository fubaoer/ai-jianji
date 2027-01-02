---
name: opening-hook
description: 在开头叠加标题、钩子、副标题和标签，并用半透明遮罩提高可读性；只增加原生文字与遮罩图层，不剪原视频、不改原声和原有节奏。默认覆盖前 3 秒。
---

# 开头钩子包装

在视频开头叠加原生文字轨与半透明遮罩，完成标题、钩子和前三秒重点包装。基础视频轨保持原样：
`start=0`、完整时长、`volume=1.0`、`speed=1.0`、无裁剪、无关键帧，因此不破坏原视频节奏和原声。

## 输入

- 视频路径（`--source`）
- `--hook`：主标题/钩子（必填）
- `--subhook`：副标题（可选）
- `--tag`：顶部小标签（可选，暖黄色）
- `--hook-duration`：覆盖时长，默认 3.0 秒；`--start` 默认 0.0
- `--scrim-alpha`：半透明黑遮罩透明度，默认 0.42；传 0 关闭遮罩

## 用法

```powershell
.venv\Scripts\python.exe skills\opening-hook\scripts\run.py `
  --source "<视频绝对路径>" `
  --hook "三秒学会剪辑" `
  --subhook "新手也能上手" `
  --tag "干货" `
  --hook-duration 3 `
  --project-name "<目标草稿名>" `
  --report "build\opening_hook_plan.json" `
  --dry-run
```

先 `--dry-run` 检查：轨道为 `原视频 / 开场遮罩 / 开场钩子 / 开场副标题 / 开场标签`（可选轨按
参数出现），钩子文字时间窗为 `[start, start+hook_duration]`，`source_preserved=true`，
`validation.ok=true`；确认后再写入专用测试草稿。

## 限制

- 不包含动画/逐字弹出；只做静态开头包装，不改变原视频剪辑点。
- 遮罩是半透明纯色图片图层（原生可调透明度），不是文字背景盒。
