---
name: color-preset
description: 常用原生调色预设：自然、通透、暖色、对比增强、电影感、黑白，写入剪映原生滤镜（FilterType + 强度），不烧录、不生成新素材。状态：实验性（滤镜结构已测试，需真实剪映确认观感）。
---

# 原生调色预设（color-preset）

给整段视频写入一个剪映原生滤镜（`FilterType` 枚举名 + 强度 0–100），不改变原素材、不烧录。
预设映射：

| 预设 | 名称 | 剪映滤镜 | 默认强度 |
| --- | --- | --- | --- |
| `natural` | 自然 | 自然 | 60 |
| `clear` | 通透 | 清透自然 | 65 |
| `warm` | 暖色 | 云暖 | 55 |
| `contrast` | 对比增强 | 鲜明 | 60 |
| `cinematic` | 电影感 | 质感电影 | 50 |
| `mono` | 黑白 | 高清黑白 | 70 |

## 用法

```powershell
.venv\Scripts\python.exe skills\color-preset\scripts\run.py `
  --source "<视频>" --preset warm --intensity 55 `
  --project-name "<目标草稿名>" --dry-run
```

先 `--dry-run` 检查 `preset`、`filter_type`、`intensity` 与 `validation.ok=true`；确认后再写入
专用测试草稿。

## 状态与限制

- **实验性**：原生滤镜已写入 `materials` 并通过草稿结构测试，实际观感需真实剪映确认。
- 只做整段统一滤镜，不做局部调色/曲线/LUT；滤镜枚举名来自 pyJianYingDraft 内置列表。
