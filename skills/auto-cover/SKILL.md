---
name: auto-cover
description: 从视频中选帧并生成封面图片：支持显式时间、用本地 ffmpeg 场景检测自动挑切镜点（靠近 25% 处）、以及兜底 10% 位置；只抽一帧为 jpg/png/webp，不修改原视频。
---

# 自动封面（auto-cover）

用本地 ffmpeg 从视频中选一帧导出为封面图：
- 显式时间：`--time <秒>`，方法记为 `explicit`；
- 自动场景检测：本地 `ffmpeg select='gt(scene,阈值)'` 解析候选切镜点，选最接近视频 25% 处的
  切镜点，方法记为 `scene`；
- 兜底：无切镜点时取视频 10% 处，方法记为 `fallback`。

## 用法

```powershell
.venv\Scripts\python.exe skills\auto-cover\scripts\run.py `
  --source "<视频>" --output "build\cover.jpg" --width 1080 `
  --report "build\cover_plan.json" --dry-run
```

去掉 `--dry-run` 后生成封面图片；`--time 1.5` 显式选帧；`--no-scene-detect` 跳过场景检测直接
兜底；`--scene-threshold`（默认 0.3）调整切镜灵敏度。

先 `--dry-run` 检查 `selected_time`、`method`、`scene_times`，确认后再生成文件。

## 限制

- 封面只抽帧，不叠加标题文字（需要文字包装可用 `opening-hook` 等 Skill 或后期在剪映里加）。
- 场景检测耗时随视频长度增加；无切镜点的纯色/单镜头视频会走兜底时间。
- 不写入剪映草稿；不修改原视频。
