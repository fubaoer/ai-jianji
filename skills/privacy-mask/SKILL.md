---
name: privacy-mask
description: 公开预览的人脸打码或遮挡：mosaic 模式用本地 FFmpeg 像素化生成不可逆打码预览文件（回退能力并记录原因）；box 模式在草稿里生成可编辑纯色遮挡块（可逆，仅供内部预览）。每个可识别人脸出现位置都要分别给框。
---

# 隐私打码（privacy-mask）

公开仓库的预览、README 图片和展厅素材里，可识别人脸必须逐处打码，见
`docs/PUBLIC_MEDIA_PRIVACY.md`。

两种模式：

- **`mosaic`（默认，公开预览必须用）**：剪映草稿库（pyJianYingDraft）没有马赛克特效字段，
  因此使用本地 FFmpeg 把每个 `x,y,w,h` 归一化人脸框像素化，输出新的预览文件；
  原始素材保留在本机、不修改、不提交 Git。报告里记录 `fallback_reason`。
- **`box`（内部草稿预览）**：在草稿里为每个框生成一条独立纯色遮挡图层，可在剪映继续调整，
  但可被移除（可逆），**不能**用于公开预览。

## 用法

不可逆马赛克（回退能力）：

```powershell
.venv\Scripts\python.exe skills\privacy-mask\scripts\run.py `
  --source "<原视频>" --box "0.30,0.18,0.22,0.22" --box "0.52,0.20,0.22,0.22" `
  --mode mosaic --block-size 18 --output "build\preview_redacted.mp4" `
  --report "build\privacy_report.json" --dry-run
```

去掉 `--dry-run` 后生成打码后的预览文件；`--box` 格式 `x,y,w,h`（0–1 归一化，相对画面），
同一人物在分屏/画中画出现多次时每处各给一个框；`--source-size 宽x高` 可避免探测尺寸。

草稿内遮挡块：

```powershell
.venv\Scripts\python.exe skills\privacy-mask\scripts\run.py `
  --source "<原视频>" --box "0.30,0.18,0.22,0.22" --mode box `
  --project-name "<目标草稿名>" --dry-run
```

## 限制

- **回退能力**：马赛克不是剪映原生可编辑字段，报告会明确记录 `fallback=true` 与原因。
- 不内置人脸检测：框坐标需由用户或外部检测结果提供；不自动跟踪运动人脸（静态框覆盖全程）。
- `box` 模式可逆，只能用于内部草稿预览，不得作为公开预览交付。
