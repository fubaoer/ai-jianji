---
name: split-screen
description: 用剪映原生轨道生成 50:50 二分屏草稿，支持上下或左右排列以及视频、图片、文字组合。默认有主视频时口播字幕放在主视频内部最下方；另一侧文字板展示静态摘要或要点。当前不用于非 50:50 比例。
---

# 二分屏

`SplitScreen` 用一个通用组件描述两个分区。`direction=top-bottom` 表示上下，`left-right` 表示左右。`SplitPane` 承载视频/图片及视频内口播字幕，`TextPane` 承载另一侧的静态摘要、标题或要点；`TranscriptPane` 仅用于用户明确要求“逐句字幕放在黑色内容板”的特殊模式。

## 素材判断

- 默认顺序：有视频时视频固定放第一分区（上或左），图片或文字放第二分区（下或右）；没有视频但有图片时图片放第一分区、文字放第二分区。用户明确指定时才反转。
- 只提供一条视频：默认做同源、上下 50:50。
- 两个独立视频：第一条作为主视频并承载唯一一份主口播字幕，第二条作为辅视频。
- 视频 + 图片：视频在前，图片在后；口播字幕留在视频分区内部底部，不覆盖图片。
- 视频 + 文字：视频在前；口播字幕在视频内部底部，另一侧黑板显示由口播提炼的标题、摘要或 2–4 条静态要点，不逐句跳动。
- 图片 + 文字：图片在前；没有主视频时文字板使用用户提供的文案，或从配音/口播提炼内容。
- 同源视频对视频：口播字幕只放到第一分区一次，不能上下或左右各复制一份。
- 用户说明“图片只是背景板”：把该图片作为静态文字内容板的背景，不要再增加第三个分区。
- 只有用户明确要求“逐句字幕直接显示在黑色内容板”时，才使用 `TranscriptPane` 特殊模式。
- 字幕和文字板都必须保持独立原生文字轨，不能烧录进背景图片。

## 执行前读取

1. 参数清单：`catalog/components/split-screen/manifest.json`
2. 原生优先规则：`docs/NATIVE_FIRST.md`
3. 测试草稿规则：`docs/TEST_DRAFT_POLICY.md`

## 需要的信息

- 主素材与副素材的本地绝对路径；同源模式只给一条视频
- 布局方向：`top-bottom` 或 `left-right`
- 口播转写 JSON（含 `segments/start/end/text`）用于视频内逐句字幕
- 另一侧文字板的静态标题、摘要或 2–4 条要点；可由口播内容提炼
- 字幕和内容板的字体、字号、颜色、描边
- 剪映 `JianyingPro Drafts` 根目录
- 目标草稿名

默认裁剪和位移是为当前竖屏人物素材验证的 50:50 预设。素材构图不匹配时，通过
`--first-crop`、`--second-crop` 传入 `left,top,right,bottom` 归一化裁剪值。

## 工作流

1. 先判断素材组合和布局方向，再选择同源或独立素材模式。
2. 先运行 `--dry-run`，这一步不修改剪映：

同源上下：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --source "<视频绝对路径>" `
  --direction top-bottom `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

两个视频，主视频内部底部加口播字幕：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --first "<主视频绝对路径>" `
  --second "<辅助视频绝对路径>" `
  --transcript "<口播转写.json>" `
  --direction top-bottom `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

视频 + 静态文字板：

```powershell
.venv\Scripts\python.exe skills\split-screen\scripts\run.py `
  --first "<视频绝对路径>" `
  --transcript "<口播转写.json>" `
  --text "<标题和 2-4 条口播要点>" `
  --direction top-bottom `
  --drafts-root "<JianyingPro Drafts>" `
  --project-name "<目标草稿名>" `
  --dry-run
```

这里 `--transcript` 控制主视频内部底部的逐句口播字幕；`--text` 控制另一侧黑色内容板的静态摘要，两者不能互换。

3. 检查 dry-run 报告：

   - 上下模式：第一分区 `y=0.5`，第二分区 `y=-0.5`
   - 左右模式：第一分区 `x=-0.5`，第二分区 `x=0.5`
   - 主视频存在 `口播字幕` 轨，片段数与转写句数一致且不重叠
   - 上下模式字幕位于视频分区下沿；左右模式字幕位于主视频区域底部并限制行宽
   - 视频 + 图片模式不在图片区域重复字幕
   - 视频 + 文字模式包含 `文字背景板` 与静态 `text_pane-main`，不在黑板上逐句跳动
   - 黑色背景板由后端写入草稿 `Resources`，不是临时外部文件
   - 校验器没有 error

4. 真实写入前确认剪映已完全退出。只有目标草稿已存在且明确属于专用测试草稿时，才加 `--replace-existing`；后端会先备份。
5. 目标专用测试草稿已被新版剪映加密时，先说明并取得确认，才加 `--replace-encrypted-test-draft`。不要尝试解密。
6. 默认由用户在方便时打开剪映检查；只有用户授权时才操作窗口，不抢占前台。
7. 新建草稿若未出现在剪映首页，按正常机制重启刷新，不直接改 `root_meta_info.json`。

## 公开预览

公开截图、视频或 README 图片中的人脸必须逐处打码；同源分屏中同一张脸出现两次时，两处都要处理。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

必须通过 `tests/test_split_screen.py` 和 `tests/test_jianying_local.py`。

当前限制：只支持 50:50；CLI 的 `--transcript` 读取带时间戳 JSON 并应用到主视频内部字幕。缺少转写时先调用本机语音识别，再执行 dry-run。
