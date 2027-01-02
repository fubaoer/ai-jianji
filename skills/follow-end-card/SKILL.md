---
name: follow-end-card
description: 关注引导片尾操作 Skill：把现有关注片尾模板封装为可调用入口，头像、两行文案、背景色、强调色、文字色、圆环色、时长、尺寸与帧率全部参数化，输出渲染后的 mp4 片尾（Pillow + 本地 ffmpeg，非剪映草稿）。
---

# 关注引导片尾（follow-end-card）

封装 `FollowEndCard` 模板：黑底、圆形头像、白色圆环、红色加号切换对勾、两行黄色 CTA 文案，
默认 720×1280 / 30fps / 1.3 秒，文案默认 `关注我` / `学剪辑超简单`。

## 输入

- `--avatar <头像图片>`（必填）
- `--line1` / `--line2`（默认 `关注我` / `学剪辑超简单`）
- `--duration`（默认 1.3）、`--width`（720）、`--height`（1280）、`--fps`（30）
- 颜色：`--background`（`#000000`）、`--accent`（`#FC254B`）、`--text-color`（`#F6D403`）、
  `--ring-color`（`#FFFFFF`）
- `--output <mp4>`（真实渲染必填）、`--contact-sheet <png>`（可选）、`--audio <音频>`（可选）、
  `--avatar-crop left,top,right,bottom`（可选）、`--font-path`（可选）

## 用法

```powershell
.venv\Scripts\python.exe skills\follow-end-card\scripts\run.py `
  --avatar "<头像.png>" --line1 "关注我" --line2 "学剪辑超简单" `
  --duration 1.3 --output "build\end_card.mp4" `
  --report "build\end_card_plan.json" --dry-run
```

先 `--dry-run` 检查 `card` 参数与 `frame_count`（不渲染）；确认后去掉 `--dry-run` 生成 mp4，
可同时输出接触表。`frame_count` 必须不小于 `plus_frames + transition_frames`（默认 10 帧）。

## 限制

- 这是模板渲染输出（`renderer` 标注为 Pillow + ffmpeg），**不是**剪映原生可编辑草稿；
  需要剪映里继续编辑片尾时请用原生文字/图片轨组件组合。
- 渲染包含 `-c:a aac`（带 `--audio` 时）；本机 ffmpeg 的 AAC 编码器异常时请去掉 `--audio`
  或在剪映里自行添加音效。
- 公开预览中的头像与人物素材需确认权利；可识别人脸必须打码。
