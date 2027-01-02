---
name: auto-reframe
description: 根据主体焦点位置计算剪映原生裁剪与聚焦：按目标画布比例算出裁剪区域并用非破坏性原生 crop 写入，保留原素材和可继续调整的裁剪范围，不生成预裁代理。
---

# 原生裁剪聚焦（Auto Reframe）

根据目标画布比例、素材尺寸、主体焦点（归一化 `focus_x/focus_y`）和推近倍数 `zoom`，计算
一个最大铺满画布的裁剪区域（居中于焦点并夹紧在素材边界内），写入剪映原生 `crop`，原素材与
完整画面保留，用户打开剪映后仍可拖动裁剪框。

## 输入

- 视频路径（`--source`）
- `--focus-x` / `--focus-y`：主体焦点归一化位置，默认 `0.5 / 0.5`（可由用户或外部检测提供）
- `--zoom`：在铺满裁剪基础上继续推近的倍数，默认 1.0，必须 ≥ 1.0
- `--source-size 宽x高`：素材尺寸；省略时自动探测（需要 pyJianYingDraft）
- 画布 `--width / --height`（默认 1080×1920）

## 用法

```powershell
.venv\Scripts\python.exe skills\auto-reframe\scripts\run.py `
  --source "<视频绝对路径>" `
  --focus-x 0.5 --focus-y 0.42 --zoom 1.2 `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查输出中的 `crop`（`upper_left_x/y`、`lower_right_x/y` 归一化值）与
`validation.ok=true`，确认后再写入专用测试草稿。

## 限制

- 不内置人脸/人体检测：主体位置需用户或外部 AI/检测结果给出；默认居中。
- 只做静态裁剪聚焦，不生成随时间移动的跟踪裁剪（需要时可按时间窗多次调用或后续扩展）。
- 裁剪是剪映原生非破坏性字段，不生成预裁代理。
